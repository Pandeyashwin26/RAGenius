"""
Feedback Widget

User feedback collection component for Streamlit.
"""
import streamlit as st
from datetime import datetime
from typing import Optional
import logging

logger = logging.getLogger(__name__)


def show_feedback_widget(query_id: int, db_manager, user_id: int):
    """
    Display feedback widget for a query
    
    Args:
        query_id: Query ID
        db_manager: Database manager instance
        user_id: User ID
    """
    # Check if feedback already exists
    existing_feedback = get_existing_feedback(query_id, db_manager)
    
    if existing_feedback:
        st.success("✅ Thank you for your feedback!")
        
        if st.button("Update Feedback", key=f"update_fb_{query_id}"):
            existing_feedback = None  # Allow update
    
    if not existing_feedback:
        st.write("**Was this answer helpful?**")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("👍 Yes", key=f"thumbs_up_{query_id}", use_container_width=True):
                submit_simple_feedback(query_id, db_manager, user_id, helpful=True)
                st.rerun()
        
        with col2:
            if st.button("👎 No", key=f"thumbs_down_{query_id}", use_container_width=True):
                submit_simple_feedback(query_id, db_manager, user_id, helpful=False)
                st.rerun()
        
        # Detailed feedback form
        with st.expander("Provide detailed feedback"):
            show_detailed_feedback_form(query_id, db_manager, user_id)


def show_detailed_feedback_form(query_id: int, db_manager, user_id: int):
    """
    Show detailed feedback form
    
    Args:
        query_id: Query ID
        db_manager: Database manager instance
        user_id: User ID
    """
    # Rating
    rating = st.slider(
        "Rate this answer (1-5 stars)",
        min_value=1,
        max_value=5,
        value=3,
        key=f"rating_{query_id}"
    )
    
    # Helpful toggle
    helpful = st.radio(
        "Was this answer helpful?",
        options=["Yes", "No"],
        key=f"helpful_{query_id}"
    ) == "Yes"
    
    # Comment
    comment = st.text_area(
        "Additional comments (optional)",
        placeholder="What could be improved?",
        key=f"comment_{query_id}"
    )
    
    # Categories
    categories = st.multiselect(
        "Issue categories (if applicable)",
        ["Incorrect information", "Incomplete answer", "Irrelevant sources", 
         "Too slow", "Other"],
        key=f"categories_{query_id}"
    )
    
    if st.button("Submit Feedback", key=f"submit_detailed_{query_id}"):
        submit_detailed_feedback(
            query_id, db_manager, user_id,
            rating=rating,
            helpful=helpful,
            comment=comment,
            categories=categories
        )
        st.success("Thank you for your detailed feedback!")
        st.rerun()


def submit_simple_feedback(query_id: int, db_manager, user_id: int, helpful: bool):
    """
    Submit simple thumbs up/down feedback
    
    Args:
        query_id: Query ID
        db_manager: Database manager instance
        user_id: User ID
        helpful: Whether answer was helpful
    """
    try:
        with db_manager.get_session() as session:
            from database.models import Feedback
            
            # Check if feedback already exists
            existing = session.query(Feedback).filter(
                Feedback.query_id == query_id
            ).first()
            
            if existing:
                # Update existing feedback
                existing.helpful = helpful
                existing.user_id = user_id
            else:
                # Create new feedback
                feedback = Feedback(
                    query_id=query_id,
                    user_id=user_id,
                    helpful=helpful,
                    rating=5 if helpful else 2  # Default rating based on helpfulness
                )
                session.add(feedback)
            
            session.commit()
            logger.info(f"Feedback submitted for query {query_id}: {'helpful' if helpful else 'not helpful'}")
    
    except Exception as e:
        logger.error(f"Error submitting feedback: {e}")
        st.error("Failed to submit feedback. Please try again.")


def submit_detailed_feedback(query_id: int, db_manager, user_id: int,
                            rating: int, helpful: bool,
                            comment: Optional[str] = None,
                            categories: Optional[list] = None):
    """
    Submit detailed feedback
    
    Args:
        query_id: Query ID
        db_manager: Database manager instance
        user_id: User ID
        rating: Rating (1-5)
        helpful: Whether answer was helpful
        comment: Optional comment
        categories: Optional issue categories
    """
    try:
        with db_manager.get_session() as session:
            from database.models import Feedback
            
            # Check if feedback already exists
            existing = session.query(Feedback).filter(
                Feedback.query_id == query_id
            ).first()
            
            metadata = {
                'categories': categories or [],
                'timestamp': datetime.now().isoformat()
            }
            
            if existing:
                # Update existing feedback
                existing.rating = rating
                existing.helpful = helpful
                existing.comment = comment
                existing.user_id = user_id
                existing.extra_metadata = metadata
            else:
                # Create new feedback
                feedback = Feedback(
                    query_id=query_id,
                    user_id=user_id,
                    rating=rating,
                    helpful=helpful,
                    comment=comment,
                    extra_metadata=metadata
                )
                session.add(feedback)
            
            session.commit()
            logger.info(f"Detailed feedback submitted for query {query_id}")
    
    except Exception as e:
        logger.error(f"Error submitting detailed feedback: {e}")
        st.error("Failed to submit feedback. Please try again.")


def get_existing_feedback(query_id: int, db_manager) -> Optional[dict]:
    """
    Get existing feedback for a query
    
    Args:
        query_id: Query ID
        db_manager: Database manager instance
    
    Returns:
        Feedback data or None
    """
    try:
        with db_manager.get_session() as session:
            from database.models import Feedback
            
            feedback = session.query(Feedback).filter(
                Feedback.query_id == query_id
            ).first()
            
            if feedback:
                return {
                    'id': feedback.id,
                    'rating': feedback.rating,
                    'helpful': feedback.helpful,
                    'comment': feedback.comment,
                    'created_at': feedback.created_at
                }
            
            return None
    
    except Exception as e:
        logger.error(f"Error getting feedback: {e}")
        return None


def show_feedback_summary(db_manager, days: int = 30):
    """
    Show feedback summary statistics
    
    Args:
        db_manager: Database manager instance
        days: Number of days to look back
    """
    from datetime import timedelta
    
    start_date = datetime.now() - timedelta(days=days)
    
    try:
        with db_manager.get_session() as session:
            from database.models import Feedback
            from sqlalchemy import func
            
            # Total feedback
            total = session.query(func.count(Feedback.id)).filter(
                Feedback.created_at >= start_date
            ).scalar() or 0
            
            # Helpful count
            helpful_count = session.query(func.count(Feedback.id)).filter(
                Feedback.created_at >= start_date,
                Feedback.helpful == True
            ).scalar() or 0
            
            # Average rating
            avg_rating = session.query(func.avg(Feedback.rating)).filter(
                Feedback.created_at >= start_date,
                Feedback.rating.isnot(None)
            ).scalar()
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Total Feedback", total)
            
            with col2:
                if total > 0:
                    helpful_rate = (helpful_count / total) * 100
                    st.metric("Helpful Rate", f"{helpful_rate:.1f}%")
                else:
                    st.metric("Helpful Rate", "N/A")
            
            with col3:
                if avg_rating:
                    st.metric("Avg Rating", f"{avg_rating:.1f}/5 ⭐")
                else:
                    st.metric("Avg Rating", "N/A")
    
    except Exception as e:
        logger.error(f"Error showing feedback summary: {e}")
        st.error("Failed to load feedback summary")


def export_feedback_csv(db_manager, filepath: str, days: int = 30):
    """
    Export feedback to CSV
    
    Args:
        db_manager: Database manager instance
        filepath: Output file path
        days: Number of days to export
    """
    from datetime import timedelta
    import csv
    
    start_date = datetime.now() - timedelta(days=days)
    
    try:
        with db_manager.get_session() as session:
            from database.models import Feedback, Query, User
            
            feedback_items = session.query(Feedback).join(Query).join(User).filter(
                Feedback.created_at >= start_date
            ).all()
            
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                
                # Header
                writer.writerow([
                    'Feedback ID', 'Query ID', 'User', 'Rating', 'Helpful',
                    'Comment', 'Created At'
                ])
                
                # Data
                for fb in feedback_items:
                    writer.writerow([
                        fb.id,
                        fb.query_id,
                        fb.user.username,
                        fb.rating,
                        'Yes' if fb.helpful else 'No',
                        fb.comment or '',
                        fb.created_at.isoformat()
                    ])
            
            logger.info(f"Feedback exported to {filepath}")
            return True
    
    except Exception as e:
        logger.error(f"Error exporting feedback: {e}")
        return False
