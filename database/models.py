"""
SQLAlchemy Database Models

Defines all database tables for RAGenius.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean, Float, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class User(Base):
    """User model for authentication and document ownership"""
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(255), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=True, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True, nullable=False)
    last_login = Column(DateTime, nullable=True)
    
    # Relationships
    documents = relationship("Document", back_populates="user", cascade="all, delete-orphan")
    queries = relationship("Query", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', email='{self.email}')>"


class Document(Base):
    """Document model for uploaded files"""
    __tablename__ = 'documents'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    document_id = Column(String(255), unique=True, nullable=False, index=True)  # UUID
    filename = Column(String(500), nullable=False)
    original_filename = Column(String(500), nullable=False)
    file_path = Column(String(1000), nullable=False)
    file_size_bytes = Column(Integer, nullable=True)
    file_type = Column(String(50), nullable=True)  # PDF, DOCX, etc.
    upload_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    status = Column(String(50), default='processing', nullable=False)  # processing, completed, failed
    
    # Processing metadata
    chunks_count = Column(Integer, nullable=True)
    total_tokens = Column(Integer, nullable=True)
    embedding_cost = Column(Float, nullable=True)
    processing_time_ms = Column(Float, nullable=True)
    error_message = Column(Text, nullable=True)
    
    # FAISS metadata
    faiss_index_path = Column(String(1000), nullable=True)
    vector_dimension = Column(Integer, nullable=True)
    
    # Additional metadata (using extra_metadata to avoid reserved word)
    extra_metadata = Column('metadata', JSON, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="documents")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Document(id={self.id}, filename='{self.filename}', status='{self.status}')>"


class DocumentChunk(Base):
    """Document chunks for vector storage"""
    __tablename__ = 'document_chunks'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    document_id = Column(Integer, ForeignKey('documents.id', ondelete='CASCADE'), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)  # Order in document
    content = Column(Text, nullable=False)
    token_count = Column(Integer, nullable=True)
    
    # Vector metadata
    embedding_vector_id = Column(Integer, nullable=True)  # Index in FAISS
    
    # Chunk metadata
    page_number = Column(Integer, nullable=True)
    extra_metadata = Column('metadata', JSON, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    document = relationship("Document", back_populates="chunks")
    
    def __repr__(self):
        return f"<DocumentChunk(id={self.id}, document_id={self.document_id}, chunk_index={self.chunk_index})>"


class Query(Base):
    """Query history model"""
    __tablename__ = 'queries'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Query metadata
    response_time_ms = Column(Float, nullable=True)
    chunks_retrieved = Column(Integer, nullable=True)
    top_k = Column(Integer, nullable=True)
    model_used = Column(String(255), nullable=True)
    
    # Token usage and cost
    input_tokens = Column(Integer, nullable=True)
    output_tokens = Column(Integer, nullable=True)
    total_tokens = Column(Integer, nullable=True)
    cost_usd = Column(Float, nullable=True)
    
    # Status
    status = Column(String(50), default='completed', nullable=False)  # completed, failed
    error_message = Column(Text, nullable=True)
    
    # Retrieved documents
    retrieved_document_ids = Column(JSON, nullable=True)  # List of document IDs used
    
    # Additional metadata (using extra_metadata to avoid reserved word)
    extra_metadata = Column('metadata', JSON, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="queries")
    feedback = relationship("Feedback", back_populates="query", cascade="all, delete-orphan", uselist=False)
    
    def __repr__(self):
        return f"<Query(id={self.id}, user_id={self.user_id}, timestamp={self.timestamp})>"


class Feedback(Base):
    """User feedback on query responses"""
    __tablename__ = 'feedback'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    query_id = Column(Integer, ForeignKey('queries.id', ondelete='CASCADE'), nullable=False, unique=True, index=True)
    rating = Column(Integer, nullable=True)  # 1-5 stars
    helpful = Column(Boolean, nullable=True)  # Thumbs up/down
    comment = Column(Text, nullable=True)  # Fixed typo: was 'comments'
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Additional feedback data (using extra_metadata to avoid reserved word)
    extra_metadata = Column('metadata', JSON, nullable=True)
    
    # Relationships
    user = relationship("User", backref="feedback_given")
    query = relationship("Query", back_populates="feedback")
    
    def __repr__(self):
        return f"<Feedback(id={self.id}, query_id={self.query_id}, rating={self.rating})>"


class APIKey(Base):
    """API keys for external integrations"""
    __tablename__ = 'api_keys'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    key_hash = Column(String(255), unique=True, nullable=False)
    key_prefix = Column(String(20), nullable=False)  # First few chars for identification
    name = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_used_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Permissions
    permissions = Column(JSON, nullable=True)  # List of allowed endpoints
    rate_limit = Column(Integer, nullable=True)  # Requests per minute
    
    def __repr__(self):
        return f"<APIKey(id={self.id}, prefix='{self.key_prefix}', active={self.is_active})>"


class Session(Base):
    """User sessions for tracking activity"""
    __tablename__ = 'sessions'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    session_id = Column(String(255), unique=True, nullable=False, index=True)
    ip_address = Column(String(45), nullable=True)  # IPv6 support
    user_agent = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    last_activity = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True, nullable=False)
    
    def __repr__(self):
        return f"<Session(id={self.id}, user_id={self.user_id}, active={self.is_active})>"


class AuditLog(Base):
    """Audit log for tracking all actions"""
    __tablename__ = 'audit_logs'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    action = Column(String(100), nullable=False, index=True)  # login, upload, query, delete, etc.
    resource_type = Column(String(50), nullable=True)  # document, query, user
    resource_id = Column(Integer, nullable=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Action details (using extra_details to avoid reserved word conflict)
    extra_details = Column('details', JSON, nullable=True)
    status = Column(String(50), default='success', nullable=False)  # success, failed
    error_message = Column(Text, nullable=True)
    
    def __repr__(self):
        return f"<AuditLog(id={self.id}, action='{self.action}', timestamp={self.timestamp})>"
