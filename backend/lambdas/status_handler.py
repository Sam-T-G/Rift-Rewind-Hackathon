"""
Status Handler Lambda
Returns the current status of a recap job
"""

import json
import os
from typing import Dict, Any
import boto3
from aws_lambda_powertools import Logger, Tracer
from aws_lambda_powertools.utilities.typing import LambdaContext

logger = Logger()
tracer = Tracer()

sfn_client = boto3.client("stepfunctions")
s3_client = boto3.client("s3")

ARTIFACTS_BUCKET = os.environ["ARTIFACTS_BUCKET"]
STATE_MACHINE_ARN = os.environ["STATE_MACHINE_ARN"]


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event: Dict[str, Any], context: LambdaContext) -> Dict[str, Any]:
    """Check status of Step Functions execution"""
    
    # Extract job ID from path
    job_id = event.get("pathParameters", {}).get("jobId")
    
    if not job_id:
        return {
            "statusCode": 400,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "GET,POST,OPTIONS"
            },
            "body": json.dumps({"error": "Missing jobId parameter"})
        }
    
    # Construct execution ARN
    execution_arn = f"{STATE_MACHINE_ARN.replace(':stateMachine:', ':execution:')}:{job_id}"
    
    try:
        # Get execution status
        response = sfn_client.describe_execution(executionArn=execution_arn)
        
        status = response["status"]
        
        result_body = {
            "jobId": job_id,
            "status": status.lower(),
            "startDate": response["startDate"].isoformat(),
        }
        
        # If execution is complete, parse output
        if status == "SUCCEEDED":
            output = json.loads(response.get("output", "{}"))
            
            # Extract all relevant results from the Step Functions output
            sharepack_result = output.get("sharepackResult", {}).get("Payload", {})
            safety_result = output.get("safetyResult", {}).get("Payload", {})
            data_result = output.get("dataResult", {}).get("Payload", {})
            
            persona_outputs = safety_result.get("personaOutputs", [])
            matches = data_result.get("matches", [])
            
            # Merge results: artifacts from sharepack, personaOutputs from safety, matches from data
            result_body["results"] = {
                **sharepack_result,
                "personaOutputs": persona_outputs,
                "matches": matches
            }
            
            result_body["artifacts"] = {
                "card": f"/api/card/{job_id}.png",
                "quip": f"/api/quip/{job_id}.json",
                "tts": f"/api/tts/{job_id}.mp3"
            }
        
        elif status == "FAILED":
            result_body["error"] = response.get("cause", "Execution failed")
        
        elif status == "TIMED_OUT":
            result_body["error"] = "Execution timed out"
        
        elif status == "ABORTED":
            result_body["error"] = "Execution was aborted"
        
        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json",
                "Cache-Control": "no-cache",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "GET,POST,OPTIONS"
            },
            "body": json.dumps(result_body)
        }
    
    except sfn_client.exceptions.ExecutionDoesNotExist:
        logger.warning("Execution not found", extra={"job_id": job_id})
        return {
            "statusCode": 404,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "GET,POST,OPTIONS"
            },
            "body": json.dumps({"error": "Job not found"})
        }
    
    except Exception as e:
        logger.exception("Error checking execution status")
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "GET,POST,OPTIONS"
            },
            "body": json.dumps({"error": f"Failed to check status: {str(e)}"})
        }

