"""
Response models for API endpoints
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime


class ChunkResponse(BaseModel):
    """Response model for a single chunk"""
    text: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    score: Optional[float] = None


class QueryResponse(BaseModel):
    """Response model for query endpoint"""
    answer: str
    chunks: List[ChunkResponse] = Field(default_factory=list)
    question: str
    timestamp: datetime = Field(default_factory=datetime.now)
    processing_time_ms: Optional[float] = None


class DocumentListResponse(BaseModel):
    """Response model for listing documents"""
    documents: List[Dict[str, Any]]
    total_count: int
    total_chunks: int


class ErrorResponse(BaseModel):
    """Response model for errors"""
    error: str
    detail: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    status_code: int


class SuccessResponse(BaseModel):
    """Generic success response"""
    message: str
    data: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.now)


class HealthResponse(BaseModel):
    """Response model for health check"""
    status: str = "healthy"
    version: str = "1.0.0"
    timestamp: datetime = Field(default_factory=datetime.now)
    services: Dict[str, str] = Field(default_factory=dict)


class RateLimitResponse(BaseModel):
    """Response model for rate limit info"""
    limit: int
    remaining: int
    reset_at: datetime
