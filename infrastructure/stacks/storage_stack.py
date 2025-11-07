"""
Storage Stack: DynamoDB tables and S3 buckets for match data caching and artifact storage
"""

from aws_cdk import (
    Stack,
    Duration,
    RemovalPolicy,
    aws_dynamodb as dynamodb,
    aws_s3 as s3,
    aws_cloudfront as cloudfront,
    aws_cloudfront_origins as origins,
)
from constructs import Construct


class StorageStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # DynamoDB Table for Match Data Caching
        # TTL: 48 hours to reduce Riot API calls and respect rate limits
        self.match_cache_table = dynamodb.Table(
            self,
            "MatchCacheTable",
            partition_key=dynamodb.Attribute(
                name="matchId_puuid",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            time_to_live_attribute="ttl",
            removal_policy=RemovalPolicy.DESTROY,
            point_in_time_recovery=True,
        )

        # Global Secondary Index for querying by PUUID
        self.match_cache_table.add_global_secondary_index(
            index_name="puuid-index",
            partition_key=dynamodb.Attribute(
                name="puuid",
                type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="timestamp",
                type=dynamodb.AttributeType.NUMBER
            ),
        )

        # DynamoDB Table for Job Tracking
        self.job_table = dynamodb.Table(
            self,
            "JobTable",
            partition_key=dynamodb.Attribute(
                name="jobId",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            time_to_live_attribute="ttl",
            removal_policy=RemovalPolicy.DESTROY,
        )

        # S3 Bucket for Generated Artifacts (PNG cards, MP3 audio, JSON data)
        self.artifacts_bucket = s3.Bucket(
            self,
            "ArtifactsBucket",
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
            versioned=False,
            lifecycle_rules=[
                s3.LifecycleRule(
                    id="delete-old-artifacts",
                    expiration=Duration.days(7),
                    abort_incomplete_multipart_upload_after=Duration.days(1),
                )
            ],
            cors=[
                s3.CorsRule(
                    allowed_methods=[
                        s3.HttpMethods.GET,
                        s3.HttpMethods.HEAD,
                    ],
                    allowed_origins=["*"],
                    allowed_headers=["*"],
                    max_age=3600,
                )
            ],
        )

        # CloudFront Distribution for Fast Artifact Delivery
        self.cdn = cloudfront.Distribution(
            self,
            "ArtifactsCDN",
            default_behavior=cloudfront.BehaviorOptions(
                origin=origins.S3Origin(self.artifacts_bucket),
                viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                cache_policy=cloudfront.CachePolicy.CACHING_OPTIMIZED,
                allowed_methods=cloudfront.AllowedMethods.ALLOW_GET_HEAD,
                compress=True,
            ),
            price_class=cloudfront.PriceClass.PRICE_CLASS_100,
            minimum_protocol_version=cloudfront.SecurityPolicyProtocol.TLS_V1_2_2021,
        )

        # S3 Bucket for Raw Match Data (Optional, for analytics)
        self.raw_data_bucket = s3.Bucket(
            self,
            "RawDataBucket",
            removal_policy=RemovalPolicy.RETAIN,
            versioned=False,
            lifecycle_rules=[
                s3.LifecycleRule(
                    id="transition-to-glacier",
                    transitions=[
                        s3.Transition(
                            storage_class=s3.StorageClass.GLACIER,
                            transition_after=Duration.days(30),
                        )
                    ],
                )
            ],
        )

