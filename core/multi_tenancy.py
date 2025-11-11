"""
Multi-Tenancy Models

Organization and user management with resource isolation.
"""
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, JSON, Float
from sqlalchemy.orm import relationship
from database.models import Base


class Organization(Base):
    """Organization model for multi-tenancy"""
    
    __tablename__ = "organizations"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, unique=True, index=True)
    slug = Column(String(100), nullable=False, unique=True, index=True)
    
    # Subscription & Billing
    tier = Column(String(50), default="free")  # free, starter, professional, enterprise
    status = Column(String(50), default="active")  # active, suspended, cancelled
    trial_ends_at = Column(DateTime, nullable=True)
    subscription_ends_at = Column(DateTime, nullable=True)
    
    # Resource Quotas
    max_users = Column(Integer, default=5)
    max_documents = Column(Integer, default=100)
    max_storage_mb = Column(Integer, default=1000)  # 1GB
    max_queries_per_month = Column(Integer, default=1000)
    max_api_calls_per_day = Column(Integer, default=500)
    
    # Usage Tracking
    current_users = Column(Integer, default=0)
    current_documents = Column(Integer, default=0)
    current_storage_mb = Column(Float, default=0.0)
    queries_this_month = Column(Integer, default=0)
    api_calls_today = Column(Integer, default=0)
    
    # Billing Info
    stripe_customer_id = Column(String(255), nullable=True)
    stripe_subscription_id = Column(String(255), nullable=True)
    billing_email = Column(String(255), nullable=True)
    
    # Settings
    settings = Column(JSON, default={})
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    users = relationship("User", back_populates="organization", cascade="all, delete-orphan")
    documents = relationship("OrganizationDocument", back_populates="organization", cascade="all, delete-orphan")
    api_keys = relationship("APIKey", back_populates="organization", cascade="all, delete-orphan")
    usage_logs = relationship("UsageLog", back_populates="organization", cascade="all, delete-orphan")
    
    def is_trial_active(self) -> bool:
        """Check if trial is active"""
        if self.trial_ends_at is None:
            return False
        return datetime.utcnow() < self.trial_ends_at
    
    def is_subscription_active(self) -> bool:
        """Check if subscription is active"""
        if self.subscription_ends_at is None:
            return self.status == "active"
        return datetime.utcnow() < self.subscription_ends_at and self.status == "active"
    
    def can_add_user(self) -> bool:
        """Check if can add more users"""
        return self.current_users < self.max_users
    
    def can_add_document(self) -> bool:
        """Check if can add more documents"""
        return self.current_documents < self.max_documents
    
    def has_storage_space(self, required_mb: float) -> bool:
        """Check if has storage space"""
        return (self.current_storage_mb + required_mb) <= self.max_storage_mb
    
    def can_query(self) -> bool:
        """Check if can make more queries"""
        return self.queries_this_month < self.max_queries_per_month
    
    def can_api_call(self) -> bool:
        """Check if can make more API calls"""
        return self.api_calls_today < self.max_api_calls_per_day
    
    def increment_usage(self, metric: str, amount: int = 1):
        """Increment usage metric"""
        if metric == "queries":
            self.queries_this_month += amount
        elif metric == "api_calls":
            self.api_calls_today += amount
        elif metric == "documents":
            self.current_documents += amount
        elif metric == "users":
            self.current_users += amount
    
    def add_storage(self, mb: float):
        """Add storage usage"""
        self.current_storage_mb += mb
    
    def remove_storage(self, mb: float):
        """Remove storage usage"""
        self.current_storage_mb = max(0, self.current_storage_mb - mb)
    
    def reset_monthly_quotas(self):
        """Reset monthly quotas"""
        self.queries_this_month = 0
    
    def reset_daily_quotas(self):
        """Reset daily quotas"""
        self.api_calls_today = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'slug': self.slug,
            'tier': self.tier,
            'status': self.status,
            'trial_active': self.is_trial_active(),
            'subscription_active': self.is_subscription_active(),
            'quotas': {
                'users': {'current': self.current_users, 'max': self.max_users},
                'documents': {'current': self.current_documents, 'max': self.max_documents},
                'storage_mb': {'current': self.current_storage_mb, 'max': self.max_storage_mb},
                'queries_per_month': {'current': self.queries_this_month, 'max': self.max_queries_per_month},
                'api_calls_per_day': {'current': self.api_calls_today, 'max': self.max_api_calls_per_day}
            },
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class User(Base):
    """User model with organization association"""
    
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    username = Column(String(100), nullable=False, unique=True, index=True)
    hashed_password = Column(String(255), nullable=False)
    
    # Organization
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    
    # Role & Permissions
    role = Column(String(50), default="member")  # owner, admin, member, viewer
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    
    # Personal Info
    full_name = Column(String(255), nullable=True)
    avatar_url = Column(String(500), nullable=True)
    
    # Settings
    settings = Column(JSON, default={})
    
    # Metadata
    last_login = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    organization = relationship("Organization", back_populates="users")
    queries = relationship("Query", back_populates="user")
    
    def is_owner(self) -> bool:
        """Check if user is organization owner"""
        return self.role == "owner"
    
    def is_admin(self) -> bool:
        """Check if user is admin"""
        return self.role in ["owner", "admin"]
    
    def can_manage_users(self) -> bool:
        """Check if can manage users"""
        return self.is_admin()
    
    def can_manage_documents(self) -> bool:
        """Check if can manage documents"""
        return self.role in ["owner", "admin", "member"]
    
    def can_query(self) -> bool:
        """Check if can query"""
        return self.is_active and self.role != "viewer"
    
    def to_dict(self, include_org: bool = False) -> Dict[str, Any]:
        """Convert to dictionary"""
        data = {
            'id': self.id,
            'email': self.email,
            'username': self.username,
            'full_name': self.full_name,
            'role': self.role,
            'is_active': self.is_active,
            'is_verified': self.is_verified,
            'last_login': self.last_login.isoformat() if self.last_login else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        
        if include_org and self.organization:
            data['organization'] = self.organization.to_dict()
        
        return data


class OrganizationDocument(Base):
    """Document ownership and access control"""
    
    __tablename__ = "organization_documents"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    
    # Document Info
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size_mb = Column(Float, nullable=False)
    file_type = Column(String(50), nullable=False)
    
    # Processing
    status = Column(String(50), default="pending")  # pending, processing, completed, failed
    chunks_count = Column(Integer, default=0)
    
    # Access Control
    visibility = Column(String(50), default="organization")  # organization, team, private
    uploaded_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Metadata
    metadata = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    organization = relationship("Organization", back_populates="documents")


class APIKey(Base):
    """API key management"""
    
    __tablename__ = "api_keys"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    
    # Key Info
    key = Column(String(255), nullable=False, unique=True, index=True)
    name = Column(String(255), nullable=False)
    prefix = Column(String(20), nullable=False)  # First few chars for display
    
    # Status
    is_active = Column(Boolean, default=True)
    last_used = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    
    # Rate Limiting
    rate_limit = Column(Integer, default=100)  # Requests per minute
    
    # Metadata
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    organization = relationship("Organization", back_populates="api_keys")


class UsageLog(Base):
    """Usage tracking and analytics"""
    
    __tablename__ = "usage_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    
    # Event Info
    event_type = Column(String(50), nullable=False, index=True)  # query, document_upload, api_call
    event_data = Column(JSON, default={})
    
    # Resource Usage
    tokens_used = Column(Integer, default=0)
    processing_time_ms = Column(Integer, default=0)
    storage_mb = Column(Float, default=0.0)
    
    # Cost Tracking
    cost_usd = Column(Float, default=0.0)
    
    # Metadata
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    organization = relationship("Organization", back_populates="usage_logs")


# Tier Configurations
TIER_CONFIGS = {
    "free": {
        "max_users": 3,
        "max_documents": 50,
        "max_storage_mb": 500,  # 500MB
        "max_queries_per_month": 500,
        "max_api_calls_per_day": 100,
        "features": ["basic_search", "document_upload"],
        "price_monthly": 0
    },
    "starter": {
        "max_users": 10,
        "max_documents": 500,
        "max_storage_mb": 5000,  # 5GB
        "max_queries_per_month": 5000,
        "max_api_calls_per_day": 1000,
        "features": ["basic_search", "document_upload", "api_access", "analytics"],
        "price_monthly": 29
    },
    "professional": {
        "max_users": 50,
        "max_documents": 5000,
        "max_storage_mb": 50000,  # 50GB
        "max_queries_per_month": 50000,
        "max_api_calls_per_day": 10000,
        "features": ["basic_search", "advanced_rag", "api_access", "analytics", "priority_support"],
        "price_monthly": 99
    },
    "enterprise": {
        "max_users": -1,  # Unlimited
        "max_documents": -1,  # Unlimited
        "max_storage_mb": -1,  # Unlimited
        "max_queries_per_month": -1,  # Unlimited
        "max_api_calls_per_day": -1,  # Unlimited
        "features": ["all"],
        "price_monthly": "custom"
    }
}


def apply_tier_limits(organization: Organization, tier: str):
    """Apply tier limits to organization"""
    config = TIER_CONFIGS.get(tier, TIER_CONFIGS["free"])
    
    organization.tier = tier
    organization.max_users = config["max_users"]
    organization.max_documents = config["max_documents"]
    organization.max_storage_mb = config["max_storage_mb"]
    organization.max_queries_per_month = config["max_queries_per_month"]
    organization.max_api_calls_per_day = config["max_api_calls_per_day"]
