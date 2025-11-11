"""
Database Migration: Add user_id to Feedback

Migration to add user_id column to feedback table.
"""
from alembic import op
import sqlalchemy as sa
from datetime import datetime


# revision identifiers
revision = '002_add_user_to_feedback'
down_revision = '001_initial'
branch_labels = None
depends_on = None


def upgrade():
    """Add user_id to feedback table"""
    
    # Add user_id column (nullable first to allow existing data)
    op.add_column('feedback', sa.Column('user_id', sa.Integer(), nullable=True))
    
    # Add foreign key constraint
    op.create_foreign_key(
        'fk_feedback_user_id',
        'feedback', 'users',
        ['user_id'], ['id'],
        ondelete='CASCADE'
    )
    
    # Add index
    op.create_index('ix_feedback_user_id', 'feedback', ['user_id'])
    
    # Migrate existing data (set user_id from query)
    op.execute("""
        UPDATE feedback
        SET user_id = (
            SELECT user_id FROM queries WHERE queries.id = feedback.query_id
        )
        WHERE user_id IS NULL
    """)
    
    # Make user_id non-nullable
    op.alter_column('feedback', 'user_id', nullable=False)
    
    # Rename 'comments' to 'comment' for consistency
    op.alter_column('feedback', 'comments', new_column_name='comment')


def downgrade():
    """Remove user_id from feedback table"""
    
    # Rename 'comment' back to 'comments'
    op.alter_column('feedback', 'comment', new_column_name='comments')
    
    # Drop index
    op.drop_index('ix_feedback_user_id', 'feedback')
    
    # Drop foreign key
    op.drop_constraint('fk_feedback_user_id', 'feedback', type_='foreignkey')
    
    # Drop column
    op.drop_column('feedback', 'user_id')
