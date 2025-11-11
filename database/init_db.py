"""
Database Initialization Script

Initializes the database with tables and optional seed data.
"""
import sys
import argparse
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from database.database import init_database, reset_database, get_db_manager
from database.models import User, Document, Query, Feedback
from datetime import datetime
import bcrypt
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def create_default_user(db_manager):
    """Create a default admin user"""
    with db_manager.session_scope() as session:
        # Check if admin user exists
        admin = session.query(User).filter_by(username='admin').first()
        
        if not admin:
            # Create admin user
            password = 'admin123'  # Change this in production!
            password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            
            admin = User(
                username='admin',
                email='admin@ragenius.local',
                password_hash=password_hash,
                created_at=datetime.utcnow(),
                is_active=True
            )
            
            session.add(admin)
            session.commit()
            
            logger.info("Default admin user created (username: 'admin', password: 'admin123')")
            logger.warning("IMPORTANT: Change the admin password in production!")
        else:
            logger.info("Admin user already exists")


def create_test_users(db_manager, count: int = 3):
    """Create test users for development"""
    with db_manager.session_scope() as session:
        for i in range(1, count + 1):
            username = f'testuser{i}'
            
            # Check if user exists
            if session.query(User).filter_by(username=username).first():
                logger.info(f"User '{username}' already exists")
                continue
            
            password = f'test{i}23'
            password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            
            user = User(
                username=username,
                email=f'testuser{i}@example.com',
                password_hash=password_hash,
                created_at=datetime.utcnow(),
                is_active=True
            )
            
            session.add(user)
            logger.info(f"Created test user: {username} (password: test{i}23)")
        
        session.commit()


def show_database_stats(db_manager):
    """Display database statistics"""
    stats = db_manager.get_table_stats()
    
    print("\n" + "="*50)
    print("DATABASE STATISTICS")
    print("="*50)
    print(f"Users:           {stats.get('users', 0):>10}")
    print(f"Documents:       {stats.get('documents', 0):>10}")
    print(f"Document Chunks: {stats.get('document_chunks', 0):>10}")
    print(f"Queries:         {stats.get('queries', 0):>10}")
    print(f"Feedback:        {stats.get('feedback', 0):>10}")
    print("="*50 + "\n")


def migrate_file_based_users(db_manager):
    """Migrate users from file-based storage to database"""
    credentials_dir = Path('credentials')
    
    if not credentials_dir.exists():
        logger.info("No credentials directory found, skipping migration")
        return
    
    migrated_count = 0
    
    with db_manager.session_scope() as session:
        for user_file in credentials_dir.glob('*.json'):
            username = user_file.stem
            
            # Check if user already exists in database
            if session.query(User).filter_by(username=username).first():
                logger.info(f"User '{username}' already in database, skipping")
                continue
            
            try:
                import json
                with open(user_file, 'r') as f:
                    user_data = json.load(f)
                
                # Create user in database
                user = User(
                    username=username,
                    email=user_data.get('email'),
                    password_hash=user_data.get('password_hash'),
                    created_at=datetime.utcnow(),
                    is_active=True
                )
                
                session.add(user)
                migrated_count += 1
                logger.info(f"Migrated user: {username}")
            
            except Exception as e:
                logger.error(f"Error migrating user {username}: {e}")
        
        session.commit()
    
    logger.info(f"Migration completed: {migrated_count} users migrated")


def main():
    """Main initialization function"""
    parser = argparse.ArgumentParser(description='Initialize RAGenius database')
    parser.add_argument('--reset', action='store_true', help='Reset database (WARNING: deletes all data)')
    parser.add_argument('--database-url', type=str, help='Database URL (default: SQLite in data/ragenius.db)')
    parser.add_argument('--seed', action='store_true', help='Create seed data (admin user, test users)')
    parser.add_argument('--migrate', action='store_true', help='Migrate file-based users to database')
    parser.add_argument('--stats', action='store_true', help='Show database statistics')
    parser.add_argument('--echo', action='store_true', help='Echo SQL statements')
    
    args = parser.parse_args()
    
    try:
        if args.reset:
            confirm = input("⚠️  WARNING: This will DELETE ALL DATA. Type 'yes' to confirm: ")
            if confirm.lower() == 'yes':
                logger.warning("Resetting database...")
                reset_database(database_url=args.database_url)
                logger.info("Database reset completed")
            else:
                logger.info("Reset cancelled")
                return
        
        # Initialize database
        logger.info("Initializing database...")
        db_manager = init_database(database_url=args.database_url, echo=args.echo)
        logger.info("Database initialized successfully")
        
        # Create seed data
        if args.seed:
            logger.info("Creating seed data...")
            create_default_user(db_manager)
            create_test_users(db_manager)
            logger.info("Seed data created")
        
        # Migrate file-based users
        if args.migrate:
            logger.info("Migrating file-based users...")
            migrate_file_based_users(db_manager)
        
        # Show stats
        if args.stats or not any([args.reset, args.seed, args.migrate]):
            show_database_stats(db_manager)
        
        # Health check
        health = db_manager.health_check()
        if health['status'] == 'healthy':
            logger.info("✅ Database is healthy and ready to use!")
        else:
            logger.error(f"❌ Database health check failed: {health.get('error')}")
        
    except Exception as e:
        logger.error(f"Error during database initialization: {e}")
        raise


if __name__ == '__main__':
    main()
