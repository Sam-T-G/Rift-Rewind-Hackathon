"""
Persona Agent
Generates champion-voiced quips and coaching tips using Amazon Bedrock
Implements persona tonebook from Rift_Agentic_Scaffold.md
"""

import json
import os
from typing import Dict, Any
import boto3
from aws_lambda_powertools import Logger, Tracer

logger = Logger()
tracer = Tracer()

bedrock_runtime = boto3.client("bedrock-runtime")

BEDROCK_MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0")
MAX_TOKENS = int(os.environ.get("MAX_TOKENS", "120"))

# Persona tonebooks
PERSONA_PROMPTS = {
    "gangplank": {
        "system": "You are Gangplank, the saltwater scourge. Speak with swagger, nautical metaphors, and sardonic wit. Keep it PG-13.",
        "style": "swaggering pirate with nautical metaphors",
    },
    "ahri": {
        "system": "You are Ahri, the nine-tailed fox. Speak with charm, grace, and teasing wisdom. Be encouraging but playful.",
        "style": "charming and teasing mentor",
    },
    "thresh": {
        "system": "You are Thresh, the Chain Warden. Speak with ominous poetry and dark metaphors about vision and control.",
        "style": "ominous and poetic with vision metaphors",
    },
    "garen": {
        "system": "You are Garen, the Might of Demacia. Speak with noble directness and military discipline. No-nonsense coaching.",
        "style": "noble coach with straight talk",
    },
}


def build_persona_prompt(metrics: Dict[str, Any], persona: str) -> str:
    """
    Build the prompt for persona-based content generation
    Following the prompt structure from scaffold document
    """
    
    persona_config = PERSONA_PROMPTS.get(persona, PERSONA_PROMPTS["gangplank"])
    
    # Extract key metrics
    player = metrics["player"]
    carry_index = metrics["carryIndex"]
    anchor_index = metrics["anchorIndex"]
    vision_min = metrics["vision"]["vsMin"]
    cs10_avg = metrics["tempo"]["cs10_avg"]
    roastables = metrics["roastables"]
    
    # Format roastables for prompt
    roastable_summary = ""
    if roastables:
        top_roast = roastables[0]
        roastable_summary = f"{top_roast['label']} (occurred {top_roast['count']} times)"
    else:
        roastable_summary = "No major patterns detected"
    
    prompt = f"""You are {persona}. Generate TWO outputs for this League of Legends player:

INPUT DATA:
- Player: {player}
- Champion: {metrics['mostPlayedChampion']}
- Role: {metrics['mostPlayedRole']}
- Carry Index: {carry_index:.2f} (higher = more carry)
- Anchor Index: {anchor_index:.2f} (higher = more liability)
- Vision/min: {vision_min:.2f}
- CS@10: {cs10_avg:.1f}
- Win Rate: {metrics['winRate']:.1%}
- Most Roastable: {roastable_summary}

TASK:
1) Write ONE witty quip in {persona}'s voice about their most roastable pattern. Make it playful, not mean.
2) Write ONE precise coaching tip grounded in the metrics above (imperative tone, actionable).

CONSTRAINTS:
- Each output: 18-32 words
- PG-13 language only
- Focus on gameplay decisions, never personal attacks
- No profanity or slurs
- Be specific and reference actual metrics

OUTPUT as JSON:
{{"quip": "...", "tip": "..."}}

Generate ONLY the JSON, no other text."""
    
    return prompt


def call_bedrock(prompt: str, system_prompt: str) -> Dict[str, Any]:
    """Call Amazon Bedrock API with Claude"""
    
    body = json.dumps({
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": MAX_TOKENS,
        "system": system_prompt,
        "messages": [
            {
                "role": "user",
                "content": prompt,
            }
        ],
        "temperature": 0.8,
        "top_p": 0.9,
    })
    
    logger.info("Calling Bedrock", extra={"model": BEDROCK_MODEL_ID})
    
    response = bedrock_runtime.invoke_model(
        modelId=BEDROCK_MODEL_ID,
        body=body,
    )
    
    response_body = json.loads(response["body"].read())
    
    # Extract text from Claude response
    content = response_body["content"][0]["text"]
    
    # Parse JSON from response
    # Claude sometimes wraps JSON in markdown, so clean it
    content = content.strip()
    if content.startswith("```json"):
        content = content[7:]
    if content.startswith("```"):
        content = content[3:]
    if content.endswith("```"):
        content = content[:-3]
    content = content.strip()
    
    return json.loads(content)


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Persona Agent entry point
    Generates quips and tips for each player
    """
    
    job_id = event["jobId"]
    metrics_data = event["metrics"]
    persona = event.get("persona", "gangplank")
    
    metrics_list = metrics_data.get("metrics", [])
    
    if not metrics_list:
        raise ValueError("No metrics data provided")
    
    logger.info("Persona Agent starting", extra={
        "job_id": job_id,
        "persona": persona,
        "player_count": len(metrics_list)
    })
    
    persona_outputs = []
    
    for metrics in metrics_list:
        player = metrics["player"]
        
        logger.info("Generating persona content", extra={
            "player": player,
            "persona": persona
        })
        
        # Build prompt
        persona_config = PERSONA_PROMPTS.get(persona, PERSONA_PROMPTS["gangplank"])
        prompt = build_persona_prompt(metrics, persona)
        
        try:
            # Call Bedrock
            result = call_bedrock(prompt, persona_config["system"])
            
            output = {
                "player": player,
                "persona": persona,
                "quip": result.get("quip", ""),
                "tip": result.get("tip", ""),
                "safety_checked": False,
            }
            
            persona_outputs.append(output)
            
            logger.info("Generated content", extra={
                "player": player,
                "quip_length": len(output["quip"]),
                "tip_length": len(output["tip"]),
            })
        
        except Exception as e:
            logger.exception("Error generating persona content", extra={"player": player})
            
            # Fallback content
            persona_outputs.append({
                "player": player,
                "persona": persona,
                "quip": "Your gameplay speaks volumes.",
                "tip": "Focus on vision control and objective timings.",
                "safety_checked": False,
            })
    
    logger.info("Persona Agent complete", extra={
        "job_id": job_id,
        "outputs": len(persona_outputs)
    })
    
    return {
        "jobId": job_id,
        "status": "success",
        "personaOutputs": persona_outputs,
        "metrics": metrics_list,  # Pass through for sharepack
    }

