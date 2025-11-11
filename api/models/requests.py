"""
Request models for API endpoints
"""
from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime


class QueryRequest(BaseModel):
    """Request model for querying documents"""
    question: str = Field(..., min_length=1, max_length=1000, description="Question to ask")
    top_k: int = Field(5, ge=1, le=20, description="Number of chunks to retrieve")
    return_chunks: bool = Field(True, description="Whether to return source chunks")
    
    @validator('question')
    def validate_question(cls, v):
        """Remove HTML tags from question"""
        import re
        v = re.sub(r'<[^>]+>', '', v)
        if not v.strip():
            raise ValueError("Question cannot be empty after sanitization")
        return v.strip()


class UploadResponse(BaseModel):
    """Response model for file upload"""
    document_id: str
    filename: str
    file_size: int
    chunks_created: int
    uploaded_at: datetime
    message: str = "File uploaded and processed successfully"


class DocumentMetadata(BaseModel):
    """Metadata for a document"""
    document_id: str
    filename: str
    file_size: int
    upload_date: datetime
    chunks_count: int
    file_type: str


class UserCreate(BaseModel):
    """Request model for user registration"""
    username: str = Field(..., min_length=3, max_length=20)
    password: str = Field(..., min_length=8)
    email: str = Field(...)
    name: str = Field(..., min_length=1, max_length=100)
    
    @validator('username')
    def validate_username(cls, v):
        """Validate username format"""
        import re
        if not re.match(r'^[a-zA-Z0-9_]+$', v):
            raise ValueError("Username can only contain letters, numbers, and underscores")
        return v
    
    @validator('password')
    def validate_password(cls, v):
        """Validate password strength"""
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one number")
        return v
    
    @validator('email')
    def validate_email(cls, v):
        """Validate email format"""
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, v):
            raise ValueError("Invalid email format")
        return v


class UserLogin(BaseModel):
    """Request model for user login"""
    username: str = Field(..., min_length=3, max_length=20)
    password: str = Field(..., min_length=8)


class TokenResponse(BaseModel):
    """Response model for authentication tokens"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 86400  # 24 hours in seconds
    username: str


class DocumentUploadRequest(BaseModel):
    """Request model for document upload (multipart form data)"""
    # File will be handled separately via UploadFile
    pass


class DocumentDeleteRequest(BaseModel):
    """Request for deleting documents"""
    document_ids: List[str] = Field(..., min_items=1, description="List of document IDs to delete")
