"""
Riot API utility functions with rate limiting and error handling
"""

import time
from typing import Optional
from functools import wraps
import requests


class RateLimiter:
    """Simple rate limiter for Riot API calls"""
    
    def __init__(self, calls_per_second: int = 20, calls_per_2min: int = 100):
        self.calls_per_second = calls_per_second
        self.calls_per_2min = calls_per_2min
        self.second_calls = []
        self.two_min_calls = []
    
    def wait_if_needed(self):
        """Wait if rate limits would be exceeded"""
        now = time.time()
        
        # Clean old timestamps
        self.second_calls = [t for t in self.second_calls if now - t < 1]
        self.two_min_calls = [t for t in self.two_min_calls if now - t < 120]
        
        # Check limits
        if len(self.second_calls) >= self.calls_per_second:
            sleep_time = 1 - (now - self.second_calls[0])
            if sleep_time > 0:
                time.sleep(sleep_time)
        
        if len(self.two_min_calls) >= self.calls_per_2min:
            sleep_time = 120 - (now - self.two_min_calls[0])
            if sleep_time > 0:
                time.sleep(sleep_time)
        
        # Record this call
        now = time.time()
        self.second_calls.append(now)
        self.two_min_calls.append(now)


def retry_on_rate_limit(max_retries: int = 3, backoff_factor: float = 2.0):
    """Decorator to retry API calls on rate limit errors"""
    
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except requests.exceptions.HTTPError as e:
                    if e.response.status_code == 429:
                        retry_after = int(e.response.headers.get("Retry-After", backoff_factor ** attempt))
                        time.sleep(retry_after)
                        continue
                    raise
            
            # Final attempt
            return func(*args, **kwargs)
        
        return wrapper
    
    return decorator

