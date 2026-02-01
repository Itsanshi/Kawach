"""
Caching utilities for frequently accessed data
Provides in-memory caching with TTL support
"""

from typing import Any, Optional, Callable, Dict
from datetime import datetime, timedelta
import asyncio
import logging

logger = logging.getLogger(__name__)

class Cache:
    """Simple in-memory cache with TTL support"""
    
    def __init__(self, ttl: int = 300):
        """
        Initialize cache
        
        Args:
            ttl: Time-to-live in seconds
        """
        self.ttl = ttl
        self._cache: Dict[str, tuple[Any, datetime]] = {}
    
    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache
        
        Args:
            key: Cache key
        
        Returns:
            Cached value or None if not found or expired
        """
        if key not in self._cache:
            return None
        
        value, expiry = self._cache[key]
        
        if datetime.now() > expiry:
            del self._cache[key]
            logger.debug(f"Cache expired for key: {key}")
            return None
        
        logger.debug(f"Cache hit for key: {key}")
        return value
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """
        Set value in cache
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Optional TTL override
        """
        expiry = datetime.now() + timedelta(seconds=ttl or self.ttl)
        self._cache[key] = (value, expiry)
        logger.debug(f"Cached value for key: {key}")
    
    def delete(self, key: str) -> None:
        """Delete value from cache"""
        if key in self._cache:
            del self._cache[key]
            logger.debug(f"Deleted cache for key: {key}")
    
    def clear(self) -> None:
        """Clear entire cache"""
        self._cache.clear()
        logger.info("Cache cleared")
    
    def cleanup_expired(self) -> int:
        """
        Remove expired entries
        
        Returns:
            Number of entries removed
        """
        now = datetime.now()
        expired_keys = [
            key for key, (_, expiry) in self._cache.items()
            if now > expiry
        ]
        
        for key in expired_keys:
            del self._cache[key]
        
        if expired_keys:
            logger.debug(f"Removed {len(expired_keys)} expired cache entries")
        
        return len(expired_keys)

class CachedFunction:
    """Decorator for caching async function results"""
    
    def __init__(self, ttl: int = 300):
        """
        Initialize cached function decorator
        
        Args:
            ttl: Time-to-live in seconds
        """
        self.cache = Cache(ttl)
    
    def __call__(self, func: Callable) -> Callable:
        """Make decorator callable"""
        async def wrapper(*args, **kwargs) -> Any:
            # Generate cache key from function name and arguments
            cache_key = f"{func.__name__}:{str(args)}:{str(kwargs)}"
            
            # Check cache
            cached = self.cache.get(cache_key)
            if cached is not None:
                return cached
            
            # Call function
            result = await func(*args, **kwargs)
            
            # Cache result
            self.cache.set(cache_key, result)
            
            return result
        
        return wrapper

# Global cache instances
statistics_cache = Cache(ttl=60)  # Cache statistics for 1 minute
rules_cache = Cache(ttl=120)  # Cache rules for 2 minutes
models_cache = Cache(ttl=300)  # Cache model info for 5 minutes
health_cache = Cache(ttl=30)  # Cache health checks for 30 seconds

async def cache_cleanup():
    """Periodically clean up expired cache entries"""
    while True:
        try:
            statistics_cache.cleanup_expired()
            rules_cache.cleanup_expired()
            models_cache.cleanup_expired()
            health_cache.cleanup_expired()
            
            await asyncio.sleep(60)  # Run cleanup every minute
        except Exception as e:
            logger.error(f"Error in cache cleanup: {str(e)}")
            await asyncio.sleep(60)
