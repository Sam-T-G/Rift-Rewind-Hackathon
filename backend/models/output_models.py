"""
Output models for persona-generated content and final artifacts
"""

from typing import List, Optional
from pydantic import BaseModel, Field


class PersonaOutput(BaseModel):
    """
    Generated content from Persona Agent
    Contains champion-voiced quips and coaching tips
    """
    
    quips: List[str] = Field(..., min_items=1, description="Multiple witty quips in persona voice")
    tips: List[str] = Field(..., min_items=1, description="Multiple actionable coaching tips")
    focus_areas: List[str] = Field(default_factory=list, description="Areas each quip/tip focuses on")
    persona: str = Field(..., description="Persona used for generation")
    safety_checked: bool = Field(default=False, description="Passed safety review")
    
    # Legacy fields for backwards compatibility
    quip: Optional[str] = Field(None, description="Primary quip (backwards compat)")
    tip: Optional[str] = Field(None, description="Primary tip (backwards compat)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "quip": "Ye sailed blind into dragon's maw twice. Even the kraken winced.",
                "tip": "Drop a control ward before contests; your wardless deaths tripled around objectives.",
                "persona": "gangplank",
                "safety_checked": True,
            }
        }


class CardMetadata(BaseModel):
    """Metadata for generated card"""
    
    format: str = Field(..., description="Card format (portrait, landscape)")
    width: int = Field(..., description="Width in pixels")
    height: int = Field(..., description="Height in pixels")
    s3_key: str = Field(..., description="S3 object key")
    cdn_url: str = Field(..., description="CloudFront URL")


class AudioMetadata(BaseModel):
    """Metadata for generated TTS audio"""
    
    duration_seconds: float = Field(..., description="Audio duration")
    voice_id: str = Field(..., description="Polly voice ID used")
    s3_key: str = Field(..., description="S3 object key")
    cdn_url: str = Field(..., description="CloudFront URL")


class SharepackOutput(BaseModel):
    """
    Final output package from Sharepack Agent
    Contains all generated artifacts and their URLs
    """
    
    jobId: str = Field(..., description="Job ID for tracking")
    status: str = Field(..., description="Generation status")
    
    # Text outputs
    quip: Optional[str] = Field(None, description="Generated quip")
    tip: Optional[str] = Field(None, description="Generated tip")
    
    # Visual outputs
    card_portrait: Optional[CardMetadata] = Field(None, description="Portrait card (1080x1350)")
    card_landscape: Optional[CardMetadata] = Field(None, description="Landscape card (1920x1080)")
    
    # Audio output
    tts_audio: Optional[AudioMetadata] = Field(None, description="TTS audio clip")
    
    # Raw data URL
    metrics_json_url: Optional[str] = Field(None, description="Full metrics JSON URL")
    
    # Metadata
    generated_at: int = Field(..., description="Generation timestamp (Unix)")
    player: str = Field(..., description="Primary player name")
    persona: str = Field(..., description="Persona used")
    
    class Config:
        json_schema_extra = {
            "example": {
                "jobId": "job_abc123",
                "status": "completed",
                "quip": "Ye sailed blind into dragon's maw twice.",
                "tip": "Drop a control ward before contests.",
                "card_portrait": {
                    "format": "portrait",
                    "width": 1080,
                    "height": 1350,
                    "s3_key": "cards/job_abc123_portrait.png",
                    "cdn_url": "https://cdn.example.com/cards/job_abc123_portrait.png",
                },
                "tts_audio": {
                    "duration_seconds": 8.5,
                    "voice_id": "Matthew",
                    "s3_key": "audio/job_abc123.mp3",
                    "cdn_url": "https://cdn.example.com/audio/job_abc123.mp3",
                },
                "generated_at": 1730611200,
                "player": "PlayerOne",
                "persona": "gangplank",
            }
        }

