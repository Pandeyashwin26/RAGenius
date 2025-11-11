"""
Sentry Integration for Error Tracking

Comprehensive error and performance monitoring with Sentry.
"""
import os
import logging
from typing import Optional, Dict, Any
from functools import wraps

logger = logging.getLogger(__name__)

# Global Sentry SDK instance
_sentry_sdk = None


def init_sentry(
    dsn: Optional[str] = None,
    environment: str = "production",
    traces_sample_rate: float = 0.1,
    profiles_sample_rate: float = 0.1,
    release: Optional[str] = None
) -> bool:
    """
    Initialize Sentry SDK
    
    Args:
        dsn: Sentry DSN (defaults to SENTRY_DSN env var)
        environment: Environment name
        traces_sample_rate: Trace sampling rate (0.0 to 1.0)
        profiles_sample_rate: Profile sampling rate (0.0 to 1.0)
        release: Release version
    
    Returns:
        True if initialized successfully
    """
    global _sentry_sdk
    
    try:
        import sentry_sdk
        from sentry_sdk.integrations.logging import LoggingIntegration
        from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
        from sentry_sdk.integrations.redis import RedisIntegration
        
        dsn = dsn or os.getenv("SENTRY_DSN")
        if not dsn:
            logger.warning("Sentry DSN not provided, error tracking disabled")
            return False
        
        # Configure logging integration
        logging_integration = LoggingIntegration(
            level=logging.INFO,        # Capture info and above as breadcrumbs
            event_level=logging.ERROR  # Send errors as events
        )
        
        sentry_sdk.init(
            dsn=dsn,
            environment=environment,
            release=release or os.getenv("APP_VERSION", "1.0.0"),
            traces_sample_rate=traces_sample_rate,
            profiles_sample_rate=profiles_sample_rate,
            integrations=[
                logging_integration,
                SqlalchemyIntegration(),
                RedisIntegration()
            ],
            # Custom options
            attach_stacktrace=True,
            send_default_pii=False,  # Don't send PII automatically
            before_send=before_send_hook,
            before_breadcrumb=before_breadcrumb_hook
        )
        
        _sentry_sdk = sentry_sdk
        logger.info(f"Sentry initialized for environment: {environment}")
        return True
    
    except ImportError:
        logger.warning("sentry-sdk not installed, error tracking disabled")
        return False
    except Exception as e:
        logger.error(f"Failed to initialize Sentry: {e}")
        return False


def before_send_hook(event: Dict[str, Any], hint: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Process events before sending to Sentry
    
    Filter out sensitive data and add custom context
    """
    # Filter out sensitive data
    if 'request' in event:
        if 'headers' in event['request']:
            # Remove authorization headers
            event['request']['headers'].pop('Authorization', None)
            event['request']['headers'].pop('X-API-Key', None)
    
    # Add custom tags
    event.setdefault('tags', {})
    event['tags']['app'] = 'ragenius'
    
    return event


def before_breadcrumb_hook(crumb: Dict[str, Any], hint: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Process breadcrumbs before adding to event
    
    Filter out noisy breadcrumbs
    """
    # Filter out health check requests
    if crumb.get('category') == 'httplib':
        if crumb.get('data', {}).get('url', '').endswith('/health'):
            return None
    
    return crumb


def capture_exception(
    error: Exception,
    context: Optional[Dict[str, Any]] = None,
    tags: Optional[Dict[str, str]] = None,
    level: str = "error"
):
    """
    Capture exception to Sentry
    
    Args:
        error: Exception to capture
        context: Additional context data
        tags: Custom tags
        level: Error level (error, warning, info)
    """
    if _sentry_sdk is None:
        logger.error(f"Sentry not initialized, cannot capture: {error}")
        return
    
    try:
        with _sentry_sdk.push_scope() as scope:
            # Set level
            scope.level = level
            
            # Add tags
            if tags:
                for key, value in tags.items():
                    scope.set_tag(key, value)
            
            # Add context
            if context:
                scope.set_context("custom", context)
            
            # Capture exception
            _sentry_sdk.capture_exception(error)
    
    except Exception as e:
        logger.error(f"Failed to capture exception to Sentry: {e}")


def capture_message(
    message: str,
    level: str = "info",
    context: Optional[Dict[str, Any]] = None,
    tags: Optional[Dict[str, str]] = None
):
    """
    Capture message to Sentry
    
    Args:
        message: Message to capture
        level: Message level (info, warning, error)
        context: Additional context data
        tags: Custom tags
    """
    if _sentry_sdk is None:
        logger.warning(f"Sentry not initialized, cannot capture message: {message}")
        return
    
    try:
        with _sentry_sdk.push_scope() as scope:
            # Set level
            scope.level = level
            
            # Add tags
            if tags:
                for key, value in tags.items():
                    scope.set_tag(key, value)
            
            # Add context
            if context:
                scope.set_context("custom", context)
            
            # Capture message
            _sentry_sdk.capture_message(message)
    
    except Exception as e:
        logger.error(f"Failed to capture message to Sentry: {e}")


def set_user_context(
    user_id: Optional[str] = None,
    username: Optional[str] = None,
    email: Optional[str] = None,
    organization_id: Optional[str] = None
):
    """
    Set user context for error tracking
    
    Args:
        user_id: User ID
        username: Username
        email: User email (will be anonymized)
        organization_id: Organization ID
    """
    if _sentry_sdk is None:
        return
    
    try:
        user_data = {}
        
        if user_id:
            user_data['id'] = user_id
        if username:
            user_data['username'] = username
        if email:
            # Anonymize email for privacy
            user_data['email'] = email.split('@')[0][:3] + "***@" + email.split('@')[1]
        if organization_id:
            user_data['organization_id'] = organization_id
        
        _sentry_sdk.set_user(user_data)
    
    except Exception as e:
        logger.error(f"Failed to set user context: {e}")


def clear_user_context():
    """Clear user context"""
    if _sentry_sdk is None:
        return
    
    try:
        _sentry_sdk.set_user(None)
    except Exception as e:
        logger.error(f"Failed to clear user context: {e}")


def add_breadcrumb(
    message: str,
    category: str = "custom",
    level: str = "info",
    data: Optional[Dict[str, Any]] = None
):
    """
    Add breadcrumb to error trace
    
    Args:
        message: Breadcrumb message
        category: Breadcrumb category
        level: Breadcrumb level
        data: Additional data
    """
    if _sentry_sdk is None:
        return
    
    try:
        _sentry_sdk.add_breadcrumb(
            message=message,
            category=category,
            level=level,
            data=data or {}
        )
    except Exception as e:
        logger.error(f"Failed to add breadcrumb: {e}")


def monitor_performance(operation_name: str):
    """
    Decorator to monitor function performance
    
    Args:
        operation_name: Name of the operation
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if _sentry_sdk is None:
                return func(*args, **kwargs)
            
            try:
                with _sentry_sdk.start_transaction(op=operation_name, name=func.__name__):
                    return func(*args, **kwargs)
            except Exception as e:
                capture_exception(e, context={'operation': operation_name})
                raise
        
        return wrapper
    return decorator


# Convenience decorators
def monitor_query(func):
    """Monitor query execution"""
    return monitor_performance("query")(func)


def monitor_document_processing(func):
    """Monitor document processing"""
    return monitor_performance("document.processing")(func)


def monitor_api_call(func):
    """Monitor API call"""
    return monitor_performance("api.call")(func)
