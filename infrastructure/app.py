#!/usr/bin/env python3
"""
AWS CDK App Entry Point for Rift Rewind
Deploys complete serverless architecture for League of Legends recap application
"""

import aws_cdk as cdk
from stacks.api_stack import ApiStack
from stacks.storage_stack import StorageStack
from stacks.ai_stack import AiStack
from stacks.frontend_stack import FrontendStack
from stacks.monitoring_stack import MonitoringStack

app = cdk.App()

# Configuration
env = cdk.Environment(
    account=app.node.try_get_context("account"),
    region=app.node.try_get_context("region") or "us-east-1"
)

project_name = "rift-rewind"
tags = {
    "rift-rewind-hackathon": "2025",
    "project": project_name,
    "managed-by": "cdk"
}

# Storage Stack (DynamoDB, S3, CloudFront)
storage_stack = StorageStack(
    app,
    f"{project_name}-storage",
    env=env,
    description="Storage infrastructure for match data caching and artifact delivery"
)

# AI Stack (Bedrock, Polly, Step Functions)
ai_stack = AiStack(
    app,
    f"{project_name}-ai",
    storage_bucket=storage_stack.artifacts_bucket,
    cache_table=storage_stack.match_cache_table,
    env=env,
    description="AI services and agent orchestration"
)

# API Stack (API Gateway, Lambda functions)
api_stack = ApiStack(
    app,
    f"{project_name}-api",
    storage_bucket=storage_stack.artifacts_bucket,
    cache_table=storage_stack.match_cache_table,
    orchestrator_state_machine=ai_stack.orchestrator_state_machine,
    env=env,
    description="API Gateway and Lambda functions for recap endpoints"
)

# Frontend Stack (S3, CloudFront)
frontend_stack = FrontendStack(
    app,
    f"{project_name}-frontend",
    api_endpoint=api_stack.api_endpoint,
    env=env,
    description="Static frontend hosting with CloudFront CDN"
)

# Monitoring Stack (CloudWatch, X-Ray, Budgets)
monitoring_stack = MonitoringStack(
    app,
    f"{project_name}-monitoring",
    api_gateway=api_stack.api,
    lambda_functions=[
        api_stack.recap_handler,
        ai_stack.data_agent_function,
        ai_stack.metrics_agent_function,
        ai_stack.persona_agent_function,
        ai_stack.safety_agent_function,
        ai_stack.sharepack_agent_function
    ],
    env=env,
    description="Monitoring, logging, and cost tracking"
)

# Apply tags to all resources
for stack in [storage_stack, ai_stack, api_stack, frontend_stack, monitoring_stack]:
    for key, value in tags.items():
        cdk.Tags.of(stack).add(key, value)

app.synth()

