"""
Cache Decorators

Decorators for caching function results.
"""
import functools
import logging
import hashlib
import json
from typing import Callable, Any, Optional
import time

from caching.redis_client import get_cache_client, generate_cache_key, hash_text

logger = logging.getLogger(__name__)


def cache_embedding(ttl: int = 86400):
    """
    Cache embedding results by text hash
    
    Args:
        ttl: Time to live in seconds (default: 24 hours)
    
    Usage:
        @cache_embedding(ttl=86400)
        def generate_embedding(text: str) -> List[float]:
            # Generate embedding
            return embedding
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(self, text: str, *args, **kwargs):
            cache = get_cache_client()
            
            # Generate cache key from text hash
            text_hash = hash_text(text)
            cache_key = generate_cache_key('embedding', text_hash)
            
            # Try to get from cache
            cached_value = cache.get_pickle(cache_key)
            if cached_value is not None:
                logger.debug(f"Cache HIT for embedding: {text[:50]}")
                cache.increment('stats:embedding:hits')
                return cached_value
            
            # Cache miss - compute
            logger.debug(f"Cache MISS for embedding: {text[:50]}")
            cache.increment('stats:embedding:misses')
            
            result = func(self, text, *args, **kwargs)
            
            # Store in cache
            cache.set_pickle(cache_key, result, ex=ttl)
            
            return result
        
        return wrapper
    return decorator


def cache_query(ttl: int = 3600):
    """
    Cache query results by question + document set hash
    
    Args:
        ttl: Time to live in seconds (default: 1 hour)
    
    Usage:
        @cache_query(ttl=3600)
        def answer_question(question: str, user_id: int = None) -> str:
            # Generate answer
            return answer
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(self, question: str, *args, **kwargs):
            cache = get_cache_client()
            
            # Generate cache key from question + user context
            user_id = kwargs.get('username') or kwargs.get('user_id') or 'default'
            
            # Create hash of question + user context
            cache_data = {
                'question': question.lower().strip(),
                'user_id': str(user_id)
            }
            cache_hash = hashlib.md5(json.dumps(cache_data, sort_keys=True).encode()).hexdigest()
            cache_key = generate_cache_key('query', cache_hash)
            
            # Try to get from cache
            cached_value = cache.get_json(cache_key)
            if cached_value is not None:
                logger.info(f"Cache HIT for query: {question[:50]}")
                cache.increment('stats:query:hits')
                return cached_value.get('answer')
            
            # Cache miss - compute
            logger.info(f"Cache MISS for query: {question[:50]}")
            cache.increment('stats:query:misses')
            
            result = func(self, question, *args, **kwargs)
            
            # Store in cache
            cache_data = {
                'answer': result,
                'timestamp': time.time()
            }
            cache.set_json(cache_key, cache_data, ex=ttl)
            
            return result
        
        return wrapper
    return decorator


def cache_result(key_prefix: str, ttl: int = 3600, key_params: Optional[list] = None):
    """
    Generic cache decorator for any function
    
    Args:
        key_prefix: Prefix for cache key
        ttl: Time to live in seconds
        key_params: Parameter names to include in cache key (default: all args)
    
    Usage:
        @cache_result('document', ttl=7200, key_params=['document_id'])
        def get_document(document_id: int) -> Document:
            return document
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            cache = get_cache_client()
            
            # Build cache key from parameters
            if key_params:
                # Use specified parameters
                key_parts = [str(kwargs.get(param, '')) for param in key_params]
            else:
                # Use all args and kwargs
                key_parts = [str(arg) for arg in args[1:]]  # Skip self
                key_parts.extend([f"{k}:{v}" for k, v in sorted(kwargs.items())])
            
            cache_key = generate_cache_key(key_prefix, *key_parts)
            
            # Try to get from cache
            cached_value = cache.get_pickle(cache_key)
            if cached_value is not None:
                logger.debug(f"Cache HIT for {key_prefix}: {cache_key}")
                cache.increment(f'stats:{key_prefix}:hits')
                return cached_value
            
            # Cache miss - compute
            logger.debug(f"Cache MISS for {key_prefix}: {cache_key}")
            cache.increment(f'stats:{key_prefix}:misses')
            
            result = func(*args, **kwargs)
            
            # Store in cache
            if result is not None:
                cache.set_pickle(cache_key, result, ex=ttl)
            
            return result
        
        return wrapper
    return decorator


def cache_user_session(ttl: int = 3600):
    """
    Cache user session data
    
    Args:
        ttl: Time to live in seconds (default: 1 hour)
    
    Usage:
        @cache_user_session(ttl=3600)
        def get_user_session(user_id: int) -> Dict:
            return session_data
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(user_id: int, *args, **kwargs):
            cache = get_cache_client()
            
            cache_key = generate_cache_key('session', str(user_id))
            
            # Try to get from cache
            cached_value = cache.get_json(cache_key)
            if cached_value is not None:
                logger.debug(f"Cache HIT for user session: {user_id}")
                cache.increment('stats:session:hits')
                return cached_value
            
            # Cache miss - compute
            logger.debug(f"Cache MISS for user session: {user_id}")
            cache.increment('stats:session:misses')
            
            result = func(user_id, *args, **kwargs)
            
            # Store in cache
            if result:
                cache.set_json(cache_key, result, ex=ttl)
            
            return result
        
        return wrapper
    return decorator


def invalidate_cache(key_prefix: str, *key_parts: str):
    """
    Invalidate cache for specific key or pattern
    
    Args:
        key_prefix: Cache key prefix
        *key_parts: Additional key parts
    
    Usage:
        # Invalidate specific key
        invalidate_cache('query', question_hash)
        
        # Invalidate all queries for user
        invalidate_cache('query', f'user:{user_id}:*')
    """
    cache = get_cache_client()
    
    if key_parts:
        if '*' in str(key_parts[-1]):
            # Pattern-based deletion
            pattern = generate_cache_key(key_prefix, *key_parts)
            deleted = cache.delete_pattern(pattern)
            logger.info(f"Invalidated {deleted} cache keys matching: {pattern}")
        else:
            # Single key deletion
            cache_key = generate_cache_key(key_prefix, *key_parts)
            cache.delete(cache_key)
            logger.info(f"Invalidated cache key: {cache_key}")
    else:
        # Delete all keys with prefix
        pattern = f"{key_prefix}:*"
        deleted = cache.delete_pattern(pattern)
        logger.info(f"Invalidated {deleted} cache keys with prefix: {key_prefix}")


def invalidate_user_cache(user_id: int):
    """
    Invalidate all cache for a specific user
    
    Args:
        user_id: User ID
    """
    cache = get_cache_client()
    
    patterns = [
        f"ragenius:query:*user_id*{user_id}*",
        f"ragenius:session:{user_id}",
        f"ragenius:document:user:{user_id}:*"
    ]
    
    total_deleted = 0
    for pattern in patterns:
        deleted = cache.delete_pattern(pattern)
        total_deleted += deleted
    
    logger.info(f"Invalidated {total_deleted} cache keys for user {user_id}")


def invalidate_document_cache(document_id: int):
    """
    Invalidate cache when document is updated/deleted
    
    Args:
        document_id: Document ID
    """
    cache = get_cache_client()
    
    # Invalidate all queries (since document content changed)
    deleted = cache.delete_pattern("ragenius:query:*")
    logger.info(f"Invalidated {deleted} query cache keys due to document {document_id} change")


def warm_cache_embedding(texts: list, model_func: Callable):
    """
    Pre-warm cache with embeddings for common texts
    
    Args:
        texts: List of texts to cache embeddings for
        model_func: Function to generate embeddings
    """
    cache = get_cache_client()
    warmed = 0
    
    for text in texts:
        text_hash = hash_text(text)
        cache_key = generate_cache_key('embedding', text_hash)
        
        # Check if already cached
        if not cache.exists(cache_key):
            # Generate and cache
            embedding = model_func(text)
            cache.set_pickle(cache_key, embedding, ex=86400)
            warmed += 1
    
    logger.info(f"Warmed cache with {warmed} embeddings")


def get_cache_stats() -> dict:
    """
    Get cache performance statistics
    
    Returns:
        Dictionary with cache statistics
    """
    cache = get_cache_client()
    
    # Get overall cache stats
    overall_stats = cache.get_stats()
    
    # Get specific operation stats
    embedding_hits = int(cache.get('stats:embedding:hits') or 0)
    embedding_misses = int(cache.get('stats:embedding:misses') or 0)
    
    query_hits = int(cache.get('stats:query:hits') or 0)
    query_misses = int(cache.get('stats:query:misses') or 0)
    
    session_hits = int(cache.get('stats:session:hits') or 0)
    session_misses = int(cache.get('stats:session:misses') or 0)
    
    def calc_rate(hits, misses):
        total = hits + misses
        return hits / total if total > 0 else 0
    
    return {
        'overall': overall_stats,
        'embeddings': {
            'hits': embedding_hits,
            'misses': embedding_misses,
            'hit_rate': calc_rate(embedding_hits, embedding_misses)
        },
        'queries': {
            'hits': query_hits,
            'misses': query_misses,
            'hit_rate': calc_rate(query_hits, query_misses)
        },
        'sessions': {
            'hits': session_hits,
            'misses': session_misses,
            'hit_rate': calc_rate(session_hits, session_misses)
        }
    }


def reset_cache_stats():
    """Reset cache statistics"""
    cache = get_cache_client()
    
    stats_keys = [
        'stats:embedding:hits', 'stats:embedding:misses',
        'stats:query:hits', 'stats:query:misses',
        'stats:session:hits', 'stats:session:misses'
    ]
    
    for key in stats_keys:
        cache.delete(key)
    
    logger.info("Cache statistics reset")
