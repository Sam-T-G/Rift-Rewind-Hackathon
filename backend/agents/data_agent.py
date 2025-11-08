"""
Data Agent
Fetches match data from Riot API, normalizes it, and caches in DynamoDB
"""

import json
import os
import time
from typing import Dict, Any, List
import boto3
import requests
from aws_lambda_powertools import Logger, Tracer

logger = Logger()
tracer = Tracer()

dynamodb = boto3.resource("dynamodb")
secretsmanager = boto3.client("secretsmanager")
s3_client = boto3.client("s3")

CACHE_TABLE_NAME = os.environ["CACHE_TABLE_NAME"]
ARTIFACTS_BUCKET = os.environ["ARTIFACTS_BUCKET"]
RIOT_API_KEY_SECRET_NAME = os.environ["RIOT_API_KEY_SECRET_NAME"]

cache_table = dynamodb.Table(CACHE_TABLE_NAME)

# Riot API endpoints by region
RIOT_API_BASE = {
    "NA1": "https://na1.api.riotgames.com",
    "EUW1": "https://euw1.api.riotgames.com",
    "KR": "https://kr.api.riotgames.com",
    # Add more regions as needed
}

RIOT_API_REGIONAL = {
    "americas": "https://americas.api.riotgames.com",
    "europe": "https://europe.api.riotgames.com",
    "asia": "https://asia.api.riotgames.com",
}


def get_riot_api_key() -> str:
    """Retrieve Riot API key from Secrets Manager"""
    try:
        response = secretsmanager.get_secret_value(SecretId=RIOT_API_KEY_SECRET_NAME)
        return response["SecretString"]
    except Exception as e:
        logger.error("Failed to retrieve Riot API key", extra={"error": str(e)})
        raise


def get_regional_endpoint(region: str) -> str:
    """Map platform region to regional routing endpoint"""
    region_map = {
        "NA1": "americas", "BR1": "americas", "LA1": "americas", "LA2": "americas",
        "EUW1": "europe", "EUN1": "europe", "TR1": "europe", "RU": "europe",
        "KR": "asia", "JP1": "asia",
    }
    return RIOT_API_REGIONAL[region_map.get(region, "americas")]


def get_puuid_by_summoner_name(summoner_name: str, region: str, api_key: str) -> str:
    """
    Get PUUID for a summoner name using Riot Account API v1
    Supports both legacy summoner names and Riot ID format (GameName#TagLine)
    """
    
    # Parse Riot ID format if present (GameName#TagLine)
    if "#" in summoner_name:
        game_name, tag_line = summoner_name.split("#", 1)
    else:
        # Assume legacy summoner name - use as gameName, default tagLine to region
        game_name = summoner_name
        # Map region codes to tag lines (most common)
        tag_line = region if region in ["NA1", "EUW1", "EUN1", "KR", "JP1", "BR1", "LA1", "LA2", "OC1", "TR1", "RU"] else "NA1"
    
    # Use Account API v1 (newer, more reliable)
    regional_endpoint = get_regional_endpoint(region)
    url = f"{regional_endpoint}/riot/account/v1/accounts/by-riot-id/{game_name}/{tag_line}"
    
    headers = {"X-Riot-Token": api_key}
    
    logger.info("Fetching PUUID via Account API", extra={
        "summoner": summoner_name,
        "game_name": game_name,
        "tag_line": tag_line,
        "region": region
    })
    
    response = requests.get(url, headers=headers, timeout=10)
    
    if response.status_code == 404:
        raise ValueError(f"Summoner not found: {summoner_name} (tried as {game_name}#{tag_line})")
    
    response.raise_for_status()
    account_data = response.json()
    return account_data["puuid"]


def get_match_history(puuid: str, region: str, count: int, api_key: str) -> List[str]:
    """
    Get list of recent match IDs for a PUUID
    Tries ranked matches first, falls back to all matches if none found
    """
    
    regional_endpoint = get_regional_endpoint(region)
    url = f"{regional_endpoint}/lol/match/v5/matches/by-puuid/{puuid}/ids"
    
    headers = {"X-Riot-Token": api_key}
    
    # First try ranked Solo/Duo (queue 420)
    params_ranked = {
        "start": 0,
        "count": count,
        "queue": 420,  # Ranked Solo/Duo
    }
    
    logger.info("Fetching match history (ranked)", extra={"puuid": puuid[:8], "count": count})
    
    response = requests.get(url, headers=headers, params=params_ranked, timeout=10)
    response.raise_for_status()
    
    match_ids = response.json()
    
    # If no ranked matches found, try all match types
    if not match_ids or len(match_ids) == 0:
        logger.info("No ranked matches found, fetching all match types", extra={"puuid": puuid[:8]})
        params_all = {
            "start": 0,
            "count": count,
        }
        response = requests.get(url, headers=headers, params=params_all, timeout=10)
        response.raise_for_status()
        match_ids = response.json()
    
    logger.info("Match history retrieved", extra={
        "puuid": puuid[:8],
        "match_count": len(match_ids) if match_ids else 0
    })
    
    return match_ids if match_ids else []


def get_match_details(match_id: str, region: str, api_key: str) -> Dict[str, Any]:
    """Get detailed match data including timeline"""
    
    regional_endpoint = get_regional_endpoint(region)
    url = f"{regional_endpoint}/lol/match/v5/matches/{match_id}"
    
    headers = {"X-Riot-Token": api_key}
    
    logger.info("Fetching match details", extra={"match_id": match_id})
    
    response = requests.get(url, headers=headers, timeout=10)
    response.raise_for_status()
    
    return response.json()


def normalize_participant(match_data: Dict[str, Any], puuid: str) -> Dict[str, Any]:
    """
    Normalize raw Riot API match data to our schema
    Returns NormalizedParticipant structure
    """
    
    info = match_data["info"]
    metadata = match_data["metadata"]
    
    # Find participant by PUUID
    participant = None
    for p in info["participants"]:
        if p["puuid"] == puuid:
            participant = p
            break
    
    if not participant:
        raise ValueError(f"PUUID {puuid} not found in match")
    
    # Extract core stats
    kills = participant["kills"]
    deaths = max(participant["deaths"], 1)  # Avoid division by zero
    assists = participant["assists"]
    
    # Calculate derived stats
    total_team_kills = sum(
        p["kills"] for p in info["participants"]
        if p["teamId"] == participant["teamId"]
    )
    kp = (kills + assists) / max(total_team_kills, 1) if total_team_kills > 0 else 0
    
    total_team_damage = sum(
        p["totalDamageDealtToChampions"] for p in info["participants"]
        if p["teamId"] == participant["teamId"]
    )
    dmg_share = (
        participant["totalDamageDealtToChampions"] / max(total_team_damage, 1)
        if total_team_damage > 0 else 0
    )
    
    game_duration_minutes = info["gameDuration"] / 60.0
    cs_per_min = participant["totalMinionsKilled"] / max(game_duration_minutes, 1)
    
    # Build normalized structure
    normalized = {
        "matchId": metadata["matchId"],
        "ts_start": info["gameStartTimestamp"] // 1000,
        "queue": info["queueId"],
        "puuid": puuid,
        "summonerName": participant["summonerName"],
        "champion": participant["championName"],
        "role": participant["teamPosition"],
        "teamId": participant["teamId"],
        "win": participant["win"],
        "gameDuration": info["gameDuration"],
        "stats": {
            "k": kills,
            "d": deaths,
            "a": assists,
            "cs10": participant.get("totalMinionsKilled", 0),  # Simplified, need timeline for @10
            "csPerMin": cs_per_min,
            "goldDiff10": 0,  # Need timeline data
            "xpDiff10": 0,  # Need timeline data
            "visionScore": participant["visionScore"],
            "controlWards": participant["visionWardsBoughtInGame"],
            "dmgShare": dmg_share,
            "kp": kp,
            "dmgTaken": participant["totalDamageTaken"],
            "goldEarned": participant["goldEarned"],
            "turretDamage": participant["damageDealtToTurrets"],
            "objectiveDamage": participant["damageDealtToObjectives"],
        },
        "events": [],  # Event tagging happens in metrics agent
    }
    
    return normalized


def cache_participant_data(normalized: Dict[str, Any], ttl_hours: int = 48):
    """Cache normalized participant data in DynamoDB"""
    
    cache_key = f"{normalized['matchId']}_{normalized['puuid']}"
    ttl = int(time.time()) + (ttl_hours * 3600)
    
    item = {
        "matchId_puuid": cache_key,
        "puuid": normalized["puuid"],
        "timestamp": normalized["ts_start"],
        "data": json.dumps(normalized),
        "ttl": ttl,
    }
    
    logger.info("Caching participant data", extra={"cache_key": cache_key})
    
    cache_table.put_item(Item=item)


def get_cached_participant_data(match_id: str, puuid: str) -> Dict[str, Any] | None:
    """Retrieve cached participant data from DynamoDB"""
    
    cache_key = f"{match_id}_{puuid}"
    
    try:
        response = cache_table.get_item(Key={"matchId_puuid": cache_key})
        
        if "Item" in response:
            logger.info("Cache hit", extra={"cache_key": cache_key})
            return json.loads(response["Item"]["data"])
        
        logger.info("Cache miss", extra={"cache_key": cache_key})
        return None
    
    except Exception as e:
        logger.warning("Cache retrieval error", extra={"error": str(e)})
        return None


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Data Agent entry point
    Fetches and normalizes match data for requested summoners
    """
    
    job_id = event["jobId"]
    region = event["region"]
    summoner_names = event["summoners"]
    n_matches = event["n_matches"]
    
    logger.info("Data Agent starting", extra={
        "job_id": job_id,
        "region": region,
        "summoners": summoner_names,
        "n_matches": n_matches
    })
    
    # Get Riot API key
    api_key = get_riot_api_key()
    
    all_normalized_data = []
    
    for summoner_name in summoner_names:
        try:
            # Get PUUID
            puuid = get_puuid_by_summoner_name(summoner_name, region, api_key)
            
            # Get match history
            match_ids = get_match_history(puuid, region, n_matches, api_key)
            
            logger.info("Found matches", extra={
                "summoner": summoner_name,
                "match_count": len(match_ids)
            })
            
            # Process each match
            for match_id in match_ids:
                # Check cache first
                cached_data = get_cached_participant_data(match_id, puuid)
                
                if cached_data:
                    all_normalized_data.append(cached_data)
                    continue
                
                # Fetch from Riot API
                match_data = get_match_details(match_id, region, api_key)
                
                # Normalize
                normalized = normalize_participant(match_data, puuid)
                
                # Cache
                cache_participant_data(normalized)
                
                all_normalized_data.append(normalized)
                
                # Rate limit protection
                time.sleep(0.1)
        
        except Exception as e:
            logger.exception("Error processing summoner", extra={
                "summoner": summoner_name,
                "error_type": type(e).__name__,
                "error_message": str(e)
            })
            # For single summoner requests, fail immediately
            if len(summoner_names) == 1:
                raise
            # Continue with other summoners for multi-summoner requests
    
    # Store raw data in S3 for analytics
    s3_key = f"raw/{job_id}_matches.json"
    s3_client.put_object(
        Bucket=ARTIFACTS_BUCKET,
        Key=s3_key,
        Body=json.dumps(all_normalized_data, indent=2),
        ContentType="application/json"
    )
    
    logger.info("Data Agent complete", extra={
        "job_id": job_id,
        "total_matches": len(all_normalized_data)
    })
    
    return {
        "jobId": job_id,
        "status": "success",
        "matchCount": len(all_normalized_data),
        "matches": all_normalized_data,
    }

