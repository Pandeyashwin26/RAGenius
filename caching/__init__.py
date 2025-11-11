"""
Caching Module

High-performance caching with Redis and in-memory fallback.
"""
from caching.redis_client import (
    CacheClient,
    InMemoryCache,
    get_cache_client,
    generate_cache_key,
    hash_text
)

from caching.cache_decorators import (
    cache_embedding,
    cache_query,
    cache_result,
    cache_user_session,
    invalidate_cache,
    invalidate_user_cache,
    invalidate_document_cache,
    get_cache_stats,
    reset_cache_stats
)

from caching.cache_warming import (
    CacheWarmer,
    warm_cache_on_startup,
    warm_user_on_login
)

__all__ = [
    # Client
    'CacheClient',
    'InMemoryCache',
    'get_cache_client',
    'generate_cache_key',
    'hash_text',
    
    # Decorators
    'cache_embedding',
    'cache_query',
    'cache_result',
    'cache_user_session',
    'invalidate_cache',
    'invalidate_user_cache',
    'invalidate_document_cache',
    'get_cache_stats',
    'reset_cache_stats',
    
    # Warming
    'CacheWarmer',
    'warm_cache_on_startup',
    'warm_user_on_login'
]
