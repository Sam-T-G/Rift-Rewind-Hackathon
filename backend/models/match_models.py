"""
Match data models representing normalized participant data from Riot API
Schema follows specification from Rift_Agentic_Scaffold.md
"""

from typing import List, Optional
from pydantic import BaseModel, Field


class MatchEvent(BaseModel):
    """Individual tagged event within a match"""
    
    t: str = Field(..., description="Timestamp in MM:SS format")
    type: str = Field(..., description="Event type (e.g., death_facecheck, flash_then_death)")
    pos: Optional[List[int]] = Field(None, description="[x, y] position on map")
    details: Optional[dict] = Field(None, description="Additional event details")


class ParticipantStats(BaseModel):
    """Core statistics for a participant in a match"""
    
    k: int = Field(..., description="Kills")
    d: int = Field(..., description="Deaths")
    a: int = Field(..., description="Assists")
    cs10: int = Field(..., description="CS at 10 minutes")
    csPerMin: float = Field(..., description="CS per minute")
    goldDiff10: int = Field(..., description="Gold difference at 10 minutes")
    xpDiff10: int = Field(..., description="XP difference at 10 minutes")
    visionScore: int = Field(..., description="Vision score")
    controlWards: int = Field(..., description="Control wards purchased")
    dmgShare: float = Field(..., ge=0, le=1, description="Damage share of team (0-1)")
    kp: float = Field(..., ge=0, le=1, description="Kill participation (0-1)")
    dmgTaken: Optional[int] = Field(None, description="Total damage taken")
    goldEarned: Optional[int] = Field(None, description="Total gold earned")
    turretDamage: Optional[int] = Field(None, description="Damage to turrets")
    objectiveDamage: Optional[int] = Field(None, description="Damage to objectives")


class NormalizedParticipant(BaseModel):
    """
    Normalized participant data for a single match
    This is the core data contract between Data Agent and Metrics Agent
    """
    
    matchId: str = Field(..., description="Riot match ID")
    ts_start: int = Field(..., description="Match start timestamp (Unix)")
    queue: int = Field(..., description="Queue ID (420=ranked solo, 440=ranked flex)")
    puuid: str = Field(..., description="Player UUID")
    summonerName: str = Field(..., description="Summoner name")
    champion: str = Field(..., description="Champion played")
    role: str = Field(..., description="Role (TOP, JUNGLE, MID, ADC, SUPPORT)")
    teamId: int = Field(..., description="Team ID (100=blue, 200=red)")
    win: bool = Field(..., description="Match outcome")
    stats: ParticipantStats = Field(..., description="Match statistics")
    events: List[MatchEvent] = Field(default_factory=list, description="Tagged events")
    gameDuration: Optional[int] = Field(None, description="Game duration in seconds")
    
    class Config:
        json_schema_extra = {
            "example": {
                "matchId": "NA1_4567890123",
                "ts_start": 1730611200,
                "queue": 420,
                "puuid": "abc123...",
                "summonerName": "PlayerOne",
                "champion": "Ahri",
                "role": "MID",
                "teamId": 100,
                "win": True,
                "stats": {
                    "k": 7,
                    "d": 2,
                    "a": 12,
                    "cs10": 68,
                    "csPerMin": 7.2,
                    "goldDiff10": 320,
                    "xpDiff10": 180,
                    "visionScore": 24,
                    "controlWards": 2,
                    "dmgShare": 0.29,
                    "kp": 0.73,
                },
                "events": [
                    {"t": "13:22", "type": "death_facecheck", "pos": [5200, 7600]}
                ],
                "gameDuration": 1847,
            }
        }

