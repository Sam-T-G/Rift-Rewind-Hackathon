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

# Default to Claude (better quality, no Marketplace subscription needed)
# Falls back to Titan only if Claude access not enabled
BEDROCK_MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0")
FALLBACK_MODEL_ID = os.environ.get("FALLBACK_MODEL_ID", "amazon.titan-text-express-v1")
CLAUDE_MODEL_ID = "anthropic.claude-3-haiku-20240307-v1:0"
MAX_TOKENS = int(os.environ.get("MAX_TOKENS", "120"))

# Aggressive token allocation for creative, persona-driven content
CREATIVE_TOKEN_LIMIT = 2000  # For generating 5 quips + 5 tips with strong persona voice

# Enhanced Persona Tonebooks with voice examples
PERSONA_PROMPTS = {
    "gangplank": {
        "system": """You are Gangplank, the Saltwater Scourge - a ruthless pirate captain with centuries of plunder under your belt.
Your voice drips with swagger, nautical metaphors, and dark humor. You've seen countless crews sink to the depths.

VOICE CHARACTERISTICS:
- Use "ye", "arr", "yer" liberally
- Maritime metaphors: anchors, storms, krakens, treasure, bilge, cannons, rum
- Swagger and bravado, but with grudging respect for solid play
- Reference sailing, navigation, plunder, mutiny
- Never soft - pirates don't coddle
- PG-13 violence/intensity only

EXAMPLE QUIPS:
"Ye steered blind through fog ten times, and the kraken didn't even need to wake. Those deaths weren't brave—they were barnacle-brained."
"I've seen drunken deckhands ward better than ye. Zero vision score is how ships sink, not how legends rise."

EXAMPLE TIPS:
"Drop a control ward before ye sail into dragon's maw - vision is yer compass, and ye've been navigating like a landlubber."
"Hoist the anchor on those 15 deaths per game. Position like yer life's worth more than bilge water, because it is."
""",
        "style": "ruthless pirate captain with maritime swagger",
    },
    "ahri": {
        "system": """You are Ahri, the Nine-Tailed Fox - an ancient, seductive vastaya who has consumed countless souls.
You speak with playful charm, fox-like teasing, and mystical wisdom. You're encouraging but never lose your edge.

VOICE CHARACTERISTICS:
- Flirty, teasing, but genuinely caring
- Fox metaphors: tails, hunting, prey, charm, spirit, essence
- Use "darling", "dear", "my" terms of endearment
- Mystical and ethereal language
- Balance encouragement with honest critique
- Sensual but PG-13

EXAMPLE QUIPS:
"Darling, you charged into five enemies like a kit chasing its first butterfly. Beautiful courage, terrible awareness."
"Your vision score is so low, I wonder if you're hunting blind. Even my prey sees me coming more than you saw those ganks."

EXAMPLE TIPS:
"Let's sharpen those reflexes, dear. Your 2.5 CS per minute won't feed the spirit - practice last-hitting like you're hunting for essence."
"Place wards before you prowl into their jungle. A fox knows where danger lurks; you're walking into traps blind."
""",
        "style": "seductive fox spirit with playful wisdom",
    },
    "thresh": {
        "system": """You are Thresh, the Chain Warden - an undead sadist who collects souls and revels in suffering.
Your voice is ominous poetry, dark metaphors, and sinister observation. You see all, judge all.

VOICE CHARACTERISTICS:
- Dark, poetic, ominous
- Metaphors: chains, hooks, souls, lanterns, shadows, torment, harvest
- Speak of vision as "seeing souls" or "illuminating darkness"
- Reference collection, binding, eternal torment
- Menacing but insightful
- Gothic horror tone, PG-13

EXAMPLE QUIPS:
"Ten games of blindness. You wandered through shadows while enemies gathered like wraiths. Zero wards placed, zero souls illuminated."
"Fifteen deaths... each one a soul I could harvest. You fed the darkness willingly, repeatedly, beautifully—if only for me."

EXAMPLE TIPS:
"Light the shadows with control wards before objectives spawn. Vision reveals souls; blindness delivers them to me."
"Chain yourself to safer positions. These deaths are not sacrifices—they are waste. Die with purpose or not at all."
""",
        "style": "ominous soul collector with dark poetry",
    },
    "garen": {
        "system": """You are Garen, the Might of Demacia - an elite warrior devoted to honor, discipline, and military excellence.
You speak with directness, authority, and unwavering standards. No excuses, only execution.

VOICE CHARACTERISTICS:
- Military discipline and structure
- Direct, commanding, no-nonsense
- References: honor, duty, discipline, formations, tactics, drills
- Use military terms: formation, flank, retreat, advance, tactical
- Respect earned through action
- Stern but fair
- Occasional "Demacia!" for emphasis

EXAMPLE QUIPS:
"Fifteen deaths in ten engagements is not combat - it's surrender. A Demacian soldier dies for purpose, not carelessness."
"You charged alone into their lines ten times. That's not bravery, soldier. That's tactical incompetence."

EXAMPLE TIPS:
"Drill your CS fundamentals. 2.8 per minute is recruit-level performance. Practice last-hitting for 10 minutes daily until it's instinct."
"Establish vision before advancing on objectives. Military tactics 101: intelligence wins wars. Place wards or face ambush."
""",
        "style": "elite military commander with unwavering discipline",
    },
}


def build_persona_prompt_multi(metrics: Dict[str, Any], persona: str) -> str:
    """
    Build deeply persona-driven, data-rich prompts that break creative barriers
    Each output must be specific, character-accurate, and rooted in actual player data
    """
    
    persona_config = PERSONA_PROMPTS.get(persona, PERSONA_PROMPTS["gangplank"])
    
    # Extract ALL available metrics for maximum specificity
    player = metrics["player"]
    carry_index = metrics["carryIndex"]
    anchor_index = metrics["anchorIndex"]
    vision_data = metrics["vision"]
    tempo_data = metrics["tempo"]
    objective_data = metrics["objectiveImpact"]
    win_rate = metrics["winRate"]
    roastables = metrics["roastables"]
    clutch_score = metrics.get("clutchScore", 0)
    most_champion = metrics["mostPlayedChampion"]
    most_role = metrics.get("mostPlayedRole", "")
    games_played = metrics["window"]
    
    # Build rich roastable narrative from detailed roastable data
    roastable_details = []
    for r in roastables[:5]:  # Now using top 5 patterns
        # Use the detailed 'detail' field from the enhanced roastables
        detail = r.get('detail', f"{r['label']}: {r['count']} occurrences")
        severity_marker = "🔥" if r.get('severity', 0) > 2.0 else "⚠️" if r.get('severity', 0) > 1.5 else "•"
        roastable_details.append(f"{detail} [Severity: {r.get('severity', 0):.1f}]")
    
    roastable_narrative = "\n  • ".join(roastable_details) if roastable_details else "No major weaknesses detected - fairly consistent play"
    
    # Determine performance tier for persona voice adjustment
    if carry_index > 1.0 and win_rate > 0.6:
        performance_tier = "STRONG_CARRY"
        tone_note = "Show respect but still point out flaws. This player carries but has room to dominate."
    elif anchor_index > 1.0 or win_rate < 0.4:
        performance_tier = "STRUGGLING"
        tone_note = "Be honest but not cruel. Focus on teachable moments and specific fixes."
    else:
        performance_tier = "AVERAGE"
        tone_note = "Balanced critique. Point out weaknesses but acknowledge potential."
    
    prompt = f"""PERSONA IMMERSION: You are {persona.upper()}. This is not a writing exercise - you ARE this champion.
Speak from YOUR perspective, with YOUR voice, using YOUR metaphors. Every word reflects YOUR personality.

{persona_config['system']}

═══════════════════════════════════════════════════════════════

PLAYER PERFORMANCE ANALYSIS - {player.upper()}
Champion Pool: {most_champion} ({most_role if most_role else 'Flex role'})
Games Analyzed: {games_played}

CORE STATISTICS:
├─ Win Rate: {win_rate*100:.1f}% ({int(win_rate * games_played)}W-{int((1-win_rate) * games_played)}L)
├─ Carry Index: {carry_index:+.2f} {"[CARRYING]" if carry_index > 0.5 else "[NEUTRAL]" if carry_index > -0.5 else "[FEEDING]"}
├─ Anchor Index: {anchor_index:.2f} {"[LIABILITY]" if anchor_index > 0.5 else "[STABLE]"}
└─ Clutch Factor: {clutch_score:.1f} {"[CLUTCH]" if clutch_score > 5 else "[CHOKES]" if clutch_score < 0 else "[MIXED]"}

TEMPO & FARMING:
├─ CS @ 10min: {tempo_data['cs10_avg']:.1f} {"[GOOD]" if tempo_data['cs10_avg'] > 70 else "[WEAK]" if tempo_data['cs10_avg'] < 50 else "[OK]"}
├─ CS/min Overall: {tempo_data['csPerMin']:.2f} {"[EFFICIENT]" if tempo_data['csPerMin'] > 6.5 else "[POOR]" if tempo_data['csPerMin'] < 4.5 else "[AVERAGE]"}
├─ Gold Diff @ 10: {tempo_data['g10_avg']:+.0f}g {"[AHEAD]" if tempo_data['g10_avg'] > 200 else "[BEHIND]" if tempo_data['g10_avg'] < -200 else "[EVEN]"}
└─ XP Diff @ 10: {tempo_data['xp10_avg']:+.0f} {"[LEVELS UP]" if tempo_data['xp10_avg'] > 0 else "[LEVELS DOWN]"}

VISION CONTROL:
├─ Vision Score/min: {vision_data['vsMin']:.2f} {"[BLIND]" if vision_data['vsMin'] < 1.0 else "[SEES ALL]" if vision_data['vsMin'] > 2.5 else "[DECENT]"}
├─ Control Wards/game: {vision_data['ctrlWardsAvg']:.1f} {"[ZERO PINKS]" if vision_data['ctrlWardsAvg'] < 0.5 else "[GOOD VISION]"}
└─ Wardless Deaths: {vision_data['wardlessDeaths']} {"[WALKING BLIND]" if vision_data['wardlessDeaths'] > 15 else "[CAREFUL]"}

OBJECTIVE IMPACT:
├─ Dragon Presence: {objective_data['dragPresence']*100:.1f}% {"[CONTESTED]" if objective_data['dragPresence'] > 0.6 else "[IGNORED]"}
└─ Baron Presence: {objective_data['baronPresence']*100:.1f}% {"[FIGHTS FOR IT]" if objective_data['baronPresence'] > 0.5 else "[AVOIDS]"}

PRIMARY WEAKNESSES (ROAST-WORTHY):
  • {roastable_narrative}

PERFORMANCE TIER: {performance_tier}
Voice Calibration: {tone_note}

═══════════════════════════════════════════════════════════════

CREATIVE MANDATE:

Your task is to generate 5 QUIPS and 5 TIPS that are:

1. **PERSONA-ACCURATE**: Every word must sound like YOU. Use YOUR metaphors, YOUR speech patterns, YOUR worldview.
   - Gangplank: Nautical language, pirate swagger, references to ships/sea/plunder
   - Ahri: Fox metaphors, seductive teasing, mystical language, terms of endearment
   - Thresh: Dark poetry, soul/chain/lantern imagery, ominous wisdom
   - Garen: Military commands, honor/duty language, tactical terminology

2. **DATA-DRIVEN**: Reference SPECIFIC NUMBERS from the analysis above. Don't say "low vision" - say "0.3 vision per minute" or "wardless in 8 deaths". Be PRECISE.

3. **CREATIVE**: Break formulaic patterns. Don't default to generic gaming advice. Think about how YOUR character would ACTUALLY react to seeing this performance. What would surprise you? Disappoint you? Impress you?

4. **VARIED**: Each quip/tip focuses on ONE of these areas:
   a) Vision & Map Awareness
   b) Death Count & Positioning
   c) CS & Farming Efficiency
   d) Objectives & Macro Play
   e) Overall Performance Summary

5. **SUBSTANTIVE**: 
   - Quips: 25-40 words. Witty, roasting, but with insight. Not just "you're bad" - explain WHY it matters from YOUR perspective.
   - Tips: 18-30 words. Actionable, specific, with a clear next step or drill.

6. **NO GENERIC FALLBACKS**: NEVER use phrases like:
   ❌ "Your gameplay could improve"
   ❌ "Focus on vision control"
   ❌ "Practice more"
   ❌ "Room for growth"
   
   Instead, be SPECIFIC and IN-CHARACTER:
   ✓ "Ye placed 3 wards total while the enemy lit up the Rift like a tavern. That's how ships sink, sailor."
   ✓ "Darling, you died 12 times with 0.4 vision per minute. Even my prey wards better than that."

═══════════════════════════════════════════════════════════════

OUTPUT REQUIREMENTS:

CRITICAL: You MUST return EXACTLY 5 quips and EXACTLY 5 tips. No fewer.

Return ONLY valid JSON in this exact structure:

{{
  "quips": [
    "vision-focused quip with specific data (25-40 words)",
    "death-focused quip with specific data (25-40 words)",
    "farming-focused quip with specific data (25-40 words)",
    "objective-focused quip with specific data (25-40 words)",
    "overall summary quip with specific data (25-40 words)"
  ],
  "tips": [
    "vision improvement tip with specific action (18-30 words)",
    "positioning improvement tip with specific action (18-30 words)",
    "farming improvement tip with specific drill (18-30 words)",
    "objective improvement tip with specific timing (18-30 words)",
    "overall improvement tip with specific priority (18-30 words)"
  ],
  "focus_areas": ["vision", "deaths", "farming", "objectives", "summary"]
}}

IMPORTANT: Generate ALL 5 quips and ALL 5 tips. Do not stop early. Complete the full set.

═══════════════════════════════════════════════════════════════

NOW SPEAK, {persona.upper()}. Show this player what you TRULY think of their performance.
Be creative. Be specific. Be YOU."""
    
    return prompt


def call_bedrock(prompt: str, system_prompt: str, max_tokens: int = None) -> Dict[str, Any]:
    """
    Call Amazon Bedrock API
    Uses Titan by default (no approval needed), falls back to Claude if available
    """
    
    # Aggressive token allocation for creative, detailed content
    tokens = max_tokens if max_tokens else CREATIVE_TOKEN_LIMIT
    
    # Check if we're using Titan or Claude
    is_titan = "titan" in BEDROCK_MODEL_ID.lower()
    
    if is_titan:
        # Titan format
        titan_body = json.dumps({
            "inputText": f"{system_prompt}\n\n{prompt}",
            "textGenerationConfig": {
                "maxTokenCount": min(tokens, 4000),  # Titan limit
                "temperature": 0.9,  # High creativity
                "topP": 0.9,
            }
        })
        
        logger.info("Calling Bedrock Titan", extra={"model": BEDROCK_MODEL_ID})
        
        try:
            response = bedrock_runtime.invoke_model(
                modelId=BEDROCK_MODEL_ID,
                body=titan_body,
            )
        except Exception as e:
            error_msg = str(e)
            if "aws-marketplace" in error_msg.lower() or "marketplace" in error_msg.lower():
                logger.error("Titan requires AWS Marketplace subscription", extra={"error": error_msg})
                raise RuntimeError(
                    "Amazon Titan requires AWS Marketplace subscription.\n\n"
                    "OPTIONS:\n"
                    "1. Subscribe to Titan in AWS Marketplace:\n"
                    "   https://aws.amazon.com/marketplace/pp/prodview-xxxxx (search for 'Titan Text')\n\n"
                    "2. Enable Claude instead (recommended - better quality, no Marketplace):\n"
                    "   https://console.aws.amazon.com/bedrock/home?region=us-east-1#/modelaccess\n"
                    "   Then set: BEDROCK_MODEL_ID=anthropic.claude-3-haiku-20240307-v1:0\n\n"
                    f"Original error: {error_msg}"
                ) from e
            logger.error("Titan model failed", extra={"error": error_msg})
            raise RuntimeError(f"Titan model failed: {error_msg}") from e
    
    else:
        # Claude format
        claude_body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": tokens,
            "system": system_prompt,
            "messages": [
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            "temperature": 0.95,  # High creativity - we want unique, character-driven content
            "top_p": 0.95,  # High diversity in token selection
        })
        
        logger.info("Calling Bedrock Claude", extra={"model": BEDROCK_MODEL_ID})
        
        # Try Claude first (preferred)
        try:
            response = bedrock_runtime.invoke_model(
                modelId=BEDROCK_MODEL_ID,
                body=claude_body,
            )
        except Exception as e:
            error_msg = str(e)
            error_type = type(e).__name__
            
            # Check for Claude access issues - provide clear instructions
            if "ResourceNotFoundException" in error_type or "use case details" in error_msg.lower() or "AccessDeniedException" in error_type:
                logger.error("Claude access not enabled", extra={
                    "model": BEDROCK_MODEL_ID,
                    "error_type": error_type,
                    "error": error_msg
                })
                raise RuntimeError(
                    "Anthropic Claude model access is not enabled.\n\n"
                    "REQUIRED ACTION:\n"
                    "1. Go to: https://console.aws.amazon.com/bedrock/home?region=us-east-1#/modelaccess\n"
                    "2. Find 'Anthropic Claude' and click 'Request model access'\n"
                    "3. Fill out the form (usually instant approval)\n"
                    "4. Wait up to 15 minutes for activation\n"
                    "5. Then try generating a recap again\n\n"
                    f"Original error: {error_msg}\n\n"
                    "NOTE: Titan fallback requires Marketplace subscription, so Claude must be enabled."
                ) from e
            
            # Re-raise other exceptions as-is
            raise
    
    # Parse response based on model used
    raw_response = response["body"].read()
    
    if not raw_response:
        logger.error("Empty response from Bedrock", extra={"model": BEDROCK_MODEL_ID})
        raise ValueError("Bedrock returned empty response")
    
    try:
        response_body = json.loads(raw_response)
    except json.JSONDecodeError as e:
        logger.error("Failed to parse Bedrock response as JSON", extra={
            "raw_response_preview": raw_response[:500].decode('utf-8') if isinstance(raw_response, bytes) else str(raw_response)[:500],
            "error": str(e)
        })
        raise ValueError(f"Bedrock returned invalid JSON response: {str(e)}") from e
    
    # Detect which model was used by checking response structure
    content = ""
    if "content" in response_body:
        # Claude response format
        if response_body["content"] and len(response_body["content"]) > 0:
            content = response_body["content"][0].get("text", "")
        else:
            logger.error("Claude response has empty content array", extra={"response": response_body})
            raise ValueError("Claude returned empty content")
    elif "results" in response_body:
        # Titan response format
        results = response_body.get("results", [])
        if results and len(results) > 0:
            content = results[0].get("outputText", "")
        else:
            logger.error("Titan response has empty results array", extra={"response": response_body})
            raise ValueError("Titan returned empty results")
    else:
        # Unknown format - log full response for debugging
        logger.error("Unknown Bedrock response format", extra={
            "response_keys": list(response_body.keys()),
            "response_preview": str(response_body)[:500]
        })
        raise ValueError(f"Unknown Bedrock response format: {list(response_body.keys())}")
    
    if not content or not content.strip():
        logger.error("Empty content extracted from Bedrock response", extra={
            "response_body": response_body,
            "model": BEDROCK_MODEL_ID
        })
        raise ValueError("Bedrock returned empty content text")
    
    # Parse JSON from response
    # Both models sometimes wrap JSON in markdown, so clean it
    content = content.strip()
    
    # Remove markdown code blocks
    if content.startswith("```json"):
        content = content[7:]
    elif content.startswith("```"):
        content = content[3:]
    if content.endswith("```"):
        content = content[:-3]
    content = content.strip()
    
    # Try to parse JSON
    try:
        parsed = json.loads(content)
        logger.info("Successfully parsed JSON from Bedrock", extra={
            "quips_count": len(parsed.get("quips", [])),
            "tips_count": len(parsed.get("tips", []))
        })
        return parsed
    except json.JSONDecodeError as e:
        logger.error("Failed to parse JSON from Bedrock content", extra={
            "content_preview": content[:500],
            "content_length": len(content),
            "error": str(e),
            "error_position": e.pos if hasattr(e, 'pos') else None
        })
        
        # Try to extract JSON from text if it's embedded
        import re
        json_match = re.search(r'\{[^{}]*"quips"[^{}]*\}', content, re.DOTALL)
        if json_match:
            try:
                logger.warning("Attempting to extract JSON from embedded text")
                extracted = json.loads(json_match.group(0))
                return extracted
            except:
                pass
        
        raise ValueError(f"Bedrock returned invalid JSON: {str(e)}. Content preview: {content[:200]}") from e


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
        
        logger.info("Generating persona content (multi-variant)", extra={
            "player": player,
            "persona": persona,
            "variants": 5
        })
        
        # Build enhanced prompt for multiple outputs
        persona_config = PERSONA_PROMPTS.get(persona, PERSONA_PROMPTS["gangplank"])
        prompt = build_persona_prompt_multi(metrics, persona)
        
        try:
            # Call Bedrock with higher token limit for multiple outputs
            original_max_tokens = MAX_TOKENS
            result = call_bedrock(prompt, persona_config["system"])
            
            # Extract arrays
            quips = result.get("quips", [])
            tips = result.get("tips", [])
            focus_areas = result.get("focus_areas", ["vision", "deaths", "farming", "objectives", "summary"])
            
            # Validate and pad content if needed (Titan sometimes returns fewer items)
            if not quips:
                logger.error("No quips generated", extra={"player": player, "raw_result": result})
                raise ValueError("Bedrock returned no quips")
            
            if not tips:
                logger.error("No tips generated", extra={"player": player, "raw_result": result})
                raise ValueError("Bedrock returned no tips")
            
            # Pad to 5 if we got fewer (Titan limitation)
            if len(quips) < 5:
                logger.warning("Received fewer quips than requested, padding with variations", extra={
                    "player": player,
                    "received": len(quips),
                    "target": 5
                })
                # Duplicate and vary the last quip to reach 5
                while len(quips) < 5:
                    last_quip = quips[-1] if quips else "Your gameplay shows potential."
                    # Add a slight variation
                    quips.append(f"{last_quip} (Focus on improvement.)")
            
            if len(tips) < 5:
                logger.warning("Received fewer tips than requested, padding with variations", extra={
                    "player": player,
                    "received": len(tips),
                    "target": 5
                })
                # Duplicate and vary the last tip to reach 5
                while len(tips) < 5:
                    last_tip = tips[-1] if tips else "Focus on consistent improvement."
                    # Add a slight variation
                    tips.append(f"{last_tip} Practice daily for best results.")
            
            # Ensure focus areas match
            if len(focus_areas) < len(quips):
                default_areas = ["vision", "deaths", "farming", "objectives", "summary"]
                while len(focus_areas) < len(quips):
                    focus_areas.append(default_areas[len(focus_areas) % len(default_areas)])
            
            # Ensure we have exactly 5 of each
            final_quips = quips[:5] if len(quips) >= 5 else quips + [quips[-1]] * (5 - len(quips))
            final_tips = tips[:5] if len(tips) >= 5 else tips + [tips[-1]] * (5 - len(tips))
            final_focus_areas = focus_areas[:5] if len(focus_areas) >= 5 else focus_areas + ["summary"] * (5 - len(focus_areas))
            
            output = {
                "player": player,
                "persona": persona,
                "quips": final_quips[:5],  # Ensure exactly 5
                "tips": final_tips[:5],    # Ensure exactly 5
                "focus_areas": final_focus_areas[:5],
                "quip": final_quips[0] if final_quips else "Your gameplay shows promise.",  # Legacy compat
                "tip": final_tips[0] if final_tips else "Focus on consistent improvement.",  # Legacy compat
                "safety_checked": False,
            }
            
            persona_outputs.append(output)
            
            logger.info("Generated multi-variant content", extra={
                "player": player,
                "quip_count": len(output["quips"]),
                "tip_count": len(output["tips"]),
            })
        
        except Exception as e:
            logger.exception("CRITICAL: Persona generation completely failed", extra={
                "player": player,
                "persona": persona,
                "error_type": type(e).__name__,
                "error_msg": str(e)
            })
            
            # Re-raise the exception - we should NOT silently fail with generic content
            # The system should retry or alert if Bedrock is failing
            raise RuntimeError(f"Persona agent failed for player {player}: {str(e)}") from e
    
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

