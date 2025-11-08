"""
AI Stack: Amazon Bedrock, Polly, and Step Functions for agent orchestration
"""

from aws_cdk import (
    Stack,
    Duration,
    aws_lambda as lambda_,
    aws_stepfunctions as sfn,
    aws_stepfunctions_tasks as tasks,
    aws_iam as iam,
    aws_logs as logs,
    aws_s3 as s3,
    aws_dynamodb as dynamodb,
)
from constructs import Construct


class AiStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        storage_bucket: s3.Bucket,
        cache_table: dynamodb.Table,
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Common Lambda Layer with dependencies
        self.common_layer = lambda_.LayerVersion(
            self,
            "CommonLayer",
            code=lambda_.Code.from_asset("../backend/layers/common"),
            compatible_runtimes=[lambda_.Runtime.PYTHON_3_11],
            description="Common dependencies: boto3, requests, pydantic",
        )

        # IAM Role for Agent Lambda Functions
        agent_role = iam.Role(
            self,
            "AgentRole",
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

        # Grant Bedrock permissions
        agent_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "bedrock:InvokeModel",
                    "bedrock:InvokeModelWithResponseStream",
                ],
                resources=["*"],
            )
        )
        
        # Grant AWS Marketplace permissions (required for Titan models)
        agent_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "aws-marketplace:ViewSubscriptions",
                ],
                resources=["*"],
            )
        )

        # Grant Polly permissions
        agent_role.add_to_policy(
            iam.PolicyStatement(
                actions=["polly:SynthesizeSpeech"],
                resources=["*"],
            )
        )

        # Grant DynamoDB and S3 permissions
        cache_table.grant_read_write_data(agent_role)
        storage_bucket.grant_read_write(agent_role)

        # Common environment variables
        common_env = {
            "CACHE_TABLE_NAME": cache_table.table_name,
            "ARTIFACTS_BUCKET": storage_bucket.bucket_name,
            "POWERTOOLS_SERVICE_NAME": "rift-rewind",
            "LOG_LEVEL": "INFO",
        }

        # Data Agent Lambda - Riot API integration
        self.data_agent_function = lambda_.Function(
            self,
            "DataAgentFunction",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="data_agent.handler",
            code=lambda_.Code.from_asset("../backend/agents"),
            timeout=Duration.seconds(300),
            memory_size=512,
            layers=[self.common_layer],
            role=agent_role,
            environment={
                **common_env,
                "RIOT_API_KEY_SECRET_NAME": "rift-rewind/riot-api-key",
            },
            tracing=lambda_.Tracing.ACTIVE,
        )

        # Grant Secrets Manager access for Riot API key
        self.data_agent_function.add_to_role_policy(
            iam.PolicyStatement(
                actions=["secretsmanager:GetSecretValue"],
                resources=[
                    f"arn:aws:secretsmanager:{self.region}:{self.account}:secret:rift-rewind/riot-api-key*"
                ],
            )
        )

        # Metrics Agent Lambda - Compute game statistics
        self.metrics_agent_function = lambda_.Function(
            self,
            "MetricsAgentFunction",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="metrics_agent.handler",
            code=lambda_.Code.from_asset("../backend/agents"),
            timeout=Duration.seconds(60),
            memory_size=512,
            layers=[self.common_layer],
            role=agent_role,
            environment=common_env,
            tracing=lambda_.Tracing.ACTIVE,
        )

        # Persona Agent Lambda - Generate champion-voiced content with Bedrock
        self.persona_agent_function = lambda_.Function(
            self,
            "PersonaAgentFunction",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="persona_agent.handler",
            code=lambda_.Code.from_asset("../backend/agents"),
            timeout=Duration.seconds(60),
            memory_size=512,
            layers=[self.common_layer],
            role=agent_role,
            environment={
                **common_env,
                "BEDROCK_MODEL_ID": "anthropic.claude-3-haiku-20240307-v1:0",  # Claude (no Marketplace needed)
                "FALLBACK_MODEL_ID": "amazon.titan-text-express-v1",  # Fallback only
                "MAX_TOKENS": "120",
            },
            tracing=lambda_.Tracing.ACTIVE,
        )

        # Safety Agent Lambda - Content moderation
        self.safety_agent_function = lambda_.Function(
            self,
            "SafetyAgentFunction",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="safety_agent.handler",
            code=lambda_.Code.from_asset("../backend/agents"),
            timeout=Duration.seconds(30),
            memory_size=256,
            layers=[self.common_layer],
            role=agent_role,
            environment={
                **common_env,
                "BEDROCK_MODEL_ID": "anthropic.claude-3-haiku-20240307-v1:0",
            },
            tracing=lambda_.Tracing.ACTIVE,
        )

        # Sharepack Agent Lambda - Render PNG cards and generate TTS
        self.sharepack_agent_function = lambda_.Function(
            self,
            "SharepackAgentFunction",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="sharepack_agent.handler",
            code=lambda_.Code.from_asset("../backend/agents"),
            timeout=Duration.seconds(60),
            memory_size=1024,
            layers=[self.common_layer],
            role=agent_role,
            environment=common_env,
            tracing=lambda_.Tracing.ACTIVE,
        )

        # Step Functions State Machine - Agent Orchestrator
        # Define the workflow
        data_task = tasks.LambdaInvoke(
            self,
            "FetchMatchData",
            lambda_function=self.data_agent_function,
            payload=sfn.TaskInput.from_object({
                "jobId.$": "$.jobId",
                "region.$": "$.region",
                "summoners.$": "$.summoners",
                "n_matches.$": "$.n_matches",
            }),
            result_path="$.dataResult",
        )

        metrics_task = tasks.LambdaInvoke(
            self,
            "ComputeMetrics",
            lambda_function=self.metrics_agent_function,
            payload=sfn.TaskInput.from_object({
                "jobId.$": "$.jobId",
                "matchData.$": "$.dataResult.Payload",
            }),
            result_path="$.metricsResult",
        )

        persona_task = tasks.LambdaInvoke(
            self,
            "GeneratePersonaContent",
            lambda_function=self.persona_agent_function,
            payload=sfn.TaskInput.from_object({
                "jobId.$": "$.jobId",
                "metrics.$": "$.metricsResult.Payload",
                "persona.$": "$.persona",
            }),
            result_path="$.personaResult",
        )

        safety_task = tasks.LambdaInvoke(
            self,
            "SafetyCheck",
            lambda_function=self.safety_agent_function,
            payload=sfn.TaskInput.from_object({
                "jobId.$": "$.jobId",
                "content.$": "$.personaResult.Payload",
            }),
            result_path="$.safetyResult",
        )

        sharepack_task = tasks.LambdaInvoke(
            self,
            "GenerateSharepack",
            lambda_function=self.sharepack_agent_function,
            payload=sfn.TaskInput.from_object({
                "jobId.$": "$.jobId",
                "metrics.$": "$.metricsResult.Payload",
                "content.$": "$.safetyResult.Payload",
                "outputs.$": "$.outputs",
            }),
            result_path="$.sharepackResult",
        )

        # Define workflow chain
        definition = (
            data_task
            .next(metrics_task)
            .next(persona_task)
            .next(safety_task)
            .next(sharepack_task)
        )

        # Create State Machine
        self.orchestrator_state_machine = sfn.StateMachine(
            self,
            "OrchestratorStateMachine",
            definition=definition,
            timeout=Duration.minutes(10),
            tracing_enabled=True,
            logs=sfn.LogOptions(
                destination=logs.LogGroup(
                    self,
                    "OrchestratorLogs",
                    retention=logs.RetentionDays.ONE_WEEK,
                ),
                level=sfn.LogLevel.ALL,
            ),
        )

