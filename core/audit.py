"""
Audit Logging

Comprehensive audit trail for security and compliance.
"""
import logging
import json
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum
from sqlalchemy import Column, Integer, String, DateTime, JSON, Index
from sqlalchemy.orm import Session

from database.models import Base

logger = logging.getLogger(__name__)


class AuditAction(Enum):
    """Audit action types"""
    # Authentication
    LOGIN = "login"
    LOGOUT = "logout"
    LOGIN_FAILED = "login_failed"
    PASSWORD_CHANGE = "password_change"
    PASSWORD_RESET = "password_reset"
    
    # User Management
    USER_CREATE = "user_create"
    USER_UPDATE = "user_update"
    USER_DELETE = "user_delete"
    USER_ROLE_CHANGE = "user_role_change"
    
    # Organization
    ORG_CREATE = "org_create"
    ORG_UPDATE = "org_update"
    ORG_DELETE = "org_delete"
    ORG_TIER_CHANGE = "org_tier_change"
    
    # Documents
    DOCUMENT_UPLOAD = "document_upload"
    DOCUMENT_DELETE = "document_delete"
    DOCUMENT_ACCESS = "document_access"
    
    # Queries
    QUERY_EXECUTE = "query_execute"
    QUERY_FAILED = "query_failed"
    
    # API
    API_KEY_CREATE = "api_key_create"
    API_KEY_DELETE = "api_key_delete"
    API_CALL = "api_call"
    
    # Security
    ACCESS_DENIED = "access_denied"
    QUOTA_EXCEEDED = "quota_exceeded"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    MALICIOUS_CONTENT = "malicious_content"
    VIRUS_DETECTED = "virus_detected"
    
    # System
    SYSTEM_ERROR = "system_error"
    CONFIG_CHANGE = "config_change"


class AuditSeverity(Enum):
    """Audit event severity"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AuditLog(Base):
    """Audit log model"""
    
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Event Info
    action = Column(String(50), nullable=False, index=True)
    severity = Column(String(20), default="info", index=True)
    
    # Context
    organization_id = Column(Integer, nullable=True, index=True)
    user_id = Column(Integer, nullable=True, index=True)
    resource_type = Column(String(50), nullable=True, index=True)
    resource_id = Column(String(255), nullable=True)
    
    # Details
    message = Column(String(500), nullable=False)
    details = Column(JSON, default={})
    
    # Request Info
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(String(500), nullable=True)
    request_id = Column(String(100), nullable=True, index=True)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Indexes
    __table_args__ = (
        Index('idx_audit_org_action', 'organization_id', 'action'),
        Index('idx_audit_user_action', 'user_id', 'action'),
        Index('idx_audit_created', 'created_at'),
    )


class AuditLogger:
    """Audit logging manager"""
    
    def __init__(self, db: Session):
        """
        Initialize audit logger
        
        Args:
            db: Database session
        """
        self.db = db
    
    def log(
        self,
        action: AuditAction,
        message: str,
        organization_id: Optional[int] = None,
        user_id: Optional[int] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        severity: AuditSeverity = AuditSeverity.INFO,
        details: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        request_id: Optional[str] = None
    ):
        """
        Log audit event
        
        Args:
            action: Audit action
            message: Event message
            organization_id: Organization ID
            user_id: User ID
            resource_type: Resource type
            resource_id: Resource ID
            severity: Event severity
            details: Additional details
            ip_address: Client IP address
            user_agent: Client user agent
            request_id: Request ID
        """
        try:
            audit_log = AuditLog(
                action=action.value,
                severity=severity.value,
                organization_id=organization_id,
                user_id=user_id,
                resource_type=resource_type,
                resource_id=resource_id,
                message=message,
                details=details or {},
                ip_address=ip_address,
                user_agent=user_agent,
                request_id=request_id
            )
            
            self.db.add(audit_log)
            self.db.commit()
            
            # Also log to application logger
            log_level = self._severity_to_log_level(severity)
            logger.log(
                log_level,
                f"AUDIT: {action.value} - {message}",
                extra={
                    'audit_action': action.value,
                    'org_id': organization_id,
                    'user_id': user_id,
                    'details': details
                }
            )
        
        except Exception as e:
            logger.error(f"Failed to write audit log: {e}", exc_info=True)
            # Don't raise - audit logging should never break the application
    
    def log_login(
        self,
        user_id: int,
        organization_id: int,
        success: bool,
        ip_address: Optional[str] = None,
        details: Optional[dict] = None
    ):
        """Log login attempt"""
        if success:
            self.log(
                action=AuditAction.LOGIN,
                message=f"User {user_id} logged in successfully",
                organization_id=organization_id,
                user_id=user_id,
                severity=AuditSeverity.INFO,
                ip_address=ip_address,
                details=details
            )
        else:
            self.log(
                action=AuditAction.LOGIN_FAILED,
                message=f"Login failed for user {user_id}",
                organization_id=organization_id,
                user_id=user_id,
                severity=AuditSeverity.WARNING,
                ip_address=ip_address,
                details=details
            )
    
    def log_document_upload(
        self,
        organization_id: int,
        user_id: int,
        document_id: str,
        filename: str,
        file_size: int,
        ip_address: Optional[str] = None
    ):
        """Log document upload"""
        self.log(
            action=AuditAction.DOCUMENT_UPLOAD,
            message=f"Document uploaded: {filename}",
            organization_id=organization_id,
            user_id=user_id,
            resource_type="document",
            resource_id=document_id,
            severity=AuditSeverity.INFO,
            ip_address=ip_address,
            details={
                'filename': filename,
                'file_size': file_size
            }
        )
    
    def log_query(
        self,
        organization_id: int,
        user_id: int,
        query_text: str,
        success: bool,
        processing_time_ms: Optional[int] = None,
        ip_address: Optional[str] = None
    ):
        """Log query execution"""
        action = AuditAction.QUERY_EXECUTE if success else AuditAction.QUERY_FAILED
        severity = AuditSeverity.INFO if success else AuditSeverity.WARNING
        
        self.log(
            action=action,
            message=f"Query {'executed' if success else 'failed'}: {query_text[:100]}",
            organization_id=organization_id,
            user_id=user_id,
            resource_type="query",
            severity=severity,
            ip_address=ip_address,
            details={
                'query': query_text,
                'processing_time_ms': processing_time_ms
            }
        )
    
    def log_access_denied(
        self,
        organization_id: Optional[int],
        user_id: Optional[int],
        resource_type: str,
        resource_id: str,
        reason: str,
        ip_address: Optional[str] = None
    ):
        """Log access denied"""
        self.log(
            action=AuditAction.ACCESS_DENIED,
            message=f"Access denied to {resource_type} {resource_id}: {reason}",
            organization_id=organization_id,
            user_id=user_id,
            resource_type=resource_type,
            resource_id=resource_id,
            severity=AuditSeverity.WARNING,
            ip_address=ip_address,
            details={'reason': reason}
        )
    
    def log_security_event(
        self,
        event_type: AuditAction,
        message: str,
        organization_id: Optional[int] = None,
        user_id: Optional[int] = None,
        ip_address: Optional[str] = None,
        details: Optional[dict] = None
    ):
        """Log security event"""
        self.log(
            action=event_type,
            message=message,
            organization_id=organization_id,
            user_id=user_id,
            severity=AuditSeverity.CRITICAL,
            ip_address=ip_address,
            details=details
        )
    
    def get_logs(
        self,
        organization_id: Optional[int] = None,
        user_id: Optional[int] = None,
        action: Optional[AuditAction] = None,
        severity: Optional[AuditSeverity] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100
    ) -> list:
        """
        Get audit logs
        
        Args:
            organization_id: Filter by organization
            user_id: Filter by user
            action: Filter by action
            severity: Filter by severity
            start_date: Filter by start date
            end_date: Filter by end date
            limit: Maximum results
        
        Returns:
            List of audit logs
        """
        query = self.db.query(AuditLog)
        
        if organization_id:
            query = query.filter(AuditLog.organization_id == organization_id)
        if user_id:
            query = query.filter(AuditLog.user_id == user_id)
        if action:
            query = query.filter(AuditLog.action == action.value)
        if severity:
            query = query.filter(AuditLog.severity == severity.value)
        if start_date:
            query = query.filter(AuditLog.created_at >= start_date)
        if end_date:
            query = query.filter(AuditLog.created_at <= end_date)
        
        query = query.order_by(AuditLog.created_at.desc())
        query = query.limit(limit)
        
        return query.all()
    
    def _severity_to_log_level(self, severity: AuditSeverity) -> int:
        """Convert audit severity to log level"""
        mapping = {
            AuditSeverity.INFO: logging.INFO,
            AuditSeverity.WARNING: logging.WARNING,
            AuditSeverity.ERROR: logging.ERROR,
            AuditSeverity.CRITICAL: logging.CRITICAL
        }
        return mapping.get(severity, logging.INFO)


def create_audit_middleware(db: Session):
    """
    Create audit middleware for Flask/FastAPI
    
    Args:
        db: Database session
    
    Returns:
        Middleware function
    """
    audit_logger = AuditLogger(db)
    
    def audit_middleware(request, call_next):
        """Log API requests"""
        import time
        
        start_time = time.time()
        
        try:
            response = call_next(request)
            processing_time = int((time.time() - start_time) * 1000)
            
            # Log API call
            audit_logger.log(
                action=AuditAction.API_CALL,
                message=f"{request.method} {request.url.path}",
                ip_address=request.client.host if hasattr(request, 'client') else None,
                user_agent=request.headers.get('user-agent'),
                details={
                    'method': request.method,
                    'path': request.url.path,
                    'status_code': response.status_code if hasattr(response, 'status_code') else 200,
                    'processing_time_ms': processing_time
                }
            )
            
            return response
        
        except Exception as e:
            # Log error
            audit_logger.log(
                action=AuditAction.SYSTEM_ERROR,
                message=f"Request error: {str(e)}",
                severity=AuditSeverity.ERROR,
                ip_address=request.client.host if hasattr(request, 'client') else None,
                details={
                    'method': request.method,
                    'path': request.url.path,
                    'error': str(e)
                }
            )
            raise
    
    return audit_middleware
