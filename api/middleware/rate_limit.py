"""
Rate limiting middleware for FastAPI
"""
from fastapi import Request, HTTPException, status
from datetime import datetime, timedelta
from collections import defaultdict
from typing import Dict, Tuple
import time


class RateLimitMiddleware:
    """Rate limiting middleware"""
    
    def __init__(self, calls_per_minute: int = 30):
        """
        Initialize rate limiter
        
        Args:
            calls_per_minute: Maximum calls allowed per minute per user
        """
        self.calls_per_minute = calls_per_minute
        self.user_requests: Dict[str, list] = defaultdict(list)
    
    async def __call__(self, request: Request, call_next):
        """Process rate limiting for each request"""
        # Skip rate limiting for public endpoints
        public_paths = [
            "/docs",
            "/redoc",
            "/openapi.json",
            "/api/v1/health"
        ]
        
        if request.url.path in public_paths:
            return await call_next(request)
        
        # Get user identifier (from token or IP)
        username = getattr(request.state, 'username', None)
        user_id = username or request.client.host
        
        # Clean old requests (older than 1 minute)
        now = time.time()
        cutoff = now - 60  # 60 seconds
        self.user_requests[user_id] = [
            req_time for req_time in self.user_requests[user_id]
            if req_time > cutoff
        ]
        
        # Check rate limit
        if len(self.user_requests[user_id]) >= self.calls_per_minute:
            oldest_request = min(self.user_requests[user_id])
            reset_at = oldest_request + 60
            wait_time = int(reset_at - now)
            
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Try again in {wait_time} seconds.",
                headers={
                    "X-RateLimit-Limit": str(self.calls_per_minute),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(reset_at)),
                    "Retry-After": str(wait_time)
                }
            )
        
        # Add current request
        self.user_requests[user_id].append(now)
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers to response
        remaining = self.calls_per_minute - len(self.user_requests[user_id])
        reset_at = int(now + 60)
        
        response.headers["X-RateLimit-Limit"] = str(self.calls_per_minute)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(reset_at)
        
        return response
