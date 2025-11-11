"""
Custom Exception Classes for RAGenius

Comprehensive exception hierarchy for better error handling and debugging.
"""
from typing import Optional, Dict, Any
from enum import Enum


class ErrorSeverity(Enum):
    """Error severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ErrorCategory(Enum):
    """Error categories for classification"""
    VALIDATION = "validation"
    AUTHENTICATION = "authentication"
    AUTHORIZATION = "authorization"
    RESOURCE = "resource"
    EXTERNAL_SERVICE = "external_service"
    DATABASE = "database"
    PROCESSING = "processing"
    CONFIGURATION = "configuration"
    RATE_LIMIT = "rate_limit"
    QUOTA = "quota"


class RAGeniusBaseException(Exception):
    """Base exception for all RAGenius errors"""
    
    def __init__(
        self,
        message: str,
        severity: ErrorSeverity = ErrorSeverity.ERROR,
        category: ErrorCategory = ErrorCategory.PROCESSING,
        user_message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        retry_after: Optional[int] = None
    ):
        """
        Initialize exception
        
        Args:
            message: Technical error message
            severity: Error severity level
            category: Error category
            user_message: User-friendly message
            details: Additional error details
            retry_after: Seconds to wait before retry
        """
        super().__init__(message)
        self.message = message
        self.severity = severity
        self.category = category
        self.user_message = user_message or self._default_user_message()
        self.details = details or {}
        self.retry_after = retry_after
    
    def _default_user_message(self) -> str:
        """Generate default user-friendly message"""
        return "An error occurred while processing your request. Please try again."
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to dictionary"""
        return {
            'error': self.__class__.__name__,
            'message': self.message,
            'user_message': self.user_message,
            'severity': self.severity.value,
            'category': self.category.value,
            'details': self.details,
            'retry_after': self.retry_after
        }


# ===== Validation Errors =====

class ValidationError(RAGeniusBaseException):
    """Base class for validation errors"""
    
    def __init__(self, message: str, field: Optional[str] = None, **kwargs):
        super().__init__(
            message,
            severity=ErrorSeverity.WARNING,
            category=ErrorCategory.VALIDATION,
            **kwargs
        )
        self.field = field
        if field:
            self.details['field'] = field


class InvalidFileTypeError(ValidationError):
    """Invalid file type uploaded"""
    
    def __init__(self, file_type: str, allowed_types: list):
        super().__init__(
            f"Invalid file type: {file_type}",
            user_message=f"File type '{file_type}' is not supported. Allowed types: {', '.join(allowed_types)}",
            details={'file_type': file_type, 'allowed_types': allowed_types}
        )


class FileSizeLimitError(ValidationError):
    """File size exceeds limit"""
    
    def __init__(self, file_size: int, max_size: int):
        super().__init__(
            f"File size {file_size} exceeds limit {max_size}",
            user_message=f"File is too large. Maximum size is {max_size // (1024*1024)}MB",
            details={'file_size': file_size, 'max_size': max_size}
        )


class InvalidQueryError(ValidationError):
    """Invalid query format or content"""
    
    def _default_user_message(self) -> str:
        return "Your query is invalid. Please check the format and try again."


class MaliciousContentError(ValidationError):
    """Malicious content detected"""
    
    def __init__(self, reason: str):
        super().__init__(
            f"Malicious content detected: {reason}",
            severity=ErrorSeverity.CRITICAL,
            user_message="Your upload has been blocked due to security concerns.",
            details={'reason': reason}
        )


# ===== Authentication & Authorization Errors =====

class AuthenticationError(RAGeniusBaseException):
    """Authentication failed"""
    
    def __init__(self, message: str = "Authentication failed", **kwargs):
        super().__init__(
            message,
            severity=ErrorSeverity.ERROR,
            category=ErrorCategory.AUTHENTICATION,
            user_message="Authentication failed. Please check your credentials.",
            **kwargs
        )


class InvalidTokenError(AuthenticationError):
    """Invalid or expired token"""
    
    def _default_user_message(self) -> str:
        return "Your session has expired. Please log in again."


class AuthorizationError(RAGeniusBaseException):
    """Authorization failed"""
    
    def __init__(self, resource: str, action: str, **kwargs):
        super().__init__(
            f"Not authorized to {action} {resource}",
            severity=ErrorSeverity.ERROR,
            category=ErrorCategory.AUTHORIZATION,
            user_message=f"You don't have permission to {action} this resource.",
            details={'resource': resource, 'action': action},
            **kwargs
        )


class InsufficientPermissionsError(AuthorizationError):
    """Insufficient permissions for action"""
    pass


# ===== Resource Errors =====

class ResourceError(RAGeniusBaseException):
    """Base class for resource errors"""
    
    def __init__(self, message: str, **kwargs):
        super().__init__(
            message,
            category=ErrorCategory.RESOURCE,
            **kwargs
        )


class ResourceNotFoundError(ResourceError):
    """Resource not found"""
    
    def __init__(self, resource_type: str, resource_id: str):
        super().__init__(
            f"{resource_type} not found: {resource_id}",
            severity=ErrorSeverity.WARNING,
            user_message=f"The requested {resource_type.lower()} could not be found.",
            details={'resource_type': resource_type, 'resource_id': resource_id}
        )


class ResourceExistsError(ResourceError):
    """Resource already exists"""
    
    def __init__(self, resource_type: str, resource_id: str):
        super().__init__(
            f"{resource_type} already exists: {resource_id}",
            severity=ErrorSeverity.WARNING,
            user_message=f"A {resource_type.lower()} with this identifier already exists.",
            details={'resource_type': resource_type, 'resource_id': resource_id}
        )


# ===== Quota & Rate Limit Errors =====

class QuotaExceededError(RAGeniusBaseException):
    """Resource quota exceeded"""
    
    def __init__(self, quota_type: str, limit: int, current: int, reset_time: Optional[int] = None):
        super().__init__(
            f"{quota_type} quota exceeded: {current}/{limit}",
            severity=ErrorSeverity.ERROR,
            category=ErrorCategory.QUOTA,
            user_message=f"You've exceeded your {quota_type} quota. Limit: {limit}",
            details={
                'quota_type': quota_type,
                'limit': limit,
                'current': current,
                'reset_time': reset_time
            },
            retry_after=reset_time
        )


class RateLimitError(RAGeniusBaseException):
    """Rate limit exceeded"""
    
    def __init__(self, limit: int, window: int, retry_after: int):
        super().__init__(
            f"Rate limit exceeded: {limit} requests per {window} seconds",
            severity=ErrorSeverity.WARNING,
            category=ErrorCategory.RATE_LIMIT,
            user_message=f"Too many requests. Please wait {retry_after} seconds before trying again.",
            details={'limit': limit, 'window': window},
            retry_after=retry_after
        )


# ===== External Service Errors =====

class ExternalServiceError(RAGeniusBaseException):
    """External service error"""
    
    def __init__(self, service: str, message: str, **kwargs):
        super().__init__(
            f"{service} error: {message}",
            category=ErrorCategory.EXTERNAL_SERVICE,
            user_message="An external service is temporarily unavailable. Please try again later.",
            details={'service': service},
            **kwargs
        )


class OpenAIError(ExternalServiceError):
    """OpenAI API error"""
    
    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(
            "OpenAI",
            message,
            details={'status_code': status_code}
        )


class EmbeddingError(ExternalServiceError):
    """Embedding generation error"""
    
    def __init__(self, message: str):
        super().__init__("Embedding Service", message)


class VectorStoreError(ExternalServiceError):
    """Vector store error"""
    
    def __init__(self, message: str):
        super().__init__("Vector Store", message)


# ===== Database Errors =====

class DatabaseError(RAGeniusBaseException):
    """Database error"""
    
    def __init__(self, message: str, operation: str, **kwargs):
        super().__init__(
            f"Database {operation} error: {message}",
            category=ErrorCategory.DATABASE,
            user_message="A database error occurred. Please try again.",
            details={'operation': operation},
            **kwargs
        )


class DatabaseConnectionError(DatabaseError):
    """Database connection error"""
    
    def __init__(self, message: str):
        super().__init__(
            message,
            operation="connection",
            severity=ErrorSeverity.CRITICAL,
            user_message="Unable to connect to the database. Please contact support."
        )


class DatabaseIntegrityError(DatabaseError):
    """Database integrity constraint violation"""
    
    def __init__(self, message: str):
        super().__init__(message, operation="integrity")


# ===== Processing Errors =====

class ProcessingError(RAGeniusBaseException):
    """Processing error"""
    
    def __init__(self, message: str, step: Optional[str] = None, **kwargs):
        super().__init__(
            message,
            category=ErrorCategory.PROCESSING,
            user_message="An error occurred while processing your request.",
            details={'step': step} if step else {},
            **kwargs
        )


class DocumentProcessingError(ProcessingError):
    """Document processing error"""
    
    def __init__(self, message: str, document_id: Optional[str] = None):
        super().__init__(
            message,
            step="document_processing",
            user_message="Unable to process the document. Please check the file format.",
            details={'document_id': document_id} if document_id else {}
        )


class ChunkingError(ProcessingError):
    """Chunking error"""
    
    def __init__(self, message: str):
        super().__init__(message, step="chunking")


class QueryProcessingError(ProcessingError):
    """Query processing error"""
    
    def __init__(self, message: str):
        super().__init__(
            message,
            step="query_processing",
            user_message="Unable to process your query. Please rephrase and try again."
        )


# ===== Configuration Errors =====

class ConfigurationError(RAGeniusBaseException):
    """Configuration error"""
    
    def __init__(self, message: str, config_key: Optional[str] = None, **kwargs):
        super().__init__(
            message,
            severity=ErrorSeverity.CRITICAL,
            category=ErrorCategory.CONFIGURATION,
            user_message="System configuration error. Please contact support.",
            details={'config_key': config_key} if config_key else {},
            **kwargs
        )


class MissingConfigError(ConfigurationError):
    """Missing required configuration"""
    
    def __init__(self, config_key: str):
        super().__init__(
            f"Missing required configuration: {config_key}",
            config_key=config_key
        )


class InvalidConfigError(ConfigurationError):
    """Invalid configuration value"""
    
    def __init__(self, config_key: str, value: Any, expected: str):
        super().__init__(
            f"Invalid configuration for {config_key}: expected {expected}, got {value}",
            config_key=config_key,
            details={'value': value, 'expected': expected}
        )


# ===== Utility Functions =====

def get_user_friendly_error(exception: Exception) -> str:
    """
    Get user-friendly error message from any exception
    
    Args:
        exception: Any exception
    
    Returns:
        User-friendly error message
    """
    if isinstance(exception, RAGeniusBaseException):
        return exception.user_message
    
    # Map common exceptions to user-friendly messages
    error_messages = {
        FileNotFoundError: "The requested file could not be found.",
        PermissionError: "You don't have permission to access this resource.",
        ValueError: "Invalid input value provided.",
        KeyError: "Required information is missing.",
        ConnectionError: "Unable to connect to the service.",
        TimeoutError: "The request timed out. Please try again.",
    }
    
    for error_type, message in error_messages.items():
        if isinstance(exception, error_type):
            return message
    
    return "An unexpected error occurred. Please try again or contact support."


def is_retryable(exception: Exception) -> bool:
    """
    Check if an exception is retryable
    
    Args:
        exception: Exception to check
    
    Returns:
        True if retryable
    """
    # RAGenius exceptions with retry_after are retryable
    if isinstance(exception, RAGeniusBaseException):
        return exception.retry_after is not None
    
    # Network and temporary errors are retryable
    retryable_types = (
        ConnectionError,
        TimeoutError,
        OSError,
    )
    
    return isinstance(exception, retryable_types)


def get_retry_delay(exception: Exception) -> int:
    """
    Get retry delay for an exception
    
    Args:
        exception: Exception
    
    Returns:
        Retry delay in seconds (0 if not retryable)
    """
    if isinstance(exception, RAGeniusBaseException):
        return exception.retry_after or 0
    
    if is_retryable(exception):
        return 5  # Default 5 seconds
    
    return 0
