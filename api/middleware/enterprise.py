"""
Enterprise Middleware

Middleware for authentication, authorization, quota enforcement, and audit logging.
"""
import time
import logging
from typing import Optional, Callable
from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.cors import CORSMiddleware

from core.exceptions import (
    QuotaExceededError, RateLimitError, AuthenticationError,
    AuthorizationError, get_user_friendly_error
)
from core.quota_manager import QuotaManager, rate_limiter
from core.audit import AuditLogger, AuditAction, AuditSeverity
from core.multi_tenancy import Organization, User, APIKey
from database import DatabaseManager
from monitoring.sentry_config import capture_exception, set_user_context
from monitoring.metrics import metrics_collector
from monitoring.logging_config import set_log_context, clear_log_context

logger = logging.getLogger(__name__)


class EnterpriseMiddleware(BaseHTTPMiddleware):
    """
    Enterprise middleware for authentication, quota enforcement, and audit logging
    """
    
    async def dispatch(self, request: Request, call_next: Callable):
        # Generate request ID
        request_id = f"{time.time()}-{id(request)}"
        request.state.request_id = request_id
        
        # Set logging context
        set_log_context(request_id=request_id)
        
        start_time = time.time()
        
        try:
            # Skip middleware for health checks and metrics
            if request.url.path in ['/health', '/health/ready', '/health/live', '/metrics']:
                response = await call_next(request)
                return response
            
            # Skip middleware for docs
            if request.url.path.startswith('/docs') or request.url.path.startswith('/openapi'):
                response = await call_next(request)
                return response
            
            # Authenticate request
            user, organization = await self._authenticate(request)
            
            if user and organization:
                # Set context for logging and monitoring
                request.state.user = user
                request.state.organization = organization
                set_log_context(user_id=str(user.id), organization_id=str(organization.id))
                set_user_context(
                    user_id=str(user.id),
                    username=user.username,
                    email=user.email,
                    organization_id=str(organization.id)
                )
                
                # Check quotas
                await self._check_quotas(request, organization)
                
                # Rate limiting
                await self._check_rate_limit(request, organization)
            
            # Process request
            response = await call_next(request)
            
            # Log successful request
            if user and organization:
                await self._log_request(request, response, user, organization, start_time)
            
            # Track metrics
            duration = time.time() - start_time
            metrics_collector.increment_counter(
                "ragenius_api_requests_total",
                labels={"status": "success", "method": request.method, "path": request.url.path}
            )
            metrics_collector.observe_histogram(
                "ragenius_api_request_duration_seconds",
                duration,
                labels={"method": request.method, "path": request.url.path}
            )
            
            return response
        
        except (QuotaExceededError, RateLimitError, AuthenticationError, AuthorizationError) as e:
            # Handle enterprise exceptions
            duration = time.time() - start_time
            
            # Log error
            logger.warning(f"Enterprise error: {e}")
            
            # Track metrics
            metrics_collector.increment_counter(
                "ragenius_api_requests_total",
                labels={"status": "error", "error_type": e.__class__.__name__}
            )
            metrics_collector.increment_counter("ragenius_errors_total", labels={"type": "enterprise"})
            
            # Return user-friendly error
            error_message = get_user_friendly_error(e)
            status_code = status.HTTP_429_TOO_MANY_REQUESTS if isinstance(e, (QuotaExceededError, RateLimitError)) else status.HTTP_401_UNAUTHORIZED
            
            return JSONResponse(
                status_code=status_code,
                content={
                    "error": e.__class__.__name__,
                    "message": error_message,
                    "details": e.to_dict() if hasattr(e, 'to_dict') else {}
                }
            )
        
        except Exception as e:
            # Handle unexpected errors
            logger.error(f"Unexpected error in middleware: {e}", exc_info=True)
            
            # Capture to Sentry
            capture_exception(e)
            
            # Track metrics
            metrics_collector.increment_counter("ragenius_errors_total", labels={"type": "unexpected"})
            
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "error": "InternalServerError",
                    "message": "An unexpected error occurred. Please try again later."
                }
            )
        
        finally:
            # Clear context
            clear_log_context()
    
    async def _authenticate(self, request: Request) -> tuple[Optional[User], Optional[Organization]]:
        """Authenticate user from JWT token or API key"""
        db = DatabaseManager()
        
        # Try API key first
        api_key = request.headers.get('X-API-Key')
        if api_key:
            with db.get_session() as session:
                key_obj = session.query(APIKey).filter_by(key=api_key, is_active=True).first()
                if key_obj:
                    organization = session.query(Organization).filter_by(id=key_obj.organization_id).first()
                    # API keys don't have a user, return None for user
                    return None, organization
        
        # Try JWT token
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.replace('Bearer ', '')
            # TODO: Implement JWT token validation
            # For now, return None (unauthenticated requests allowed)
            return None, None
        
        return None, None
    
    async def _check_quotas(self, request: Request, organization: Organization):
        """Check if organization has quota available"""
        db = DatabaseManager()
        
        with db.get_session() as session:
            quota_mgr = QuotaManager(session)
            
            # Check API quota for all requests
            quota_mgr.check_api_quota(organization)
            
            # Check query quota for query endpoints
            if request.url.path.startswith('/api/query'):
                quota_mgr.check_query_quota(organization)
    
    async def _check_rate_limit(self, request: Request, organization: Organization):
        """Check rate limits"""
        # Organization-level rate limiting
        key = f"org:{organization.id}"
        rate_limiter.check_rate_limit(
            key=key,
            limit=100,  # 100 requests per minute
            window_seconds=60
        )
    
    async def _log_request(
        self,
        request: Request,
        response,
        user: Optional[User],
        organization: Organization,
        start_time: float
    ):
        """Log request to audit log"""
        db = DatabaseManager()
        
        with db.get_session() as session:
            audit = AuditLogger(session)
            
            duration_ms = int((time.time() - start_time) * 1000)
            
            audit.log(
                action=AuditAction.API_CALL,
                message=f"{request.method} {request.url.path}",
                organization_id=organization.id,
                user_id=user.id if user else None,
                severity=AuditSeverity.INFO,
                details={
                    'method': request.method,
                    'path': str(request.url.path),
                    'status_code': response.status_code,
                    'duration_ms': duration_ms
                },
                ip_address=request.client.host if request.client else None,
                user_agent=request.headers.get('User-Agent'),
                request_id=request.state.request_id
            )


def setup_cors(app):
    """Setup CORS middleware"""
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure based on environment
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


def setup_enterprise_middleware(app):
    """Setup all enterprise middleware"""
    # CORS should be first
    setup_cors(app)
    
    # Enterprise middleware
    app.add_middleware(EnterpriseMiddleware)
