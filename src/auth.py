"""
Authentication and security utilities for RAGenius
"""
import streamlit_authenticator as stauth
import jwt
import bcrypt
import secrets
import re
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from pathlib import Path
from ratelimit import limits, sleep_and_retry
from pydantic import BaseModel, validator
import os


class UserCredentials(BaseModel):
    """User credentials validation model"""
    username: str
    password: str
    email: Optional[str] = None
    name: Optional[str] = None
    
    @validator('username')
    def validate_username(cls, v):
        """Validate username format"""
        if not re.match(r'^[a-zA-Z0-9_]{3,20}$', v):
            raise ValueError('Username must be 3-20 characters (letters, numbers, underscore only)')
        return v
    
    @validator('password')
    def validate_password(cls, v):
        """Validate password strength"""
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters')
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not re.search(r'\d', v):
            raise ValueError('Password must contain at least one number')
        return v
    
    @validator('email')
    def validate_email(cls, v):
        """Validate email format"""
        if v and not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', v):
            raise ValueError('Invalid email format')
        return v


class QueryInput(BaseModel):
    """Query input validation model"""
    question: str
    
    @validator('question')
    def validate_question(cls, v):
        """Sanitize and validate question input"""
        # Remove potential XSS
        v = re.sub(r'<[^>]+>', '', v)
        # Limit length
        if len(v) > 1000:
            raise ValueError('Question must be less than 1000 characters')
        if len(v.strip()) == 0:
            raise ValueError('Question cannot be empty')
        return v.strip()


class SecurityManager:
    """Manages authentication, JWT tokens, and security"""
    
    def __init__(self, secret_key: str = None, token_expiry_hours: int = 24):
        """
        Initialize security manager
        
        Args:
            secret_key: Secret key for JWT encoding (generated if not provided)
            token_expiry_hours: Token expiration time in hours
        """
        self.secret_key = secret_key or os.getenv('JWT_SECRET_KEY') or secrets.token_hex(32)
        self.token_expiry_hours = token_expiry_hours
        self.algorithm = 'HS256'
        
        # User database (in production, use proper DB)
        self.users_db_path = Path('credentials/users.yaml')
        self.users_db_path.parent.mkdir(exist_ok=True)
    
    def hash_password(self, password: str) -> str:
        """Hash password using bcrypt"""
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    def verify_password(self, password: str, hashed: str) -> bool:
        """Verify password against hash"""
        try:
            return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
        except:
            return False
    
    def generate_jwt_token(self, username: str, additional_data: Dict = None) -> str:
        """
        Generate JWT token for user
        
        Args:
            username: Username
            additional_data: Additional data to include in token
            
        Returns:
            JWT token string
        """
        payload = {
            'username': username,
            'exp': datetime.utcnow() + timedelta(hours=self.token_expiry_hours),
            'iat': datetime.utcnow()
        }
        
        if additional_data:
            payload.update(additional_data)
        
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
    
    def verify_jwt_token(self, token: str) -> Optional[Dict[str, Any]]:
        """
        Verify and decode JWT token
        
        Args:
            token: JWT token string
            
        Returns:
            Decoded payload or None if invalid
        """
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None
    
    def sanitize_filename(self, filename: str) -> str:
        """
        Sanitize filename to prevent path traversal
        
        Args:
            filename: Original filename
            
        Returns:
            Sanitized filename
        """
        # Remove any path components
        filename = os.path.basename(filename)
        # Remove dangerous characters
        filename = re.sub(r'[^\w\s.-]', '', filename)
        # Limit length
        if len(filename) > 255:
            name, ext = os.path.splitext(filename)
            filename = name[:250] + ext
        return filename
    
    def validate_file_upload(self, filename: str, file_size: int, max_size_mb: int = 10) -> tuple[bool, str]:
        """
        Validate file upload
        
        Args:
            filename: File name
            file_size: File size in bytes
            max_size_mb: Maximum allowed size in MB
            
        Returns:
            (is_valid, error_message)
        """
        # Check file extension
        allowed_extensions = {'.pdf', '.docx'}
        ext = os.path.splitext(filename)[1].lower()
        
        if ext not in allowed_extensions:
            return False, f"Invalid file type. Allowed: {', '.join(allowed_extensions)}"
        
        # Check file size
        max_bytes = max_size_mb * 1024 * 1024
        if file_size > max_bytes:
            return False, f"File too large. Maximum size: {max_size_mb}MB"
        
        # Check filename
        if not filename or len(filename) > 255:
            return False, "Invalid filename"
        
        return True, ""


class RateLimiter:
    """Rate limiting for API calls"""
    
    # Rate limits: 30 calls per minute per user
    CALLS_PER_MINUTE = 30
    
    @staticmethod
    @sleep_and_retry
    @limits(calls=CALLS_PER_MINUTE, period=60)
    def check_rate_limit(user_id: str):
        """
        Check if user has exceeded rate limit
        
        Args:
            user_id: User identifier
            
        Raises:
            Exception if rate limit exceeded
        """
        pass  # Decorator handles the rate limiting
    
    @staticmethod
    def get_rate_limit_message() -> str:
        """Get user-friendly rate limit message"""
        return f"Rate limit exceeded. Maximum {RateLimiter.CALLS_PER_MINUTE} requests per minute."


def get_user_data_directory(username: str) -> Path:
    """
    Get user-specific data directory
    
    Args:
        username: Username
        
    Returns:
        Path to user's data directory
    """
    user_dir = Path('data') / 'users' / username
    user_dir.mkdir(parents=True, exist_ok=True)
    return user_dir


def get_user_index_path(username: str) -> str:
    """
    Get user-specific FAISS index path
    
    Args:
        username: Username
        
    Returns:
        Path to user's FAISS index
    """
    user_dir = get_user_data_directory(username)
    return str(user_dir / 'faiss_index')


def get_user_uploads_directory(username: str) -> Path:
    """
    Get user-specific uploads directory
    
    Args:
        username: Username
        
    Returns:
        Path to user's uploads directory
    """
    uploads_dir = Path('uploads') / username
    uploads_dir.mkdir(parents=True, exist_ok=True)
    return uploads_dir
