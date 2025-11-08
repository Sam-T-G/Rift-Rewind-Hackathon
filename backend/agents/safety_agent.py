"""
Safety Agent
Content moderation for generated quips and tips
Ensures PG-13, no toxicity, no personal attacks
"""

import json
import os
from typing import Dict, Any, List
import re
import boto3
from aws_lambda_powertools import Logger, Tracer

logger = Logger()
tracer = Tracer()

bedrock_runtime = boto3.client("bedrock-runtime")
BEDROCK_MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0")

# Banned words and patterns
BANNED_WORDS = [
    "noob", "trash", "garbage", "worthless", "pathetic",
    "idiot", "stupid", "dumb", "moron", "retard",
    # Add more as needed
]

BANNED_PATTERNS = [
    r"\b(you\s+suck)\b",
    r"\b(kill\s+yourself)\b",
    r"\b(uninstall)\b",
]


def check_banned_content(text: str) -> bool:
    """Check if text contains banned words or patterns"""
    
    text_lower = text.lower()
    
    # Check banned words
    for word in BANNED_WORDS:
        if word in text_lower:
            logger.warning("Banned word detected", extra={"word": word})
            return True
    
    # Check banned patterns
    for pattern in BANNED_PATTERNS:
        if re.search(pattern, text_lower):
            logger.warning("Banned pattern detected", extra={"pattern": pattern})
            return True
    
    return False


def sanitize_with_bedrock(text: str, text_type: str) -> str:
    """
    Use Bedrock to sanitize text while preserving intent
    Fallback if rule-based check fails
    """
    
    system_prompt = """You are a content moderator. Your job is to make text safe and PG-13 
while preserving the humor and intent. Remove or replace any toxic, offensive, or mean-spirited 
language. Focus criticism on gameplay decisions, never personal attributes."""
    
    prompt = f"""Review this {text_type} for a League of Legends recap:

"{text}"

If it's appropriate and PG-13, return it as-is.
If it contains toxic, offensive, or mean content, rewrite it to be constructive while preserving the core message.

Return ONLY the text, nothing else."""
    
    body = json.dumps({
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 100,
        "system": system_prompt,
        "messages": [
            {
                "role": "user",
                "content": prompt,
            }
        ],
        "temperature": 0.3,
    })
    
    try:
        response = bedrock_runtime.invoke_model(
            modelId=BEDROCK_MODEL_ID,
            body=body,
        )
        
        response_body = json.loads(response["body"].read())
        sanitized = response_body["content"][0]["text"].strip()
        
        return sanitized
    
    except Exception as e:
        logger.exception("Bedrock sanitization failed")
        # Return generic safe text
        if text_type == "quip":
            return "Your gameplay has room for improvement."
        else:
            return "Focus on map awareness and objective control."


def check_length_constraints(text: str) -> bool:
    """Verify text meets length requirements (18-32 words)"""
    
    word_count = len(text.split())
    
    if word_count < 15 or word_count > 40:
        logger.warning("Text length violation", extra={
            "word_count": word_count,
            "text": text[:50]
        })
        return False
    
    return True


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Safety Agent entry point
    Reviews and sanitizes all persona-generated content
    """
    
    job_id = event["jobId"]
    content_data = event["content"]
    
    persona_outputs = content_data.get("personaOutputs", [])
    
    if not persona_outputs:
        raise ValueError("No persona outputs provided")
    
    logger.info("Safety Agent starting", extra={
        "job_id": job_id,
        "output_count": len(persona_outputs)
    })
    
    sanitized_outputs = []
    
    for output in persona_outputs:
        player = output["player"]
        
        # Handle both array and single string formats for backwards compat
        quips = output.get("quips", [output.get("quip", "")])
        tips = output.get("tips", [output.get("tip", "")])
        
        logger.info("Checking safety (multi-variant)", extra={
            "player": player,
            "quip_count": len(quips),
            "tip_count": len(tips)
        })
        
        # Check all quips
        sanitized_quips = []
        any_quip_sanitized = False
        
        for i, quip in enumerate(quips):
            quip_safe = not check_banned_content(quip)
            if not quip_safe or not check_length_constraints(quip):
                logger.warning(f"Quip {i+1} failed safety check", extra={
                    "player": player,
                    "quip": quip[:50]
                })
                quip = sanitize_with_bedrock(quip, "quip")
                any_quip_sanitized = True
            sanitized_quips.append(quip)
        
        # Check all tips
        sanitized_tips = []
        any_tip_sanitized = False
        
        for i, tip in enumerate(tips):
            tip_safe = not check_banned_content(tip)
            if not tip_safe or not check_length_constraints(tip):
                logger.warning(f"Tip {i+1} failed safety check", extra={
                    "player": player,
                    "tip": tip[:50]
                })
                tip = sanitize_with_bedrock(tip, "tip")
                any_tip_sanitized = True
            sanitized_tips.append(tip)
        
        # Build sanitized output
        sanitized_output = {
            "player": player,
            "persona": output["persona"],
            "quips": sanitized_quips,
            "tips": sanitized_tips,
            "focus_areas": output.get("focus_areas", []),
            "quip": sanitized_quips[0] if sanitized_quips else "",  # Legacy compat
            "tip": sanitized_tips[0] if sanitized_tips else "",  # Legacy compat
            "safety_checked": True,
            "was_sanitized": any_quip_sanitized or any_tip_sanitized,
        }
        
        sanitized_outputs.append(sanitized_output)
        
        logger.info("Safety check complete", extra={
            "player": player,
            "was_sanitized": sanitized_output["was_sanitized"]
        })
    
    logger.info("Safety Agent complete", extra={
        "job_id": job_id,
        "total_outputs": len(sanitized_outputs),
        "sanitized_count": sum(1 for o in sanitized_outputs if o["was_sanitized"])
    })
    
    return {
        "jobId": job_id,
        "status": "success",
        "personaOutputs": sanitized_outputs,
        "metrics": content_data.get("metrics", []),  # Pass through
    }

