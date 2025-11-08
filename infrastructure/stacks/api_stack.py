"""
API Stack: API Gateway and Lambda handlers for HTTP endpoints
"""

from aws_cdk import (
    Stack,
    Duration,
    aws_lambda as lambda_,
    aws_apigateway as apigw,
    aws_iam as iam,
    aws_dynamodb as dynamodb,
    aws_s3 as s3,
    aws_stepfunctions as sfn,
)
from constructs import Construct


class ApiStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        storage_bucket: s3.Bucket,
        cache_table: dynamodb.Table,
        orchestrator_state_machine: sfn.StateMachine,
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Common Lambda Layer
        common_layer = lambda_.LayerVersion(
            self,
            "ApiCommonLayer",
            code=lambda_.Code.from_asset("../backend/layers/common"),
            compatible_runtimes=[lambda_.Runtime.PYTHON_3_11],
        )

        # IAM Role for API Lambda Functions
        api_role = iam.Role(
            self,
            "ApiLambdaRole",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSLambdaBasicExecutionRole"
                ),
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "AWSXRayDaemonWriteAccess"
                ),
            ],
        )

        # Grant permissions
        cache_table.grant_read_write_data(api_role)
        storage_bucket.grant_read(api_role)
        orchestrator_state_machine.grant_start_execution(api_role)
        orchestrator_state_machine.grant_read(api_role)

        # Common environment
        common_env = {
            "CACHE_TABLE_NAME": cache_table.table_name,
            "ARTIFACTS_BUCKET": storage_bucket.bucket_name,
            "STATE_MACHINE_ARN": orchestrator_state_machine.state_machine_arn,
            "POWERTOOLS_SERVICE_NAME": "rift-rewind-api",
            "LOG_LEVEL": "INFO",
        }

        # Main Recap Handler Lambda
        self.recap_handler = lambda_.Function(
            self,
            "RecapHandler",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="recap_handler.handler",
            code=lambda_.Code.from_asset("../backend/lambdas"),
            timeout=Duration.seconds(30),
            memory_size=512,
            layers=[common_layer],
            role=api_role,
            environment=common_env,
            tracing=lambda_.Tracing.ACTIVE,
        )

        # Status Check Handler Lambda
        self.status_handler = lambda_.Function(
            self,
            "StatusHandler",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="status_handler.handler",
            code=lambda_.Code.from_asset("../backend/lambdas"),
            timeout=Duration.seconds(10),
            memory_size=256,
            layers=[common_layer],
            role=api_role,
            environment=common_env,
            tracing=lambda_.Tracing.ACTIVE,
        )

        # Artifact Retrieval Handler Lambda
        self.artifact_handler = lambda_.Function(
            self,
            "ArtifactHandler",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="artifact_handler.handler",
            code=lambda_.Code.from_asset("../backend/lambdas"),
            timeout=Duration.seconds(10),
            memory_size=256,
            layers=[common_layer],
            role=api_role,
            environment=common_env,
            tracing=lambda_.Tracing.ACTIVE,
        )

        # API Gateway REST API
        self.api = apigw.RestApi(
            self,
            "RiftRewindApi",
            rest_api_name="Rift Rewind API",
            description="API for League of Legends AI-powered recaps",
            deploy_options=apigw.StageOptions(
                stage_name="v1",
                throttling_rate_limit=100,
                throttling_burst_limit=200,
                tracing_enabled=True,
                logging_level=apigw.MethodLoggingLevel.INFO,
                data_trace_enabled=True,
                metrics_enabled=True,
            ),
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=apigw.Cors.ALL_ORIGINS,
                allow_methods=apigw.Cors.ALL_METHODS,
                allow_headers=["Content-Type", "Authorization"],
            ),
        )

        # API Resources and Methods
        # GET /api/recap?region={region}&summoner={name}&n={count}&persona={persona}
        api_resource = self.api.root.add_resource("api")
        
        recap_resource = api_resource.add_resource("recap")
        recap_resource.add_method(
            "GET",
            apigw.LambdaIntegration(
                self.recap_handler,
                proxy=True,
            ),
            request_parameters={
                "method.request.querystring.region": True,
                "method.request.querystring.summoner": True,
                "method.request.querystring.n": False,
                "method.request.querystring.persona": False,
            },
        )

        # POST /api/recap/friends
        friends_resource = recap_resource.add_resource("friends")
        friends_resource.add_method(
            "POST",
            apigw.LambdaIntegration(
                self.recap_handler,
                proxy=True,
            ),
        )
        
        # CORS already added to parent recap_resource

        # GET /api/status/{jobId}
        status_resource = api_resource.add_resource("status")
        job_status_resource = status_resource.add_resource("{jobId}")
        job_status_resource.add_method(
            "GET",
            apigw.LambdaIntegration(self.status_handler),
        )

        # GET /api/card/{jobId} (serves PNG files)
        card_resource = api_resource.add_resource("card")
        card_job_resource = card_resource.add_resource("{jobId}")
        card_job_resource.add_method(
            "GET",
            apigw.LambdaIntegration(self.artifact_handler),
        )

        # GET /api/quip/{jobId} (serves JSON files)
        quip_resource = api_resource.add_resource("quip")
        quip_job_resource = quip_resource.add_resource("{jobId}")
        quip_job_resource.add_method(
            "GET",
            apigw.LambdaIntegration(self.artifact_handler),
        )

        # GET /api/tts/{jobId} (serves MP3 files)
        tts_resource = api_resource.add_resource("tts")
        tts_job_resource = tts_resource.add_resource("{jobId}")
        tts_job_resource.add_method(
            "GET",
            apigw.LambdaIntegration(self.artifact_handler),
        )

        # Export API endpoint URL
        self.api_endpoint = self.api.url

