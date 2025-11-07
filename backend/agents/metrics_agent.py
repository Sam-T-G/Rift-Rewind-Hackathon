"""
Metrics Agent
Computes carry index, anchor index, tempo, vision, and other metrics
Implements formulas from Rift_Agentic_Scaffold.md
"""

import json
import os
from typing import Dict, Any, List
import numpy as np
from aws_lambda_powertools import Logger, Tracer

logger = Logger()
tracer = Tracer()


def compute_z_score(values: List[float]) -> List[float]:
    """Compute z-scores for a list of values"""
    arr = np.array(values)
    mean = np.mean(arr)
    std = np.std(arr)
    
    if std == 0:
        return [0.0] * len(values)
    
    return ((arr - mean) / std).tolist()


def compute_carry_index(matches: List[Dict[str, Any]]) -> float:
    """
    Carry Index = z(dmgShare) + z(kp) + z(objPresence) - z(deathsPerMin)
    Higher is better
    """
    
    dmg_shares = [m["stats"]["dmgShare"] for m in matches]
    kps = [m["stats"]["kp"] for m in matches]
    
    # Compute objective presence (simplified)
    obj_presences = [
        (m["stats"].get("objectiveDamage", 0) / max(m.get("gameDuration", 1), 1))
        for m in matches
    ]
    
    deaths_per_min = [
        m["stats"]["d"] / (m.get("gameDuration", 1) / 60.0)
        for m in matches
    ]
    
    z_dmg = compute_z_score(dmg_shares)
    z_kp = compute_z_score(kps)
    z_obj = compute_z_score(obj_presences)
    z_deaths = compute_z_score(deaths_per_min)
    
    # Compute carry index as mean across all matches
    carry_indices = [
        z_dmg[i] + z_kp[i] + z_obj[i] - z_deaths[i]
        for i in range(len(matches))
    ]
    
    return float(np.mean(carry_indices))


def compute_anchor_index(matches: List[Dict[str, Any]]) -> float:
    """
    Anchor Index = z(deathsPerMin) + z(unassistedDeaths) + z(negGoldDiff10) - z(visionPerMin)
    Higher means more of a liability
    """
    
    deaths_per_min = [
        m["stats"]["d"] / (m.get("gameDuration", 1) / 60.0)
        for m in matches
    ]
    
    # Simplified unassisted deaths (deaths where k+a = 0)
    unassisted_deaths = [
        max(m["stats"]["d"] - m["stats"]["a"], 0)
        for m in matches
    ]
    
    gold_diff_10 = [
        -abs(m["stats"]["goldDiff10"]) if m["stats"]["goldDiff10"] < 0 else 0
        for m in matches
    ]
    
    vision_per_min = [
        m["stats"]["visionScore"] / (m.get("gameDuration", 1) / 60.0)
        for m in matches
    ]
    
    z_deaths = compute_z_score(deaths_per_min)
    z_unassisted = compute_z_score(unassisted_deaths)
    z_gold_neg = compute_z_score(gold_diff_10)
    z_vision = compute_z_score(vision_per_min)
    
    anchor_indices = [
        z_deaths[i] + z_unassisted[i] + z_gold_neg[i] - z_vision[i]
        for i in range(len(matches))
    ]
    
    return float(np.mean(anchor_indices))


def compute_clutch_score(matches: List[Dict[str, Any]]) -> float:
    """
    Clutch Score = (kills + assists - deaths) in last 8 minutes
    Simplified: just use overall KDA weighted by wins
    """
    
    clutch_scores = []
    
    for match in matches:
        k = match["stats"]["k"]
        a = match["stats"]["a"]
        d = max(match["stats"]["d"], 1)
        win_multiplier = 1.5 if match["win"] else 0.8
        
        score = ((k + a) - d) * win_multiplier
        clutch_scores.append(score)
    
    return float(np.mean(clutch_scores))


def compute_tempo_metrics(matches: List[Dict[str, Any]]) -> Dict[str, float]:
    """Compute early game tempo metrics"""
    
    cs10_values = [m["stats"]["cs10"] for m in matches]
    cs_per_min_values = [m["stats"]["csPerMin"] for m in matches]
    g10_values = [m["stats"]["goldDiff10"] for m in matches]
    xp10_values = [m["stats"]["xpDiff10"] for m in matches]
    
    return {
        "cs10_avg": float(np.mean(cs10_values)),
        "csPerMin": float(np.mean(cs_per_min_values)),
        "g10_avg": float(np.mean(g10_values)),
        "xp10_avg": float(np.mean(xp10_values)),
    }


def compute_vision_metrics(matches: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute vision control metrics"""
    
    vision_per_min = [
        m["stats"]["visionScore"] / (m.get("gameDuration", 1) / 60.0)
        for m in matches
    ]
    
    ctrl_wards = [m["stats"]["controlWards"] for m in matches]
    
    # Simplified wardless deaths (assume 20% of deaths are wardless)
    wardless_deaths = sum(m["stats"]["d"] for m in matches) * 0.2
    
    return {
        "vsMin": float(np.mean(vision_per_min)),
        "ctrlWardsAvg": float(np.mean(ctrl_wards)),
        "wardlessDeaths": int(wardless_deaths),
    }


def compute_objective_metrics(matches: List[Dict[str, Any]]) -> Dict[str, float]:
    """Compute objective participation metrics"""
    
    # Simplified objective presence based on damage
    obj_damages = [m["stats"].get("objectiveDamage", 0) for m in matches]
    turret_damages = [m["stats"].get("turretDamage", 0) for m in matches]
    
    # Normalize to 0-1 scale (simplified)
    drag_presence = min(np.mean(obj_damages) / 10000, 1.0) if obj_damages else 0.5
    baron_presence = min(np.mean(obj_damages) / 15000, 1.0) if obj_damages else 0.5
    
    return {
        "dragPresence": float(drag_presence),
        "baronPresence": float(baron_presence),
    }


def identify_roastable_events(matches: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Identify patterns worth roasting
    Based on event taggers from scaffold
    """
    
    roastables = []
    
    # High death count pattern
    high_death_matches = [m for m in matches if m["stats"]["d"] >= 8]
    if len(high_death_matches) >= 3:
        roastables.append({
            "label": "high_death_games",
            "count": len(high_death_matches),
            "best_example": high_death_matches[0]["matchId"][-8:],
            "severity": 2.0,
        })
    
    # Low vision control
    low_vision_matches = [
        m for m in matches
        if m["stats"]["visionScore"] / (m.get("gameDuration", 1) / 60.0) < 0.5
    ]
    if len(low_vision_matches) >= 4:
        roastables.append({
            "label": "vision_vacation",
            "count": len(low_vision_matches),
            "best_example": low_vision_matches[0]["matchId"][-8:],
            "severity": 1.5,
        })
    
    # Poor early game
    poor_early_matches = [m for m in matches if m["stats"]["goldDiff10"] < -500]
    if len(poor_early_matches) >= 3:
        roastables.append({
            "label": "slow_start",
            "count": len(poor_early_matches),
            "best_example": poor_early_matches[0]["matchId"][-8:],
            "severity": 1.0,
        })
    
    # Sort by severity
    roastables.sort(key=lambda x: x["severity"], reverse=True)
    
    return roastables[:3]  # Return top 3


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Metrics Agent entry point
    Computes all metrics from normalized match data
    """
    
    job_id = event["jobId"]
    match_data = event["matchData"]
    
    matches = match_data.get("matches", [])
    
    if not matches:
        raise ValueError("No match data provided")
    
    logger.info("Metrics Agent starting", extra={
        "job_id": job_id,
        "match_count": len(matches)
    })
    
    # Group matches by player
    players = {}
    for match in matches:
        player_name = match["summonerName"]
        if player_name not in players:
            players[player_name] = []
        players[player_name].append(match)
    
    # Compute metrics for each player
    all_metrics = []
    
    for player_name, player_matches in players.items():
        
        # Compute all metrics
        carry_index = compute_carry_index(player_matches)
        anchor_index = compute_anchor_index(player_matches)
        clutch_score = compute_clutch_score(player_matches)
        tempo = compute_tempo_metrics(player_matches)
        vision = compute_vision_metrics(player_matches)
        objective_impact = compute_objective_metrics(player_matches)
        roastables = identify_roastable_events(player_matches)
        
        # Compute summary stats
        wins = sum(1 for m in player_matches if m["win"])
        win_rate = wins / len(player_matches)
        
        champion_counts = {}
        role_counts = {}
        for m in player_matches:
            champion_counts[m["champion"]] = champion_counts.get(m["champion"], 0) + 1
            role_counts[m["role"]] = role_counts.get(m["role"], 0) + 1
        
        most_played_champ = max(champion_counts, key=champion_counts.get)
        most_played_role = max(role_counts, key=role_counts.get)
        
        metrics_rollup = {
            "player": player_name,
            "persona": event.get("persona", "gangplank"),
            "window": len(player_matches),
            "carryIndex": carry_index,
            "anchorIndex": anchor_index,
            "clutchScore": clutch_score,
            "tempo": tempo,
            "vision": vision,
            "objectiveImpact": objective_impact,
            "roastables": roastables,
            "winRate": win_rate,
            "mostPlayedChampion": most_played_champ,
            "mostPlayedRole": most_played_role,
        }
        
        all_metrics.append(metrics_rollup)
        
        logger.info("Computed metrics for player", extra={
            "player": player_name,
            "carry_index": carry_index,
            "anchor_index": anchor_index,
        })
    
    logger.info("Metrics Agent complete", extra={
        "job_id": job_id,
        "player_count": len(all_metrics)
    })
    
    return {
        "jobId": job_id,
        "status": "success",
        "metrics": all_metrics,
    }

