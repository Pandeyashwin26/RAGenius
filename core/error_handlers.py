"""
Error Handling Utilities

Decorators and utilities for comprehensive error handling.
"""
import functools
import logging
import time
import traceback
from typing import Callable, Optional, Any, Type, Tuple
from contextlib import contextmanager

from core.exceptions import (
    RAGeniusBaseException,
    ErrorSeverity,
    ProcessingError,
    ExternalServiceError,
    is_retryable,
    get_retry_delay
)

logger = logging.getLogger(__name__)


def with_retry(
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,)
):
    """
    Retry decorator with exponential backoff
    
    Args:
        max_attempts: Maximum number of retry attempts
        delay: Initial delay between retries (seconds)
        backoff: Backoff multiplier
        exceptions: Tuple of exceptions to catch and retry
    
    Example:
        @with_retry(max_attempts=3, delay=1.0)
        def call_external_api():
            # Code that might fail temporarily
            pass
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            current_delay = delay
            
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                
                except exceptions as e:
                    last_exception = e
                    
                    # Check if retryable
                    if not is_retryable(e) and attempt == max_attempts:
                        raise
                    
                    if attempt < max_attempts:
                        # Get retry delay from exception if available
                        retry_delay = get_retry_delay(e) or current_delay
                        
                        logger.warning(
                            f"Attempt {attempt}/{max_attempts} failed for {func.__name__}: {e}. "
                            f"Retrying in {retry_delay}s..."
                        )
                        
                        time.sleep(retry_delay)
                        current_delay *= backoff
                    else:
                        logger.error(
                            f"All {max_attempts} attempts failed for {func.__name__}: {e}"
                        )
                        raise
            
            if last_exception:
                raise last_exception
        
        return wrapper
    return decorator


def with_error_handling(
    log_errors: bool = True,
    raise_errors: bool = True,
    default_return: Any = None,
    error_message: Optional[str] = None
):
    """
    Error handling decorator
    
    Args:
        log_errors: Whether to log errors
        raise_errors: Whether to re-raise errors
        default_return: Default value to return on error
        error_message: Custom error message
    
    Example:
        @with_error_handling(log_errors=True, raise_errors=False, default_return=[])
        def get_documents():
            # Code that might fail
            pass
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            
            except RAGeniusBaseException as e:
                if log_errors:
                    logger.error(
                        f"RAGenius error in {func.__name__}: {e.message}",
                        extra={'error_details': e.to_dict()}
                    )
                
                if raise_errors:
                    raise
                else:
                    return default_return
            
            except Exception as e:
                if log_errors:
                    logger.error(
                        f"Unexpected error in {func.__name__}: {e}",
                        exc_info=True
                    )
                
                if raise_errors:
                    # Wrap in ProcessingError
                    raise ProcessingError(
                        error_message or f"Error in {func.__name__}: {str(e)}"
                    ) from e
                else:
                    return default_return
        
        return wrapper
    return decorator


def with_timeout(seconds: int):
    """
    Timeout decorator (requires signal module - Unix only)
    
    For cross-platform timeout, use threading.
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            import threading
            
            result = [None]
            exception = [None]
            
            def target():
                try:
                    result[0] = func(*args, **kwargs)
                except Exception as e:
                    exception[0] = e
            
            thread = threading.Thread(target=target)
            thread.daemon = True
            thread.start()
            thread.join(timeout=seconds)
            
            if thread.is_alive():
                logger.error(f"Function {func.__name__} timed out after {seconds}s")
                raise TimeoutError(f"Function {func.__name__} timed out after {seconds}s")
            
            if exception[0]:
                raise exception[0]
            
            return result[0]
        
        return wrapper
    return decorator


@contextmanager
def error_context(
    operation: str,
    reraise: bool = True,
    log_level: int = logging.ERROR
):
    """
    Context manager for error handling
    
    Args:
        operation: Name of operation for logging
        reraise: Whether to re-raise exceptions
        log_level: Logging level for errors
    
    Example:
        with error_context("document_processing"):
            process_document(file)
    """
    try:
        yield
    
    except RAGeniusBaseException as e:
        logger.log(
            log_level,
            f"RAGenius error in {operation}: {e.message}",
            extra={'error_details': e.to_dict()}
        )
        
        if reraise:
            raise
    
    except Exception as e:
        logger.log(
            log_level,
            f"Unexpected error in {operation}: {e}",
            exc_info=True
        )
        
        if reraise:
            raise ProcessingError(f"Error in {operation}: {str(e)}") from e


def safe_execute(
    func: Callable,
    *args,
    default: Any = None,
    log_errors: bool = True,
    **kwargs
) -> Any:
    """
    Safely execute a function with error handling
    
    Args:
        func: Function to execute
        *args: Positional arguments
        default: Default value on error
        log_errors: Whether to log errors
        **kwargs: Keyword arguments
    
    Returns:
        Function result or default value
    
    Example:
        result = safe_execute(risky_function, arg1, arg2, default=[], log_errors=True)
    """
    try:
        return func(*args, **kwargs)
    
    except Exception as e:
        if log_errors:
            logger.error(f"Error executing {func.__name__}: {e}", exc_info=True)
        
        return default


class ErrorCollector:
    """Collect multiple errors and handle them together"""
    
    def __init__(self, continue_on_error: bool = True):
        """
        Initialize error collector
        
        Args:
            continue_on_error: Whether to continue after errors
        """
        self.errors = []
        self.continue_on_error = continue_on_error
    
    def add_error(self, error: Exception, context: Optional[str] = None):
        """Add an error to the collection"""
        self.errors.append({
            'error': error,
            'context': context,
            'traceback': traceback.format_exc()
        })
    
    def has_errors(self) -> bool:
        """Check if any errors collected"""
        return len(self.errors) > 0
    
    def get_errors(self) -> list:
        """Get all collected errors"""
        return self.errors
    
    def raise_if_errors(self):
        """Raise exception if any errors collected"""
        if self.has_errors():
            error_messages = [
                f"{err['context']}: {err['error']}" if err['context'] else str(err['error'])
                for err in self.errors
            ]
            raise ProcessingError(
                f"Multiple errors occurred: {'; '.join(error_messages[:3])}",
                details={'error_count': len(self.errors), 'errors': error_messages}
            )
    
    @contextmanager
    def catch(self, context: Optional[str] = None):
        """
        Context manager to catch and collect errors
        
        Example:
            collector = ErrorCollector()
            for item in items:
                with collector.catch(f"Processing {item}"):
                    process(item)
            
            collector.raise_if_errors()
        """
        try:
            yield
        except Exception as e:
            self.add_error(e, context)
            if not self.continue_on_error:
                raise


class CircuitBreaker:
    """
    Circuit breaker pattern for external service calls
    
    States:
    - CLOSED: Normal operation
    - OPEN: Circuit broken, fail fast
    - HALF_OPEN: Testing if service recovered
    """
    
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: int = 60,
        expected_exception: Type[Exception] = Exception
    ):
        """
        Initialize circuit breaker
        
        Args:
            failure_threshold: Number of failures before opening
            recovery_timeout: Seconds before trying to recover
            expected_exception: Exception type to track
        """
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception
        
        self.failure_count = 0
        self.last_failure_time = None
        self.state = 'CLOSED'
    
    def call(self, func: Callable, *args, **kwargs) -> Any:
        """
        Execute function through circuit breaker
        
        Args:
            func: Function to execute
            *args: Positional arguments
            **kwargs: Keyword arguments
        
        Returns:
            Function result
        
        Raises:
            ExternalServiceError: If circuit is open
        """
        if self.state == 'OPEN':
            if self._should_attempt_reset():
                self.state = 'HALF_OPEN'
                logger.info("Circuit breaker entering HALF_OPEN state")
            else:
                raise ExternalServiceError(
                    "Circuit Breaker",
                    f"Circuit is OPEN. Service unavailable.",
                    retry_after=self.recovery_timeout
                )
        
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        
        except self.expected_exception as e:
            self._on_failure()
            raise
    
    def _should_attempt_reset(self) -> bool:
        """Check if should attempt to reset circuit"""
        if self.last_failure_time is None:
            return True
        
        return (time.time() - self.last_failure_time) >= self.recovery_timeout
    
    def _on_success(self):
        """Handle successful call"""
        self.failure_count = 0
        if self.state == 'HALF_OPEN':
            self.state = 'CLOSED'
            logger.info("Circuit breaker reset to CLOSED state")
    
    def _on_failure(self):
        """Handle failed call"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = 'OPEN'
            logger.error(
                f"Circuit breaker opened after {self.failure_count} failures"
            )


class GracefulDegradation:
    """
    Graceful degradation handler
    
    Provides fallback mechanisms when primary services fail.
    """
    
    def __init__(self):
        self.fallbacks = {}
    
    def register_fallback(self, service: str, fallback_func: Callable):
        """
        Register a fallback function for a service
        
        Args:
            service: Service name
            fallback_func: Fallback function
        """
        self.fallbacks[service] = fallback_func
    
    def execute_with_fallback(
        self,
        service: str,
        primary_func: Callable,
        *args,
        **kwargs
    ) -> Any:
        """
        Execute function with fallback
        
        Args:
            service: Service name
            primary_func: Primary function to execute
            *args: Arguments for function
            **kwargs: Keyword arguments
        
        Returns:
            Result from primary or fallback function
        """
        try:
            return primary_func(*args, **kwargs)
        
        except Exception as e:
            logger.warning(
                f"Primary service '{service}' failed: {e}. Using fallback."
            )
            
            if service in self.fallbacks:
                try:
                    return self.fallbacks[service](*args, **kwargs)
                except Exception as fallback_error:
                    logger.error(
                        f"Fallback for '{service}' also failed: {fallback_error}"
                    )
                    raise
            else:
                logger.error(f"No fallback registered for '{service}'")
                raise


# Global instances
graceful_degradation = GracefulDegradation()


def with_fallback(service: str):
    """
    Decorator to execute function with fallback
    
    Example:
        @with_fallback("embedding_service")
        def generate_embedding(text):
            # Primary embedding generation
            pass
        
        # Register fallback
        graceful_degradation.register_fallback(
            "embedding_service",
            lambda text: simple_hash_embedding(text)
        )
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            return graceful_degradation.execute_with_fallback(
                service, func, *args, **kwargs
            )
        return wrapper
    return decorator
