"""
Redis Cache Client

Provides caching with Redis (production) or in-memory fallback (development).
"""
import json
import hashlib
import logging
from typing import Any, Optional, Dict, List
from datetime import timedelta
import pickle
import os

logger = logging.getLogger(__name__)

# Try to import Redis
try:
    import redis
    from redis.exceptions import ConnectionError as RedisConnectionError
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis not available, using in-memory cache")


class InMemoryCache:
    """In-memory cache fallback when Redis is not available"""
    
    def __init__(self):
        self._cache: Dict[str, tuple] = {}  # key: (value, expiry_timestamp)
        self._hits = 0
        self._misses = 0
    
    def get(self, key: str) -> Optional[bytes]:
        """Get value from cache"""
        import time
        
        if key in self._cache:
            value, expiry = self._cache[key]
            
            # Check expiry
            if expiry is None or time.time() < expiry:
                self._hits += 1
                return value
            else:
                # Expired, remove
                del self._cache[key]
        
        self._misses += 1
        return None
    
    def set(self, key: str, value: bytes, ex: int = None) -> bool:
        """Set value in cache"""
        import time
        
        expiry = None
        if ex:
            expiry = time.time() + ex
        
        self._cache[key] = (value, expiry)
        return True
    
    def delete(self, key: str) -> int:
        """Delete key from cache"""
        if key in self._cache:
            del self._cache[key]
            return 1
        return 0
    
    def exists(self, key: str) -> int:
        """Check if key exists"""
        return 1 if key in self._cache else 0
    
    def keys(self, pattern: str = "*") -> List[str]:
        """Get keys matching pattern"""
        import fnmatch
        return [k for k in self._cache.keys() if fnmatch.fnmatch(k, pattern)]
    
    def flushdb(self) -> bool:
        """Clear all keys"""
        self._cache.clear()
        return True
    
    def info(self) -> Dict:
        """Get cache info"""
        return {
            'keys': len(self._cache),
            'hits': self._hits,
            'misses': self._misses,
            'hit_rate': self._hits / (self._hits + self._misses) if (self._hits + self._misses) > 0 else 0
        }


class CacheClient:
    """
    Unified cache client with Redis (preferred) or in-memory fallback
    """
    
    def __init__(
        self,
        host: str = None,
        port: int = None,
        db: int = 0,
        password: str = None,
        decode_responses: bool = False
    ):
        """
        Initialize cache client
        
        Args:
            host: Redis host (default from env or localhost)
            port: Redis port (default from env or 6379)
            db: Redis database number
            password: Redis password
            decode_responses: Decode responses to strings
        """
        # Get configuration from environment
        self.host = host or os.getenv('REDIS_HOST', 'localhost')
        self.port = port or int(os.getenv('REDIS_PORT', 6379))
        self.db = db
        self.password = password or os.getenv('REDIS_PASSWORD')
        
        self.client = None
        self.use_redis = False
        
        # Try to connect to Redis
        if REDIS_AVAILABLE:
            try:
                self.client = redis.Redis(
                    host=self.host,
                    port=self.port,
                    db=self.db,
                    password=self.password,
                    decode_responses=decode_responses,
                    socket_connect_timeout=2,
                    socket_timeout=2
                )
                
                # Test connection
                self.client.ping()
                self.use_redis = True
                logger.info(f"Connected to Redis at {self.host}:{self.port}")
            
            except (RedisConnectionError, Exception) as e:
                logger.warning(f"Could not connect to Redis: {e}. Using in-memory cache.")
                self.client = InMemoryCache()
        else:
            logger.info("Redis not installed. Using in-memory cache.")
            self.client = InMemoryCache()
    
    def get(self, key: str) -> Optional[bytes]:
        """Get value from cache"""
        try:
            return self.client.get(key)
        except Exception as e:
            logger.error(f"Cache get error for key {key}: {e}")
            return None
    
    def set(self, key: str, value: bytes, ex: int = None) -> bool:
        """
        Set value in cache
        
        Args:
            key: Cache key
            value: Value to cache (bytes)
            ex: Expiration time in seconds
        
        Returns:
            True if successful
        """
        try:
            return self.client.set(key, value, ex=ex)
        except Exception as e:
            logger.error(f"Cache set error for key {key}: {e}")
            return False
    
    def delete(self, key: str) -> int:
        """Delete key from cache"""
        try:
            return self.client.delete(key)
        except Exception as e:
            logger.error(f"Cache delete error for key {key}: {e}")
            return 0
    
    def exists(self, key: str) -> bool:
        """Check if key exists in cache"""
        try:
            return bool(self.client.exists(key))
        except Exception as e:
            logger.error(f"Cache exists error for key {key}: {e}")
            return False
    
    def delete_pattern(self, pattern: str) -> int:
        """
        Delete all keys matching pattern
        
        Args:
            pattern: Key pattern (e.g., 'user:*', 'query:*')
        
        Returns:
            Number of keys deleted
        """
        try:
            keys = self.client.keys(pattern)
            if keys:
                return self.client.delete(*keys) if self.use_redis else sum(self.client.delete(k) for k in keys)
            return 0
        except Exception as e:
            logger.error(f"Cache delete_pattern error for pattern {pattern}: {e}")
            return 0
    
    def get_json(self, key: str) -> Optional[Any]:
        """Get JSON value from cache"""
        value = self.get(key)
        if value:
            try:
                return json.loads(value.decode('utf-8') if isinstance(value, bytes) else value)
            except json.JSONDecodeError:
                logger.error(f"JSON decode error for key {key}")
        return None
    
    def set_json(self, key: str, value: Any, ex: int = None) -> bool:
        """Set JSON value in cache"""
        try:
            json_str = json.dumps(value)
            return self.set(key, json_str.encode('utf-8'), ex=ex)
        except Exception as e:
            logger.error(f"JSON encode error for key {key}: {e}")
            return False
    
    def get_pickle(self, key: str) -> Optional[Any]:
        """Get pickled value from cache"""
        value = self.get(key)
        if value:
            try:
                return pickle.loads(value)
            except pickle.PickleError:
                logger.error(f"Pickle decode error for key {key}")
        return None
    
    def set_pickle(self, key: str, value: Any, ex: int = None) -> bool:
        """Set pickled value in cache"""
        try:
            pickled = pickle.dumps(value)
            return self.set(key, pickled, ex=ex)
        except Exception as e:
            logger.error(f"Pickle encode error for key {key}: {e}")
            return False
    
    def increment(self, key: str, amount: int = 1) -> int:
        """Increment counter"""
        try:
            if self.use_redis:
                return self.client.incr(key, amount)
            else:
                # In-memory implementation
                value = self.get(key)
                current = int(value) if value else 0
                new_value = current + amount
                self.set(key, str(new_value).encode('utf-8'))
                return new_value
        except Exception as e:
            logger.error(f"Cache increment error for key {key}: {e}")
            return 0
    
    def get_stats(self) -> Dict:
        """Get cache statistics"""
        try:
            if self.use_redis:
                info = self.client.info('stats')
                return {
                    'type': 'redis',
                    'host': self.host,
                    'port': self.port,
                    'keys': self.client.dbsize(),
                    'hits': info.get('keyspace_hits', 0),
                    'misses': info.get('keyspace_misses', 0),
                    'hit_rate': info.get('keyspace_hits', 0) / (info.get('keyspace_hits', 0) + info.get('keyspace_misses', 1))
                }
            else:
                info = self.client.info()
                return {
                    'type': 'in-memory',
                    **info
                }
        except Exception as e:
            logger.error(f"Error getting cache stats: {e}")
            return {'type': 'unknown', 'error': str(e)}
    
    def flush(self) -> bool:
        """Clear all cache"""
        try:
            if self.use_redis:
                return self.client.flushdb()
            else:
                return self.client.flushdb()
        except Exception as e:
            logger.error(f"Cache flush error: {e}")
            return False
    
    def health_check(self) -> Dict:
        """Check cache health"""
        try:
            if self.use_redis:
                self.client.ping()
                return {
                    'status': 'healthy',
                    'type': 'redis',
                    'connected': True
                }
            else:
                return {
                    'status': 'healthy',
                    'type': 'in-memory',
                    'connected': True
                }
        except Exception as e:
            return {
                'status': 'unhealthy',
                'error': str(e),
                'connected': False
            }


# Singleton instance
_cache_client = None


def get_cache_client() -> CacheClient:
    """Get or create singleton cache client"""
    global _cache_client
    
    if _cache_client is None:
        _cache_client = CacheClient()
    
    return _cache_client


def generate_cache_key(*parts: str, prefix: str = "ragenius") -> str:
    """
    Generate cache key from parts
    
    Args:
        *parts: Key components
        prefix: Key prefix
    
    Returns:
        Cache key string
    """
    key = ":".join([prefix] + [str(p) for p in parts])
    return key


def hash_text(text: str) -> str:
    """
    Generate hash for text (for caching embeddings)
    
    Args:
        text: Text to hash
    
    Returns:
        SHA256 hash
    """
    return hashlib.sha256(text.encode('utf-8')).hexdigest()
