"""
Health Checks and System Monitoring

Comprehensive health checks for production readiness.
"""
import psutil
import logging
import time
from typing import Dict, Any, Optional
from datetime import datetime
from enum import Enum

logger = logging.getLogger(__name__)


class HealthStatus(Enum):
    """Health check status"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class HealthCheck:
    """System health check manager"""
    
    def __init__(self):
        self.checks = {}
        self.last_check_time = None
        self.check_cache = {}
        self.cache_ttl = 10  # Cache results for 10 seconds
    
    def register_check(self, name: str, check_func: callable, critical: bool = True):
        """
        Register a health check
        
        Args:
            name: Check name
            check_func: Function that returns (bool, str) - (is_healthy, message)
            critical: Whether check is critical for overall health
        """
        self.checks[name] = {
            'func': check_func,
            'critical': critical
        }
    
    def check_health(self, use_cache: bool = True) -> Dict[str, Any]:
        """
        Run all health checks
        
        Args:
            use_cache: Whether to use cached results
        
        Returns:
            Health check results
        """
        now = time.time()
        
        # Return cached results if available
        if use_cache and self.last_check_time:
            if (now - self.last_check_time) < self.cache_ttl:
                return self.check_cache
        
        results = {
            'status': HealthStatus.HEALTHY.value,
            'timestamp': datetime.utcnow().isoformat(),
            'checks': {},
            'system': self._get_system_metrics()
        }
        
        overall_healthy = True
        has_degraded = False
        
        for name, check in self.checks.items():
            try:
                is_healthy, message = check['func']()
                
                results['checks'][name] = {
                    'status': 'pass' if is_healthy else 'fail',
                    'message': message,
                    'critical': check['critical']
                }
                
                if not is_healthy:
                    if check['critical']:
                        overall_healthy = False
                    else:
                        has_degraded = True
            
            except Exception as e:
                logger.error(f"Health check '{name}' failed with error: {e}")
                results['checks'][name] = {
                    'status': 'error',
                    'message': str(e),
                    'critical': check['critical']
                }
                
                if check['critical']:
                    overall_healthy = False
                else:
                    has_degraded = True
        
        # Determine overall status
        if not overall_healthy:
            results['status'] = HealthStatus.UNHEALTHY.value
        elif has_degraded:
            results['status'] = HealthStatus.DEGRADED.value
        
        # Cache results
        self.last_check_time = now
        self.check_cache = results
        
        return results
    
    def _get_system_metrics(self) -> Dict[str, Any]:
        """Get system resource metrics"""
        try:
            cpu_percent = psutil.cpu_percent(interval=0.1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            return {
                'cpu': {
                    'percent': cpu_percent,
                    'count': psutil.cpu_count()
                },
                'memory': {
                    'percent': memory.percent,
                    'used_mb': memory.used / (1024 * 1024),
                    'total_mb': memory.total / (1024 * 1024)
                },
                'disk': {
                    'percent': disk.percent,
                    'used_gb': disk.used / (1024 * 1024 * 1024),
                    'total_gb': disk.total / (1024 * 1024 * 1024)
                }
            }
        except Exception as e:
            logger.error(f"Error getting system metrics: {e}")
            return {}
    
    def is_healthy(self) -> bool:
        """Check if system is healthy"""
        results = self.check_health()
        return results['status'] == HealthStatus.HEALTHY.value
    
    def is_ready(self) -> bool:
        """Check if system is ready to serve requests"""
        # Check critical components only
        for name, check in self.checks.items():
            if check['critical']:
                try:
                    is_healthy, _ = check['func']()
                    if not is_healthy:
                        return False
                except:
                    return False
        return True


# Global health check instance
health_check = HealthCheck()


def check_database() -> tuple:
    """Check database connectivity"""
    try:
        from database import DatabaseManager
        
        db = DatabaseManager()
        # Try to execute a simple query
        with db.get_session() as session:
            session.execute("SELECT 1")
        
        return True, "Database connection healthy"
    except Exception as e:
        return False, f"Database connection failed: {str(e)}"


def check_redis() -> tuple:
    """Check Redis connectivity"""
    try:
        from caching.redis_client import get_redis_client
        
        redis_client = get_redis_client()
        redis_client.ping()
        
        return True, "Redis connection healthy"
    except Exception as e:
        return False, f"Redis connection failed: {str(e)}"


def check_openai() -> tuple:
    """Check OpenAI API connectivity"""
    try:
        import os
        
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            return False, "OpenAI API key not configured"
        
        # Don't make actual API call in health check to save costs
        # Just check if key is present
        return True, "OpenAI API key configured"
    except Exception as e:
        return False, f"OpenAI check failed: {str(e)}"


def check_disk_space() -> tuple:
    """Check available disk space"""
    try:
        disk = psutil.disk_usage('/')
        percent_used = disk.percent
        
        if percent_used > 90:
            return False, f"Disk space critical: {percent_used}% used"
        elif percent_used > 80:
            return True, f"Disk space warning: {percent_used}% used"
        else:
            return True, f"Disk space healthy: {percent_used}% used"
    except Exception as e:
        return False, f"Disk space check failed: {str(e)}"


def check_memory() -> tuple:
    """Check available memory"""
    try:
        memory = psutil.virtual_memory()
        percent_used = memory.percent
        
        if percent_used > 90:
            return False, f"Memory critical: {percent_used}% used"
        elif percent_used > 80:
            return True, f"Memory warning: {percent_used}% used"
        else:
            return True, f"Memory healthy: {percent_used}% used"
    except Exception as e:
        return False, f"Memory check failed: {str(e)}"


# Register default health checks
health_check.register_check("database", check_database, critical=True)
health_check.register_check("redis", check_redis, critical=False)
health_check.register_check("openai", check_openai, critical=True)
health_check.register_check("disk_space", check_disk_space, critical=False)
health_check.register_check("memory", check_memory, critical=False)


def get_readiness_probe() -> Dict[str, Any]:
    """Kubernetes readiness probe"""
    if health_check.is_ready():
        return {
            'status': 'ready',
            'timestamp': datetime.utcnow().isoformat()
        }
    else:
        return {
            'status': 'not_ready',
            'timestamp': datetime.utcnow().isoformat()
        }


def get_liveness_probe() -> Dict[str, Any]:
    """Kubernetes liveness probe"""
    # Simple liveness check - just return OK
    # If the process is running, it's alive
    return {
        'status': 'alive',
        'timestamp': datetime.utcnow().isoformat(),
        'uptime_seconds': time.time() - psutil.boot_time()
    }
