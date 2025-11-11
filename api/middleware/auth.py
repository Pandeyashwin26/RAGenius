"""
Authentication middleware for FastAPI
"""
from fastapi import Request, HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
import time
from datetime import datetime, timedelta

from src.auth import SecurityManager

# Initialize security manager
security_manager = SecurityManager()
security = HTTPBearer()


class AuthMiddleware:
    """Authentication middleware"""
    
    def __init__(self):
        self.security_manager = SecurityManager()
    
    async def __call__(self, request: Request, call_next):
        """Process authentication for each request"""
        # Skip auth for public endpoints
        public_paths = [
            "/docs",
            "/redoc",
            "/openapi.json",
            "/api/v1/health",
            "/api/v1/auth/login",
            "/api/v1/auth/register"
        ]
        
        if request.url.path in public_paths:
            return await call_next(request)
        
        # Check for Authorization header
        auth_header = request.headers.get("Authorization")
        
        if not auth_header or not auth_header.startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing or invalid authorization header",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        token = auth_header.replace("Bearer ", "")
        
        # Verify token
        payload = self.security_manager.verify_jwt_token(token)
        
        if not payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Add user info to request state
        request.state.username = payload.get('username')
        request.state.user_data = payload
        
        response = await call_next(request)
        return response


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    """
    Dependency to get current authenticated user
    
    Args:
        credentials: HTTP Authorization credentials
        
    Returns:
        Username of authenticated user
        
    Raises:
        HTTPException: If token is invalid or expired
    """
    token = credentials.credentials
    payload = security_manager.verify_jwt_token(token)
    
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return payload.get('username')


async def get_optional_user(
    authorization: Optional[str] = None
) -> Optional[str]:
    """
    Get user if authenticated, None otherwise
    
    Args:
        authorization: Optional authorization header
        
    Returns:
        Username if authenticated, None otherwise
    """
    if not authorization or not authorization.startswith("Bearer "):
        return None
    
    token = authorization.replace("Bearer ", "")
    payload = security_manager.verify_jwt_token(token)
    
    if not payload:
        return None
    
    return payload.get('username')
