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
    Identify patterns worth roasting - comprehensive detection system
    Returns detailed, data-rich roastable patterns for persona agents
    """
    
    roastables = []
    
    # 1. DEATH PATTERNS
    # High death count pattern (8+ deaths)
    high_death_matches = [m for m in matches if m["stats"]["d"] >= 8]
    if len(high_death_matches) >= 3:
        avg_deaths = np.mean([m["stats"]["d"] for m in high_death_matches])
        roastables.append({
            "label": "high_death_games",
            "count": len(high_death_matches),
            "avg_value": f"{avg_deaths:.1f} deaths/game",
            "severity": 2.5,
            "detail": f"Died {avg_deaths:.1f} times on average in {len(high_death_matches)} games"
        })
    
    # Consistently feeding (negative KDA in multiple games)
    negative_kda_matches = [
        m for m in matches 
        if (m["stats"]["k"] + m["stats"]["a"]) < m["stats"]["d"]
    ]
    if len(negative_kda_matches) >= 4:
        roastables.append({
            "label": "negative_kda_pattern",
            "count": len(negative_kda_matches),
            "avg_value": f"{len(negative_kda_matches)}/{len(matches)} games",
            "severity": 2.2,
            "detail": f"More deaths than kills+assists in {len(negative_kda_matches)} games"
        })
    
    # 2. VISION PATTERNS
    # Low vision control (< 0.5 vision/min)
    low_vision_matches = [
        m for m in matches
        if m["stats"]["visionScore"] / (m.get("gameDuration", 1) / 60.0) < 0.5
    ]
    if len(low_vision_matches) >= 4:
        avg_vs_min = np.mean([
            m["stats"]["visionScore"] / (m.get("gameDuration", 1) / 60.0)
            for m in low_vision_matches
        ])
        roastables.append({
            "label": "vision_vacation",
            "count": len(low_vision_matches),
            "avg_value": f"{avg_vs_min:.2f} vision/min",
            "severity": 2.0,
            "detail": f"Vision score averaged {avg_vs_min:.2f}/min across {len(low_vision_matches)} games"
        })
    
    # Zero control wards (the ultimate sin)
    zero_pinks = [m for m in matches if m["stats"]["controlWards"] == 0]
    if len(zero_pinks) >= 5:
        roastables.append({
            "label": "pink_ward_phobia",
            "count": len(zero_pinks),
            "avg_value": "0 control wards",
            "severity": 1.8,
            "detail": f"Bought ZERO control wards in {len(zero_pinks)} games"
        })
    
    # 3. FARMING PATTERNS
    # Poor CS@10 (< 50 CS at 10 min)
    poor_cs10 = [m for m in matches if m["stats"]["cs10"] < 50]
    if len(poor_cs10) >= 4:
        avg_cs10 = np.mean([m["stats"]["cs10"] for m in poor_cs10])
        roastables.append({
            "label": "farming_failure",
            "count": len(poor_cs10),
            "avg_value": f"{avg_cs10:.1f} CS@10",
            "severity": 1.5,
            "detail": f"Only {avg_cs10:.1f} CS at 10 minutes in {len(poor_cs10)} games"
        })
    
    # Low overall CS efficiency (< 4.5/min)
    low_cspm = [m for m in matches if m["stats"]["csPerMin"] < 4.5]
    if len(low_cspm) >= 5:
        avg_cspm = np.mean([m["stats"]["csPerMin"] for m in low_cspm])
        roastables.append({
            "label": "cs_drought",
            "count": len(low_cspm),
            "avg_value": f"{avg_cspm:.1f} CS/min",
            "severity": 1.4,
            "detail": f"Only {avg_cspm:.1f} CS per minute across {len(low_cspm)} games"
        })
    
    # 4. EARLY GAME PATTERNS
    # Consistently losing lane (gold diff @ 10 < -500)
    poor_early_matches = [m for m in matches if m["stats"]["goldDiff10"] < -500]
    if len(poor_early_matches) >= 3:
        avg_gold_diff = np.mean([m["stats"]["goldDiff10"] for m in poor_early_matches])
        roastables.append({
            "label": "slow_start",
            "count": len(poor_early_matches),
            "avg_value": f"{avg_gold_diff:.0f}g behind",
            "severity": 1.6,
            "detail": f"Down {abs(avg_gold_diff):.0f} gold at 10 minutes in {len(poor_early_matches)} games"
        })
    
    # 5. DAMAGE PATTERNS
    # Low damage share (< 15%)
    low_dmg_matches = [m for m in matches if m["stats"]["dmgShare"] < 0.15]
    if len(low_dmg_matches) >= 4:
        avg_dmg = np.mean([m["stats"]["dmgShare"] * 100 for m in low_dmg_matches])
        roastables.append({
            "label": "tickle_fights",
            "count": len(low_dmg_matches),
            "avg_value": f"{avg_dmg:.1f}% damage",
            "severity": 1.3,
            "detail": f"Only {avg_dmg:.1f}% team damage share in {len(low_dmg_matches)} games"
        })
    
    # 6. PARTICIPATION PATTERNS
    # Low kill participation (< 40%)
    low_kp_matches = [m for m in matches if m["stats"]["kp"] < 0.4]
    if len(low_kp_matches) >= 5:
        avg_kp = np.mean([m["stats"]["kp"] * 100 for m in low_kp_matches])
        roastables.append({
            "label": "afk_farming",
            "count": len(low_kp_matches),
            "avg_value": f"{avg_kp:.0f}% KP",
            "severity": 1.2,
            "detail": f"Only {avg_kp:.0f}% kill participation in {len(low_kp_matches)} games"
        })
    
    # 7. LOSS PATTERNS
    # Long loss streaks
    losses = [i for i, m in enumerate(matches) if not m["win"]]
    if len(losses) >= 6:
        roastables.append({
            "label": "loss_streak",
            "count": len(losses),
            "avg_value": f"{len(losses)}/{len(matches)} losses",
            "severity": 1.7,
            "detail": f"Lost {len(losses)} out of {len(matches)} games"
        })
    
    # Sort by severity (highest first)
    roastables.sort(key=lambda x: x["severity"], reverse=True)
    
    # Return top 5 most severe patterns for rich persona content
    return roastables[:5]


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

