"""
Sharepack Agent
Generates shareable PNG cards and TTS audio using Polly
Final artifact generation step
"""

import json
import os
import io
from typing import Dict, Any
import time
import boto3
from PIL import Image, ImageDraw, ImageFont
from aws_lambda_powertools import Logger, Tracer

logger = Logger()
tracer = Tracer()

s3_client = boto3.client("s3")
polly_client = boto3.client("polly")

ARTIFACTS_BUCKET = os.environ["ARTIFACTS_BUCKET"]

# Card dimensions
PORTRAIT_SIZE = (1080, 1350)
LANDSCAPE_SIZE = (1920, 1080)

# Polly voice mapping for personas
PERSONA_VOICES = {
    "gangplank": "Matthew",  # Deep, authoritative
    "ahri": "Joanna",  # Smooth, confident
    "thresh": "Brian",  # British, ominous
    "garen": "Matthew",  # Strong, commanding
}


def generate_card_image(
    player: str,
    quip: str,
    tip: str,
    metrics: Dict[str, Any],
    persona: str,
    size: tuple,
) -> io.BytesIO:
    """
    Generate a PNG card with player stats and persona content
    Simplified version - full implementation would use better graphics
    """
    
    width, height = size
    
    # Create image with dark background
    img = Image.new("RGB", size, color=(15, 25, 35))
    draw = ImageDraw.Draw(img)
    
    # Try to load fonts (fallback to default if not available)
    try:
        title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 48)
        header_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 32)
        body_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24)
        small_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
    except:
        title_font = ImageFont.load_default()
        header_font = ImageFont.load_default()
        body_font = ImageFont.load_default()
        small_font = ImageFont.load_default()
    
    y_offset = 60
    
    # Title
    draw.text((width // 2, y_offset), "RIFT REWIND", font=title_font, fill=(255, 215, 0), anchor="mt")
    y_offset += 80
    
    # Player name
    draw.text((width // 2, y_offset), player, font=header_font, fill=(255, 255, 255), anchor="mt")
    y_offset += 60
    
    # Stats section
    carry_idx = metrics["carryIndex"]
    anchor_idx = metrics["anchorIndex"]
    win_rate = metrics["winRate"]
    
    stats_text = f"Carry Index: {carry_idx:+.2f}  |  Anchor Index: {anchor_idx:+.2f}  |  Win Rate: {win_rate:.1%}"
    draw.text((width // 2, y_offset), stats_text, font=small_font, fill=(200, 200, 200), anchor="mt")
    y_offset += 80
    
    # Champion and role
    champ_text = f"{metrics['mostPlayedChampion']} • {metrics['mostPlayedRole']}"
    draw.text((width // 2, y_offset), champ_text, font=body_font, fill=(100, 200, 255), anchor="mt")
    y_offset += 100
    
    # Quip section (highlighted)
    draw.rectangle([(60, y_offset), (width - 60, y_offset + 150)], fill=(25, 35, 45))
    
    # Wrap quip text
    quip_lines = wrap_text(quip, width - 140, body_font, draw)
    text_y = y_offset + 20
    for line in quip_lines:
        draw.text((width // 2, text_y), line, font=body_font, fill=(255, 200, 100), anchor="mt")
        text_y += 35
    
    y_offset += 170
    
    # Tip section
    draw.text((width // 2, y_offset), "COACHING TIP", font=small_font, fill=(150, 150, 150), anchor="mt")
    y_offset += 35
    
    tip_lines = wrap_text(tip, width - 120, small_font, draw)
    for line in tip_lines:
        draw.text((width // 2, y_offset), line, font=small_font, fill=(200, 255, 200), anchor="mt")
        y_offset += 28
    
    y_offset += 60
    
    # Badges section
    if metrics.get("roastables"):
        draw.text((width // 2, y_offset), "NOTABLE PATTERNS", font=small_font, fill=(150, 150, 150), anchor="mt")
        y_offset += 30
        
        for roastable in metrics["roastables"][:2]:
            badge_text = f"• {roastable['label'].replace('_', ' ').title()}: {roastable['count']}x"
            draw.text((width // 2, y_offset), badge_text, font=small_font, fill=(255, 150, 150), anchor="mt")
            y_offset += 25
    
    # Footer
    footer_y = height - 40
    draw.text((width // 2, footer_y), "Powered by AWS & Riot Games API", font=small_font, fill=(100, 100, 100), anchor="mt")
    
    # Save to bytes
    img_bytes = io.BytesIO()
    img.save(img_bytes, format="PNG", optimize=True)
    img_bytes.seek(0)
    
    return img_bytes


def wrap_text(text: str, max_width: int, font: ImageFont.ImageFont, draw: ImageDraw.Draw) -> list:
    """Wrap text to fit within max_width"""
    
    words = text.split()
    lines = []
    current_line = []
    
    for word in words:
        test_line = " ".join(current_line + [word])
        bbox = draw.textbbox((0, 0), test_line, font=font)
        width = bbox[2] - bbox[0]
        
        if width <= max_width:
            current_line.append(word)
        else:
            if current_line:
                lines.append(" ".join(current_line))
            current_line = [word]
    
    if current_line:
        lines.append(" ".join(current_line))
    
    return lines


def generate_tts_audio(text: str, persona: str) -> io.BytesIO:
    """Generate TTS audio using Amazon Polly"""
    
    voice_id = PERSONA_VOICES.get(persona, "Matthew")
    
    logger.info("Generating TTS", extra={
        "voice_id": voice_id,
        "text_length": len(text)
    })
    
    try:
        response = polly_client.synthesize_speech(
            Text=text,
            OutputFormat="mp3",
            VoiceId=voice_id,
            Engine="neural",
        )
        
        audio_stream = response["AudioStream"].read()
        audio_bytes = io.BytesIO(audio_stream)
        
        return audio_bytes
    
    except Exception as e:
        logger.exception("TTS generation failed")
        return None


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Sharepack Agent entry point
    Generates final artifacts (PNG cards, TTS audio)
    """
    
    job_id = event["jobId"]
    content_data = event["content"]
    outputs_requested = event.get("outputs", ["card_png", "quip_text", "tip_text"])
    
    persona_outputs = content_data.get("personaOutputs", [])
    metrics_list = content_data.get("metrics", [])
    
    if not persona_outputs:
        raise ValueError("No persona outputs provided")
    
    logger.info("Sharepack Agent starting", extra={
        "job_id": job_id,
        "outputs": outputs_requested
    })
    
    artifacts = []
    
    # Process each player
    for output, metrics in zip(persona_outputs, metrics_list):
        player = output["player"]
        persona = output["persona"]
        quip = output["quip"]
        tip = output["tip"]
        
        player_slug = player.replace(" ", "_").lower()
        
        logger.info("Generating artifacts", extra={
            "player": player,
            "job_id": job_id
        })
        
        artifact_urls = {
            "player": player,
            "persona": persona,
        }
        
        # Generate PNG card(s)
        if "card_png" in outputs_requested:
            # Portrait card
            portrait_bytes = generate_card_image(
                player, quip, tip, metrics, persona, PORTRAIT_SIZE
            )
            
            s3_key = f"cards/{job_id}_{player_slug}_portrait.png"
            s3_client.put_object(
                Bucket=ARTIFACTS_BUCKET,
                Key=s3_key,
                Body=portrait_bytes.getvalue(),
                ContentType="image/png",
            )
            
            artifact_urls["card_portrait"] = s3_key
            
            logger.info("Uploaded portrait card", extra={"s3_key": s3_key})
        
        # Save text outputs as JSON
        if "quip_text" in outputs_requested or "tip_text" in outputs_requested:
            text_data = {
                "quip": quip,
                "tip": tip,
                "player": player,
                "persona": persona,
            }
            
            s3_key = f"quips/{job_id}_{player_slug}.json"
            s3_client.put_object(
                Bucket=ARTIFACTS_BUCKET,
                Key=s3_key,
                Body=json.dumps(text_data, indent=2),
                ContentType="application/json",
            )
            
            artifact_urls["quip_json"] = s3_key
        
        # Generate TTS audio
        if "tts_mp3" in outputs_requested:
            combined_text = f"{quip} {tip}"
            audio_bytes = generate_tts_audio(combined_text, persona)
            
            if audio_bytes:
                s3_key = f"audio/{job_id}_{player_slug}.mp3"
                s3_client.put_object(
                    Bucket=ARTIFACTS_BUCKET,
                    Key=s3_key,
                    Body=audio_bytes.getvalue(),
                    ContentType="audio/mpeg",
                )
                
                artifact_urls["tts_audio"] = s3_key
                
                logger.info("Uploaded TTS audio", extra={"s3_key": s3_key})
        
        artifacts.append(artifact_urls)
    
    # Save complete metrics JSON
    metrics_s3_key = f"metrics/{job_id}_complete.json"
    s3_client.put_object(
        Bucket=ARTIFACTS_BUCKET,
        Key=metrics_s3_key,
        Body=json.dumps({
            "jobId": job_id,
            "metrics": metrics_list,
            "outputs": persona_outputs,
            "generated_at": int(time.time()),
        }, indent=2),
        ContentType="application/json",
    )
    
    logger.info("Sharepack Agent complete", extra={
        "job_id": job_id,
        "artifact_count": len(artifacts)
    })
    
    return {
        "jobId": job_id,
        "status": "completed",
        "artifacts": artifacts,
        "metrics_json": metrics_s3_key,
        "generated_at": int(time.time()),
    }

