"""
Request models for API endpoints
All models follow JSON schema specifications from the scaffold document
"""

from typing import List, Literal
from pydantic import BaseModel, Field, validator


class RecapRequest(BaseModel):
    """Request model for solo recap"""
    
    mode: Literal["solo", "friends"] = "solo"
    region: str = Field(..., description="Riot Games region code (e.g., NA1, EUW1)")
    summoners: List[str] = Field(..., min_items=1, max_items=10)
    n_matches: int = Field(default=10, ge=1, le=20, description="Number of recent matches")
    persona: str = Field(default="gangplank", description="Champion persona for narration")
    outputs: List[Literal["card_png", "quip_text", "tip_text", "tts_mp3"]] = Field(
        default=["card_png", "quip_text", "tip_text"]
    )
    
    @validator("region")
    def validate_region(cls, v):
        valid_regions = [
            "BR1", "EUN1", "EUW1", "JP1", "KR", "LA1", "LA2",
            "NA1", "OC1", "TR1", "RU", "PH2", "SG2", "TH2", "TW2", "VN2"
        ]
        if v.upper() not in valid_regions:
            raise ValueError(f"Invalid region. Must be one of: {', '.join(valid_regions)}")
        return v.upper()
    
    @validator("persona")
    def validate_persona(cls, v):
        valid_personas = ["gangplank", "ahri", "thresh", "garen"]
        if v.lower() not in valid_personas:
            raise ValueError(f"Invalid persona. Must be one of: {', '.join(valid_personas)}")
        return v.lower()


class FriendsRecapRequest(RecapRequest):
    """Request model for friends recap with additional comparison features"""
    
    mode: Literal["friends"] = "friends"
    summoners: List[str] = Field(..., min_items=2, max_items=5, description="List of friend summoner names")

