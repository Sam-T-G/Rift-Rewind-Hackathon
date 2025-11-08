"""
Recap Handler Lambda
Entry point for GET /api/recap and POST /api/recap/friends
Validates request and starts Step Functions execution
"""

import json
import os
import uuid
import time
from typing import Dict, Any
import boto3
from aws_lambda_powertools import Logger, Tracer
from aws_lambda_powertools.event_handler import APIGatewayRestResolver, Response
from aws_lambda_powertools.utilities.typing import LambdaContext

logger = Logger()
tracer = Tracer()
app = APIGatewayRestResolver()

sfn_client = boto3.client("stepfunctions")
STATE_MACHINE_ARN = os.environ["STATE_MACHINE_ARN"]


@app.get("/api/recap")
@tracer.capture_method
def get_recap():
    """Handle solo recap request"""
    
    # Extract query parameters
    region = app.current_event.get_query_string_value("region")
    summoner = app.current_event.get_query_string_value("summoner")
    n_matches = app.current_event.get_query_string_value("n", default_value="10")
    persona = app.current_event.get_query_string_value("persona", default_value="gangplank")
    
    if not region or not summoner:
        return {
            "statusCode": 400,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "GET,POST,OPTIONS"
            },
            "body": json.dumps({"error": "Missing required parameters: region, summoner"})
        }
    
    # Validate n_matches
    try:
        n_matches_int = int(n_matches)
        if n_matches_int < 1 or n_matches_int > 20:
            raise ValueError("n_matches must be between 1 and 20")
    except ValueError as e:
        return {
            "statusCode": 400,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "GET,POST,OPTIONS"
            },
            "body": json.dumps({"error": f"Invalid n_matches: {str(e)}"})
        }
    
    # Generate job ID
    job_id = f"job_{uuid.uuid4().hex[:12]}"
    
    # Prepare Step Functions input
    execution_input = {
        "jobId": job_id,
        "mode": "solo",
        "region": region.upper(),
        "summoners": [summoner],
        "n_matches": n_matches_int,
        "persona": persona.lower(),
        "outputs": ["card_png", "quip_text", "tip_text"],
        "timestamp": int(time.time()),
    }
    
    logger.info("Starting Step Functions execution", extra={
        "job_id": job_id,
        "execution_input": execution_input
    })
    
    # Start execution
    try:
        response = sfn_client.start_execution(
            stateMachineArn=STATE_MACHINE_ARN,
            name=job_id,
            input=json.dumps(execution_input)
        )
        
        return Response(
            status_code=202,
            content_type="application/json",
            body={
                "jobId": job_id,
                "status": "processing",
                "executionArn": response["executionArn"],
                "statusUrl": f"/api/status/{job_id}",
                "message": "Recap generation started"
            },
            headers={
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "GET,POST,OPTIONS"
            }
        )
    except Exception as e:
        logger.exception("Failed to start execution")
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "GET,POST,OPTIONS"
            },
            "body": json.dumps({"error": f"Failed to start recap: {str(e)}"})
        }


@app.post("/api/recap/friends")
@tracer.capture_method
def post_friends_recap():
    """Handle friends recap request"""
    
    try:
        body = json.loads(app.current_event.body or "{}")
    except json.JSONDecodeError:
        return {
            "statusCode": 400,
            "body": json.dumps({"error": "Invalid JSON body"})
        }
    
    # Extract and validate parameters
    region = body.get("region")
    summoners = body.get("summoners", [])
    n_matches = body.get("n_matches", 10)
    persona = body.get("persona", "gangplank")
    
    if not region or not summoners:
        return {
            "statusCode": 400,
            "body": json.dumps({"error": "Missing required fields: region, summoners"})
        }
    
    if len(summoners) < 2 or len(summoners) > 5:
        return {
            "statusCode": 400,
            "body": json.dumps({"error": "summoners must contain 2-5 players"})
        }
    
    if n_matches < 1 or n_matches > 20:
        return {
            "statusCode": 400,
            "body": json.dumps({"error": "n_matches must be between 1 and 20"})
        }
    
    # Generate job ID
    job_id = f"job_{uuid.uuid4().hex[:12]}"
    
    # Prepare Step Functions input
    execution_input = {
        "jobId": job_id,
        "mode": "friends",
        "region": region.upper(),
        "summoners": summoners,
        "n_matches": n_matches,
        "persona": persona.lower(),
        "outputs": ["card_png", "quip_text", "tip_text"],
        "timestamp": int(time.time()),
    }
    
    logger.info("Starting friends recap execution", extra={
        "job_id": job_id,
        "execution_input": execution_input
    })
    
    # Start execution
    try:
        response = sfn_client.start_execution(
            stateMachineArn=STATE_MACHINE_ARN,
            name=job_id,
            input=json.dumps(execution_input)
        )
        
        return {
            "statusCode": 202,
            "body": json.dumps({
                "jobId": job_id,
                "status": "processing",
                "executionArn": response["executionArn"],
                "statusUrl": f"/api/status/{job_id}",
                "message": "Friends recap generation started"
            })
        }
    except Exception as e:
        logger.exception("Failed to start execution")
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "GET,POST,OPTIONS"
            },
            "body": json.dumps({"error": f"Failed to start recap: {str(e)}"})
        }


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event: Dict[str, Any], context: LambdaContext) -> Dict[str, Any]:
    """Lambda handler entry point"""
    # Log event structure for debugging
    logger.info("Received event", extra={"event_keys": list(event.keys())})
    
    # Ensure httpMethod is present (API Gateway REST API proxy format)
    if "httpMethod" not in event:
        logger.error("Missing httpMethod in event", extra={"event": event})
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "GET,POST,OPTIONS"
            },
            "body": json.dumps({"error": "Invalid event format"})
        }
    
    return app.resolve(event, context)

