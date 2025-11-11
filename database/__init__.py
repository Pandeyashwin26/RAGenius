"""
Database Package

Provides database models and connection management for RAGenius.
"""
from database.models import (
    Base,
    User,
    Document,
    DocumentChunk,
    Query,
    Feedback,
    APIKey,
    Session,
    AuditLog
)
from database.database import (
    DatabaseManager,
    get_db_manager,
    get_db,
    init_database,
    reset_database,
    get_session_context
)

__all__ = [
    # Models
    'Base',
    'User',
    'Document',
    'DocumentChunk',
    'Query',
    'Feedback',
    'APIKey',
    'Session',
    'AuditLog',
    
    # Database management
    'DatabaseManager',
    'get_db_manager',
    'get_db',
    'init_database',
    'reset_database',
    'get_session_context'
]
