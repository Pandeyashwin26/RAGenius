"""
Monitoring and Observability Module

Production monitoring with metrics, logging, and error tracking.
Enterprise-grade monitoring with Prometheus, Sentry, and structured logging.
"""

# Sentry error tracking
from .sentry_config import init_sentry, capture_exception, capture_message, set_user_context, clear_user_context

# Prometheus metrics (NEW - enterprise)
from .metrics import (
    MetricsCollector,
    metrics_collector,
    track_query_time,
    track_document_processing,
    track_api_request,
    increment_counter,
    set_gauge,
    observe
)

# Structured logging
from .logging_config import setup_logging, get_logger, set_log_context, clear_log_context, LogContext

# Legacy support (deprecated - use analytics.metrics instead)
try:
    from .performance_tracker import PerformanceTracker, get_tracker, track_performance
    from .metrics_collector import get_collector
    _legacy_available = True
except ImportError:
    _legacy_available = False

__all__ = [
    # Sentry
    'init_sentry',
    'capture_exception',
    'capture_message',
    'set_user_context',
    'clear_user_context',
    
    # Metrics (Prometheus)
    'MetricsCollector',
    'metrics_collector',
    'track_query_time',
    'track_document_processing',
    'track_api_request',
    'increment_counter',
    'set_gauge',
    'observe',
    
    # Logging
    'setup_logging',
    'get_logger',
    'set_log_context',
    'clear_log_context',
    'LogContext',
]

# Add legacy exports if available (for backwards compatibility)
if _legacy_available:
    __all__.extend([
        'PerformanceTracker',
        'get_tracker',
        'track_performance',
        'get_collector',
    ])
