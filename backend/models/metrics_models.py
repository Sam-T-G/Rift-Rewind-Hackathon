"""
Metrics models representing computed statistics and rollups
Schema follows specification from Rift_Agentic_Scaffold.md
"""

from typing import List, Optional
from pydantic import BaseModel, Field


class RoastableEvent(BaseModel):
    """A notable mistake or pattern worth mentioning"""
    
    label: str = Field(..., description="Event type label")
    count: int = Field(..., description="Number of occurrences")
    best_example: str = Field(..., description="Timestamp of best example (MM:SS)")
    severity: float = Field(default=1.0, ge=0, le=3, description="Impact level")


class TempoMetrics(BaseModel):
    """Early game tempo and laning phase metrics"""
    
    cs10_avg: float = Field(..., description="Average CS at 10 minutes")
    csPerMin: float = Field(..., description="Average CS per minute")
    g10_avg: float = Field(..., description="Average gold diff at 10 minutes")
    xp10_avg: float = Field(..., description="Average XP diff at 10 minutes")


class VisionMetrics(BaseModel):
    """Vision control metrics"""
    
    vsMin: float = Field(..., description="Vision score per minute")
    ctrlWardsAvg: float = Field(..., description="Average control wards purchased")
    wardlessDeaths: int = Field(..., description="Deaths with no nearby ward")


class ObjectiveMetrics(BaseModel):
    """Objective presence and impact"""
    
    dragPresence: float = Field(..., ge=0, le=1, description="Presence at dragon takes")
    baronPresence: float = Field(..., ge=0, le=1, description="Presence at baron takes")
    firstBloodRate: Optional[float] = Field(None, description="First blood participation rate")


class DuoSynergyMetrics(BaseModel):
    """Synergy metrics when playing with a friend"""
    
    with_summoner: str = Field(..., description="Friend summoner name")
    sharedKP: float = Field(..., ge=0, le=1, description="Shared kill participation")
    objCoPresence: float = Field(..., ge=0, le=1, description="Objective co-presence rate")
    winRate: float = Field(..., ge=0, le=1, description="Win rate when playing together")
    gamesPlayed: int = Field(..., description="Games played together")


class MetricsRollup(BaseModel):
    """
    Complete metrics rollup for a player across N matches
    This is the core output from Metrics Agent to Persona Agent
    """
    
    player: str = Field(..., description="Summoner name")
    persona: str = Field(..., description="Selected persona")
    window: int = Field(..., description="Number of matches analyzed")
    
    # Core indices
    carryIndex: float = Field(..., description="Overall carry performance (z-score)")
    anchorIndex: float = Field(..., description="Anchor/liability score (z-score)")
    clutchScore: float = Field(..., description="Late-game performance")
    
    # Detailed metrics
    tempo: TempoMetrics = Field(..., description="Laning phase metrics")
    vision: VisionMetrics = Field(..., description="Vision control")
    objectiveImpact: ObjectiveMetrics = Field(..., description="Objective participation")
    
    # Optional duo metrics
    duoSynergy: Optional[DuoSynergyMetrics] = Field(None, description="Friend synergy metrics")
    
    # Roastable patterns
    roastables: List[RoastableEvent] = Field(default_factory=list, description="Notable mistakes")
    
    # Additional context
    winRate: float = Field(..., ge=0, le=1, description="Win rate in window")
    mostPlayedChampion: str = Field(..., description="Most played champion")
    mostPlayedRole: str = Field(..., description="Most played role")
    
    class Config:
        json_schema_extra = {
            "example": {
                "player": "PlayerOne",
                "persona": "gangplank",
                "window": 10,
                "carryIndex": 0.73,
                "anchorIndex": 1.31,
                "clutchScore": 2.0,
                "tempo": {
                    "cs10_avg": 62,
                    "csPerMin": 6.5,
                    "g10_avg": -220,
                    "xp10_avg": -150,
                },
                "vision": {
                    "vsMin": 0.6,
                    "ctrlWardsAvg": 1.2,
                    "wardlessDeaths": 3,
                },
                "objectiveImpact": {
                    "dragPresence": 0.58,
                    "baronPresence": 0.46,
                },
                "roastables": [
                    {
                        "label": "flash_oops",
                        "count": 3,
                        "best_example": "27:14",
                        "severity": 2.0,
                    }
                ],
                "winRate": 0.6,
                "mostPlayedChampion": "Ahri",
                "mostPlayedRole": "MID",
            }
        }

