"""
Database Connection Management

Handles database connections for SQLite (development) and PostgreSQL (production).
"""
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, scoped_session
from sqlalchemy.pool import StaticPool
from contextlib import contextmanager
import os
from pathlib import Path
from typing import Generator
import logging

from database.models import Base

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages database connections and sessions"""
    
    def __init__(self, database_url: str = None, echo: bool = False):
        """
        Initialize database manager
        
        Args:
            database_url: Database connection string. If None, uses environment variable or defaults to SQLite
            echo: If True, log all SQL statements
        """
        if database_url is None:
            database_url = os.getenv(
                'DATABASE_URL',
                f'sqlite:///{Path("data/ragenius.db").absolute()}'
            )
        
        self.database_url = database_url
        self.echo = echo
        self.engine = None
        self.SessionLocal = None
        self._initialize_engine()
    
    def _initialize_engine(self):
        """Initialize database engine with appropriate settings"""
        # Determine database type
        is_sqlite = self.database_url.startswith('sqlite')
        is_postgres = self.database_url.startswith('postgresql')
        
        # Engine configuration
        engine_kwargs = {
            'echo': self.echo,
        }
        
        if is_sqlite:
            # SQLite-specific configuration
            engine_kwargs['connect_args'] = {'check_same_thread': False}
            engine_kwargs['poolclass'] = StaticPool
            
            # Ensure data directory exists
            db_path = self.database_url.replace('sqlite:///', '')
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
            
            logger.info(f"Using SQLite database at: {db_path}")
        
        elif is_postgres:
            # PostgreSQL-specific configuration
            engine_kwargs['pool_size'] = 10
            engine_kwargs['max_overflow'] = 20
            engine_kwargs['pool_pre_ping'] = True  # Verify connections
            engine_kwargs['pool_recycle'] = 3600  # Recycle connections after 1 hour
            
            logger.info("Using PostgreSQL database")
        
        # Create engine
        self.engine = create_engine(self.database_url, **engine_kwargs)
        
        # Enable foreign key constraints for SQLite
        if is_sqlite:
            @event.listens_for(self.engine, "connect")
            def set_sqlite_pragma(dbapi_conn, connection_record):
                cursor = dbapi_conn.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.execute("PRAGMA journal_mode=WAL")  # Write-Ahead Logging for better concurrency
                cursor.close()
        
        # Create session factory
        self.SessionLocal = scoped_session(
            sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.engine
            )
        )
        
        logger.info("Database engine initialized successfully")
    
    def create_all_tables(self):
        """Create all tables defined in models"""
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("All database tables created successfully")
        except Exception as e:
            logger.error(f"Error creating tables: {e}")
            raise
    
    def drop_all_tables(self):
        """Drop all tables (use with caution!)"""
        try:
            Base.metadata.drop_all(bind=self.engine)
            logger.warning("All database tables dropped")
        except Exception as e:
            logger.error(f"Error dropping tables: {e}")
            raise
    
    def get_session(self):
        """
        Get a new database session
        
        Returns:
            SQLAlchemy session
        """
        return self.SessionLocal()
    
    @contextmanager
    def session_scope(self) -> Generator:
        """
        Provide a transactional scope for database operations
        
        Usage:
            with db_manager.session_scope() as session:
                user = session.query(User).first()
        
        Yields:
            SQLAlchemy session
        """
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            session.close()
    
    def close(self):
        """Close database connections"""
        if self.SessionLocal:
            self.SessionLocal.remove()
        if self.engine:
            self.engine.dispose()
        logger.info("Database connections closed")
    
    def get_table_stats(self):
        """Get statistics about database tables"""
        stats = {}
        
        with self.session_scope() as session:
            from database.models import User, Document, Query, Feedback, DocumentChunk
            
            stats['users'] = session.query(User).count()
            stats['documents'] = session.query(Document).count()
            stats['document_chunks'] = session.query(DocumentChunk).count()
            stats['queries'] = session.query(Query).count()
            stats['feedback'] = session.query(Feedback).count()
        
        return stats
    
    def health_check(self):
        """
        Check database health
        
        Returns:
            dict: Health status
        """
        try:
            from sqlalchemy import text
            
            with self.session_scope() as session:
                # Simple query to check connection
                session.execute(text("SELECT 1"))
            
            return {
                'status': 'healthy',
                'database_url': self.database_url.split('@')[-1] if '@' in self.database_url else 'sqlite',
                'tables': self.get_table_stats()
            }
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return {
                'status': 'unhealthy',
                'error': str(e)
            }


# Global database manager instance
_db_manager = None


def get_db_manager(database_url: str = None, echo: bool = False) -> DatabaseManager:
    """
    Get or create global database manager instance
    
    Args:
        database_url: Database connection string
        echo: If True, log SQL statements
    
    Returns:
        DatabaseManager instance
    """
    global _db_manager
    
    if _db_manager is None:
        _db_manager = DatabaseManager(database_url=database_url, echo=echo)
    
    return _db_manager


def get_db():
    """
    Dependency for FastAPI to get database session
    
    Yields:
        SQLAlchemy session
    """
    db_manager = get_db_manager()
    session = db_manager.get_session()
    try:
        yield session
    finally:
        session.close()


# Utility functions

def init_database(database_url: str = None, echo: bool = False):
    """
    Initialize database with all tables
    
    Args:
        database_url: Database connection string
        echo: If True, log SQL statements
    
    Returns:
        DatabaseManager instance
    """
    db_manager = get_db_manager(database_url=database_url, echo=echo)
    db_manager.create_all_tables()
    return db_manager


def reset_database(database_url: str = None):
    """
    Reset database (drop and recreate all tables)
    
    WARNING: This will delete all data!
    
    Args:
        database_url: Database connection string
    """
    db_manager = get_db_manager(database_url=database_url)
    db_manager.drop_all_tables()
    db_manager.create_all_tables()
    logger.warning("Database reset completed")


def get_session_context():
    """
    Get session context manager for use in application code
    
    Usage:
        with get_session_context() as session:
            user = session.query(User).first()
    """
    db_manager = get_db_manager()
    return db_manager.session_scope()
