"""
Performance Tracking Module for RAGenius

Tracks response times, memory usage, and system performance metrics.
"""
import time
import psutil
import functools
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, Callable
import sqlite3
import traceback
import os


class PerformanceTracker:
    """Track and record performance metrics"""
    
    def __init__(self, db_path: str = "monitoring/metrics.db"):
        """
        Initialize performance tracker
        
        Args:
            db_path: Path to SQLite database
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(exist_ok=True)
        self._init_database()
    
    def _init_database(self):
        """Initialize database tables"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS performance_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    operation_type TEXT NOT NULL,
                    operation_name TEXT NOT NULL,
                    duration_ms REAL NOT NULL,
                    memory_before_mb REAL,
                    memory_after_mb REAL,
                    memory_delta_mb REAL,
                    cpu_percent REAL,
                    success BOOLEAN DEFAULT TRUE,
                    error_message TEXT,
                    username TEXT,
                    metadata TEXT
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS system_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    cpu_percent REAL,
                    memory_percent REAL,
                    memory_used_mb REAL,
                    memory_available_mb REAL,
                    disk_usage_percent REAL,
                    active_connections INTEGER
                )
            """)
            
            # Create indices for faster queries
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_perf_timestamp 
                ON performance_metrics(timestamp)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_perf_operation 
                ON performance_metrics(operation_type, operation_name)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_sys_timestamp 
                ON system_metrics(timestamp)
            """)
            
            conn.commit()
    
    def get_memory_usage(self) -> float:
        """
        Get current memory usage in MB
        
        Returns:
            Memory usage in megabytes
        """
        process = psutil.Process(os.getpid())
        return process.memory_info().rss / (1024 * 1024)  # Convert to MB
    
    def get_cpu_usage(self) -> float:
        """
        Get current CPU usage percentage
        
        Returns:
            CPU usage percentage
        """
        return psutil.cpu_percent(interval=0.1)
    
    def record_metric(
        self,
        operation_type: str,
        operation_name: str,
        duration_ms: float,
        memory_before_mb: Optional[float] = None,
        memory_after_mb: Optional[float] = None,
        cpu_percent: Optional[float] = None,
        success: bool = True,
        error_message: Optional[str] = None,
        username: Optional[str] = None,
        metadata: Optional[str] = None
    ):
        """
        Record a performance metric
        
        Args:
            operation_type: Type of operation (e.g., 'document_processing', 'query')
            operation_name: Specific operation name
            duration_ms: Duration in milliseconds
            memory_before_mb: Memory usage before operation
            memory_after_mb: Memory usage after operation
            cpu_percent: CPU usage during operation
            success: Whether operation succeeded
            error_message: Error message if failed
            username: Username performing operation
            metadata: Additional metadata as JSON string
        """
        memory_delta = None
        if memory_before_mb is not None and memory_after_mb is not None:
            memory_delta = memory_after_mb - memory_before_mb
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO performance_metrics 
                (operation_type, operation_name, duration_ms, memory_before_mb, 
                 memory_after_mb, memory_delta_mb, cpu_percent, success, 
                 error_message, username, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                operation_type, operation_name, duration_ms, memory_before_mb,
                memory_after_mb, memory_delta, cpu_percent, success,
                error_message, username, metadata
            ))
            conn.commit()
    
    def record_system_metrics(self):
        """Record current system-wide metrics"""
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('.')
        
        # Count active network connections (simplified)
        try:
            connections = len(psutil.net_connections())
        except:
            connections = 0
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO system_metrics 
                (cpu_percent, memory_percent, memory_used_mb, memory_available_mb,
                 disk_usage_percent, active_connections)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                cpu_percent,
                memory.percent,
                memory.used / (1024 * 1024),  # MB
                memory.available / (1024 * 1024),  # MB
                disk.percent,
                connections
            ))
            conn.commit()
    
    def get_average_duration(
        self,
        operation_type: str,
        operation_name: Optional[str] = None,
        hours: int = 24
    ) -> float:
        """
        Get average duration for an operation
        
        Args:
            operation_type: Type of operation
            operation_name: Specific operation (optional)
            hours: Look back period in hours
            
        Returns:
            Average duration in milliseconds
        """
        with sqlite3.connect(self.db_path) as conn:
            if operation_name:
                result = conn.execute("""
                    SELECT AVG(duration_ms)
                    FROM performance_metrics
                    WHERE operation_type = ? 
                      AND operation_name = ?
                      AND timestamp > datetime('now', '-' || ? || ' hours')
                      AND success = TRUE
                """, (operation_type, operation_name, hours)).fetchone()
            else:
                result = conn.execute("""
                    SELECT AVG(duration_ms)
                    FROM performance_metrics
                    WHERE operation_type = ?
                      AND timestamp > datetime('now', '-' || ? || ' hours')
                      AND success = TRUE
                """, (operation_type, hours)).fetchone()
            
            return result[0] if result[0] else 0.0
    
    def get_error_rate(
        self,
        operation_type: Optional[str] = None,
        hours: int = 24
    ) -> float:
        """
        Get error rate percentage
        
        Args:
            operation_type: Filter by operation type (optional)
            hours: Look back period in hours
            
        Returns:
            Error rate as percentage (0-100)
        """
        with sqlite3.connect(self.db_path) as conn:
            if operation_type:
                total = conn.execute("""
                    SELECT COUNT(*)
                    FROM performance_metrics
                    WHERE operation_type = ?
                      AND timestamp > datetime('now', '-' || ? || ' hours')
                """, (operation_type, hours)).fetchone()[0]
                
                errors = conn.execute("""
                    SELECT COUNT(*)
                    FROM performance_metrics
                    WHERE operation_type = ?
                      AND success = FALSE
                      AND timestamp > datetime('now', '-' || ? || ' hours')
                """, (operation_type, hours)).fetchone()[0]
            else:
                total = conn.execute("""
                    SELECT COUNT(*)
                    FROM performance_metrics
                    WHERE timestamp > datetime('now', '-' || ? || ' hours')
                """, (hours,)).fetchone()[0]
                
                errors = conn.execute("""
                    SELECT COUNT(*)
                    FROM performance_metrics
                    WHERE success = FALSE
                      AND timestamp > datetime('now', '-' || ? || ' hours')
                """, (hours,)).fetchone()[0]
            
            if total == 0:
                return 0.0
            
            return (errors / total) * 100


def track_performance(
    operation_type: str,
    operation_name: Optional[str] = None,
    track_memory: bool = True,
    track_cpu: bool = True
):
    """
    Decorator to track performance metrics
    
    Args:
        operation_type: Type of operation
        operation_name: Specific operation name (defaults to function name)
        track_memory: Whether to track memory usage
        track_cpu: Whether to track CPU usage
        
    Example:
        @track_performance('query', 'answer_question')
        def answer_question(question: str):
            # Your code here
            pass
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            tracker = PerformanceTracker()
            
            # Get operation name
            op_name = operation_name or func.__name__
            
            # Track initial state
            start_time = time.time()
            memory_before = tracker.get_memory_usage() if track_memory else None
            cpu_before = tracker.get_cpu_usage() if track_cpu else None
            
            success = True
            error_msg = None
            result = None
            
            try:
                result = func(*args, **kwargs)
            except Exception as e:
                success = False
                error_msg = f"{type(e).__name__}: {str(e)}"
                raise
            finally:
                # Track final state
                end_time = time.time()
                duration_ms = (end_time - start_time) * 1000
                memory_after = tracker.get_memory_usage() if track_memory else None
                cpu_after = tracker.get_cpu_usage() if track_cpu else None
                
                # Get username from kwargs if available
                username = kwargs.get('username')
                
                # Record metric
                tracker.record_metric(
                    operation_type=operation_type,
                    operation_name=op_name,
                    duration_ms=duration_ms,
                    memory_before_mb=memory_before,
                    memory_after_mb=memory_after,
                    cpu_percent=cpu_after,
                    success=success,
                    error_message=error_msg,
                    username=username
                )
            
            return result
        
        return wrapper
    return decorator


# Singleton instance
_tracker_instance = None

def get_tracker() -> PerformanceTracker:
    """Get singleton tracker instance"""
    global _tracker_instance
    if _tracker_instance is None:
        _tracker_instance = PerformanceTracker()
    return _tracker_instance
