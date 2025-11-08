"""
Artifact Handler Lambda
Retrieves generated artifacts (PNG, JSON, MP3) from S3
"""

import json
import os
from typing import Dict, Any
import boto3
from aws_lambda_powertools import Logger, Tracer
from aws_lambda_powertools.utilities.typing import LambdaContext

logger = Logger()
tracer = Tracer()

s3_client = boto3.client("s3")
ARTIFACTS_BUCKET = os.environ["ARTIFACTS_BUCKET"]


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event: Dict[str, Any], context: LambdaContext) -> Dict[str, Any]:
    """Retrieve artifact from S3 and return presigned URL or redirect"""
    
    # Extract path and determine artifact type
    path = event.get("path", "")
    path_params = event.get("pathParameters", {}) or {}
    
    # Extract jobId from path parameters (API Gateway removes file extensions)
    job_id = path_params.get("jobId", "")
    
    if not job_id:
        return {
            "statusCode": 400,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "GET,OPTIONS"
            },
            "body": json.dumps({"error": "Invalid artifact path - missing jobId"})
        }
    
    # Determine S3 key based on path
    # Path format: /api/card/{jobId}_player_portrait.png
    # We need to extract the full filename from the path
    if "/card/" in path:
        # Extract filename from path (everything after /card/)
        filename = path.split("/card/")[-1]
        s3_key = f"cards/{filename}"
        content_type = "image/png"
    elif "/quip/" in path:
        filename = path.split("/quip/")[-1]
        s3_key = f"quips/{filename}"
        content_type = "application/json"
    elif "/tts/" in path:
        filename = path.split("/tts/")[-1]
        s3_key = f"audio/{filename}"
        content_type = "audio/mpeg"
    else:
        return {
            "statusCode": 400,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "GET,OPTIONS"
            },
            "body": json.dumps({"error": "Unknown artifact type"})
        }
    
    logger.info("Fetching artifact", extra={
        "s3_key": s3_key,
        "bucket": ARTIFACTS_BUCKET
    })
    
    try:
        # Check if object exists
        s3_client.head_object(Bucket=ARTIFACTS_BUCKET, Key=s3_key)
        
        # Generate presigned URL (valid for 1 hour)
        presigned_url = s3_client.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": ARTIFACTS_BUCKET,
                "Key": s3_key,
            },
            ExpiresIn=3600,
        )
        
        # Return redirect to presigned URL
        return {
            "statusCode": 302,
            "headers": {
                "Location": presigned_url,
                "Cache-Control": "public, max-age=3600",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "GET,OPTIONS"
            },
            "body": ""
        }
    
    except s3_client.exceptions.NoSuchKey:
        logger.warning("Artifact not found", extra={"s3_key": s3_key})
        return {
            "statusCode": 404,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "GET,OPTIONS"
            },
            "body": json.dumps({"error": "Artifact not found or not yet generated"})
        }
    
    except Exception as e:
        logger.exception("Error retrieving artifact")
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "GET,OPTIONS"
            },
            "body": json.dumps({"error": f"Failed to retrieve artifact: {str(e)}"})
        }

