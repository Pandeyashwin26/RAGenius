"""
Metrics Collection Module (LEGACY - DEPRECATED)

⚠️ WARNING: This module is deprecated and maintained only for backwards compatibility.

For new code, use:
- `monitoring.metrics` for Prometheus metrics (production monitoring)
- `analytics.metrics` for user/query analytics (business intelligence)

Collects user analytics, query patterns, and usage statistics.
"""
import warnings
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List
import json

# Show deprecation warning
warnings.warn(
    "monitoring.metrics_collector is deprecated. "
    "Use 'monitoring.metrics' for Prometheus metrics or 'analytics.metrics' for analytics.",
    DeprecationWarning,
    stacklevel=2
)


class MetricsCollector:
    """Collect and analyze user metrics and query patterns"""
    
    def __init__(self, db_path: str = "monitoring/metrics.db"):
        """
        Initialize metrics collector
        
        Args:
            db_path: Path to SQLite database
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(exist_ok=True)
        self._init_database()
    
    def _init_database(self):
        """Initialize database tables"""
        with sqlite3.connect(self.db_path) as conn:
            # User analytics
            conn.execute("""
                CREATE TABLE IF NOT EXISTS user_analytics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    username TEXT NOT NULL,
                    action TEXT NOT NULL,
                    details TEXT,
                    session_id TEXT,
                    ip_address TEXT
                )
            """)
            
            # Query patterns
            conn.execute("""
                CREATE TABLE IF NOT EXISTS query_patterns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    username TEXT,
                    question TEXT NOT NULL,
                    question_length INTEGER,
                    answer_length INTEGER,
                    chunks_retrieved INTEGER,
                    top_k INTEGER,
                    response_time_ms REAL,
                    tokens_used INTEGER,
                    cost_usd REAL,
                    satisfaction_rating INTEGER,
                    feedback TEXT
                )
            """)
            
            # Document statistics
            conn.execute("""
                CREATE TABLE IF NOT EXISTS document_stats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    username TEXT,
                    document_id TEXT,
                    filename TEXT,
                    file_size_mb REAL,
                    file_type TEXT,
                    chunks_created INTEGER,
                    processing_time_ms REAL,
                    embedding_time_ms REAL,
                    total_tokens INTEGER,
                    embedding_cost_usd REAL
                )
            """)
            
            # API call tracking
            conn.execute("""
                CREATE TABLE IF NOT EXISTS api_calls (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    provider TEXT NOT NULL,
                    model TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    tokens_used INTEGER,
                    cost_usd REAL,
                    success BOOLEAN DEFAULT TRUE,
                    error_message TEXT,
                    username TEXT
                )
            """)
            
            # Error tracking
            conn.execute("""
                CREATE TABLE IF NOT EXISTS error_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    error_type TEXT NOT NULL,
                    error_message TEXT NOT NULL,
                    stack_trace TEXT,
                    username TEXT,
                    operation TEXT,
                    severity TEXT DEFAULT 'ERROR'
                )
            """)
            
            # Create indices
            conn.execute("CREATE INDEX IF NOT EXISTS idx_user_analytics_timestamp ON user_analytics(timestamp)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_user_analytics_username ON user_analytics(username)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_query_patterns_timestamp ON query_patterns(timestamp)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_query_patterns_username ON query_patterns(username)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_document_stats_timestamp ON document_stats(timestamp)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_api_calls_timestamp ON api_calls(timestamp)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_error_log_timestamp ON error_log(timestamp)")
            
            conn.commit()
    
    def record_user_action(
        self,
        username: str,
        action: str,
        details: Optional[Dict[str, Any]] = None,
        session_id: Optional[str] = None,
        ip_address: Optional[str] = None
    ):
        """
        Record user action
        
        Args:
            username: Username performing action
            action: Action type (e.g., 'login', 'upload', 'query')
            details: Additional details as dictionary
            session_id: Session identifier
            ip_address: User IP address
        """
        details_json = json.dumps(details) if details else None
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO user_analytics 
                (username, action, details, session_id, ip_address)
                VALUES (?, ?, ?, ?, ?)
            """, (username, action, details_json, session_id, ip_address))
            conn.commit()
    
    def record_query(
        self,
        question: str,
        username: Optional[str] = None,
        answer_length: Optional[int] = None,
        chunks_retrieved: Optional[int] = None,
        top_k: Optional[int] = None,
        response_time_ms: Optional[float] = None,
        tokens_used: Optional[int] = None,
        cost_usd: Optional[float] = None
    ):
        """
        Record query pattern
        
        Args:
            question: User's question
            username: Username
            answer_length: Length of answer in characters
            chunks_retrieved: Number of chunks retrieved
            top_k: Top-K parameter used
            response_time_ms: Response time in milliseconds
            tokens_used: Total tokens used
            cost_usd: Cost in USD
        """
        question_length = len(question)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO query_patterns 
                (username, question, question_length, answer_length, 
                 chunks_retrieved, top_k, response_time_ms, tokens_used, cost_usd)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (username, question, question_length, answer_length,
                  chunks_retrieved, top_k, response_time_ms, tokens_used, cost_usd))
            conn.commit()
    
    def record_document_upload(
        self,
        filename: str,
        username: Optional[str] = None,
        document_id: Optional[str] = None,
        file_size_mb: Optional[float] = None,
        file_type: Optional[str] = None,
        chunks_created: Optional[int] = None,
        processing_time_ms: Optional[float] = None,
        embedding_time_ms: Optional[float] = None,
        total_tokens: Optional[int] = None,
        embedding_cost_usd: Optional[float] = None
    ):
        """
        Record document upload statistics
        
        Args:
            filename: Name of uploaded file
            username: Username
            document_id: Unique document ID
            file_size_mb: File size in megabytes
            file_type: File type (PDF, DOCX, etc.)
            chunks_created: Number of chunks created
            processing_time_ms: Processing time in milliseconds
            embedding_time_ms: Embedding generation time
            total_tokens: Total tokens in document
            embedding_cost_usd: Cost for embeddings
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO document_stats 
                (username, document_id, filename, file_size_mb, file_type,
                 chunks_created, processing_time_ms, embedding_time_ms,
                 total_tokens, embedding_cost_usd)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (username, document_id, filename, file_size_mb, file_type,
                  chunks_created, processing_time_ms, embedding_time_ms,
                  total_tokens, embedding_cost_usd))
            conn.commit()
    
    def record_api_call(
        self,
        provider: str,
        model: str,
        operation: str,
        tokens_used: Optional[int] = None,
        cost_usd: Optional[float] = None,
        success: bool = True,
        error_message: Optional[str] = None,
        username: Optional[str] = None
    ):
        """
        Record API call
        
        Args:
            provider: API provider (openai, openrouter, ollama)
            model: Model name
            operation: Operation type (embedding, completion)
            tokens_used: Tokens consumed
            cost_usd: Cost in USD
            success: Whether call succeeded
            error_message: Error message if failed
            username: Username
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO api_calls 
                (provider, model, operation, tokens_used, cost_usd,
                 success, error_message, username)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (provider, model, operation, tokens_used, cost_usd,
                  success, error_message, username))
            conn.commit()
    
    def record_error(
        self,
        error_type: str,
        error_message: str,
        stack_trace: Optional[str] = None,
        username: Optional[str] = None,
        operation: Optional[str] = None,
        severity: str = 'ERROR'
    ):
        """
        Record error
        
        Args:
            error_type: Type of error
            error_message: Error message
            stack_trace: Full stack trace
            username: Username
            operation: Operation being performed
            severity: ERROR, WARNING, CRITICAL
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO error_log 
                (error_type, error_message, stack_trace, username, operation, severity)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (error_type, error_message, stack_trace, username, operation, severity))
            conn.commit()
    
    def get_most_common_queries(self, limit: int = 10, hours: int = 24) -> List[Dict[str, Any]]:
        """
        Get most common queries
        
        Args:
            limit: Number of results to return
            hours: Look back period in hours
            
        Returns:
            List of common queries with counts
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT 
                    question,
                    COUNT(*) as count,
                    AVG(response_time_ms) as avg_response_time,
                    AVG(tokens_used) as avg_tokens
                FROM query_patterns
                WHERE timestamp > datetime('now', '-' || ? || ' hours')
                GROUP BY LOWER(question)
                ORDER BY count DESC
                LIMIT ?
            """, (hours, limit))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def get_total_cost(self, hours: int = 24, username: Optional[str] = None) -> float:
        """
        Get total API cost
        
        Args:
            hours: Look back period in hours
            username: Filter by username (optional)
            
        Returns:
            Total cost in USD
        """
        with sqlite3.connect(self.db_path) as conn:
            if username:
                result = conn.execute("""
                    SELECT COALESCE(SUM(cost_usd), 0) as total
                    FROM api_calls
                    WHERE timestamp > datetime('now', '-' || ? || ' hours')
                      AND username = ?
                """, (hours, username)).fetchone()
            else:
                result = conn.execute("""
                    SELECT COALESCE(SUM(cost_usd), 0) as total
                    FROM api_calls
                    WHERE timestamp > datetime('now', '-' || ? || ' hours')
                """, (hours,)).fetchone()
            
            return result[0]
    
    def get_user_statistics(self, username: str, hours: int = 24) -> Dict[str, Any]:
        """
        Get statistics for a specific user
        
        Args:
            username: Username
            hours: Look back period in hours
            
        Returns:
            Dictionary with user statistics
        """
        with sqlite3.connect(self.db_path) as conn:
            # Query count
            query_count = conn.execute("""
                SELECT COUNT(*) FROM query_patterns
                WHERE username = ? 
                  AND timestamp > datetime('now', '-' || ? || ' hours')
            """, (username, hours)).fetchone()[0]
            
            # Document count
            doc_count = conn.execute("""
                SELECT COUNT(*) FROM document_stats
                WHERE username = ?
                  AND timestamp > datetime('now', '-' || ? || ' hours')
            """, (username, hours)).fetchone()[0]
            
            # Total cost
            total_cost = self.get_total_cost(hours=hours, username=username)
            
            # Average response time
            avg_response = conn.execute("""
                SELECT AVG(response_time_ms) FROM query_patterns
                WHERE username = ?
                  AND timestamp > datetime('now', '-' || ? || ' hours')
            """, (username, hours)).fetchone()[0] or 0
            
            return {
                'username': username,
                'query_count': query_count,
                'document_count': doc_count,
                'total_cost_usd': round(total_cost, 4),
                'avg_response_time_ms': round(avg_response, 2)
            }


# Singleton instance
_collector_instance = None

def get_collector() -> MetricsCollector:
    """Get singleton collector instance"""
    global _collector_instance
    if _collector_instance is None:
        _collector_instance = MetricsCollector()
    return _collector_instance
