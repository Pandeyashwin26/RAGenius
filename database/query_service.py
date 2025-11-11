"""
Query Service

Business logic for query management and history.
"""
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import logging

from database.models import Query, Feedback, User
from database.database import get_session_context

logger = logging.getLogger(__name__)


class QueryService:
    """Service for managing queries and feedback"""
    
    @staticmethod
    def create_query(
        user_id: int,
        question: str,
        answer: str = None,
        response_time_ms: float = None,
        chunks_retrieved: int = None,
        top_k: int = None,
        model_used: str = None,
        input_tokens: int = None,
        output_tokens: int = None,
        cost_usd: float = None,
        retrieved_document_ids: List[int] = None,
        metadata: Dict[str, Any] = None,
        status: str = 'completed',
        error_message: str = None
    ) -> Query:
        """
        Create a new query record
        
        Args:
            user_id: User ID who asked the question
            question: The question asked
            answer: The generated answer
            response_time_ms: Response time in milliseconds
            chunks_retrieved: Number of chunks retrieved
            top_k: Top-K parameter used
            model_used: LLM model used
            input_tokens: Input tokens
            output_tokens: Output tokens
            cost_usd: Cost in USD
            retrieved_document_ids: List of document IDs used
            metadata: Additional metadata
            status: Query status (completed, failed)
            error_message: Error message if failed
        
        Returns:
            Query object
        """
        with get_session_context() as session:
            total_tokens = None
            if input_tokens and output_tokens:
                total_tokens = input_tokens + output_tokens
            
            query = Query(
                user_id=user_id,
                question=question,
                answer=answer,
                timestamp=datetime.utcnow(),
                response_time_ms=response_time_ms,
                chunks_retrieved=chunks_retrieved,
                top_k=top_k,
                model_used=model_used,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens,
                cost_usd=cost_usd,
                retrieved_document_ids=retrieved_document_ids,
                metadata=metadata,
                status=status,
                error_message=error_message
            )
            
            session.add(query)
            session.commit()
            session.refresh(query)
            
            logger.info(f"Created query {query.id} for user {user_id}")
            return query
    
    @staticmethod
    def get_query_by_id(query_id: int) -> Optional[Query]:
        """Get query by ID"""
        with get_session_context() as session:
            return session.query(Query).filter_by(id=query_id).first()
    
    @staticmethod
    def get_user_queries(
        user_id: int,
        limit: int = 50,
        offset: int = 0,
        status: str = None
    ) -> List[Query]:
        """
        Get queries for a user
        
        Args:
            user_id: User ID
            limit: Maximum number of queries to return
            offset: Offset for pagination
            status: Filter by status (optional)
        
        Returns:
            List of Query objects
        """
        with get_session_context() as session:
            query = session.query(Query).filter_by(user_id=user_id)
            
            if status:
                query = query.filter_by(status=status)
            
            return query.order_by(Query.timestamp.desc())\
                .limit(limit)\
                .offset(offset)\
                .all()
    
    @staticmethod
    def get_recent_queries(user_id: int, hours: int = 24) -> List[Query]:
        """
        Get recent queries for a user
        
        Args:
            user_id: User ID
            hours: Number of hours to look back
        
        Returns:
            List of Query objects
        """
        with get_session_context() as session:
            cutoff_time = datetime.utcnow() - timedelta(hours=hours)
            
            return session.query(Query)\
                .filter(Query.user_id == user_id)\
                .filter(Query.timestamp >= cutoff_time)\
                .order_by(Query.timestamp.desc())\
                .all()
    
    @staticmethod
    def search_queries(user_id: int, search_term: str, limit: int = 20) -> List[Query]:
        """
        Search queries by question text
        
        Args:
            user_id: User ID
            search_term: Search term
            limit: Maximum results
        
        Returns:
            List of Query objects
        """
        with get_session_context() as session:
            return session.query(Query)\
                .filter(Query.user_id == user_id)\
                .filter(Query.question.ilike(f'%{search_term}%'))\
                .order_by(Query.timestamp.desc())\
                .limit(limit)\
                .all()
    
    @staticmethod
    def add_feedback(
        query_id: int,
        rating: int = None,
        helpful: bool = None,
        comments: str = None,
        metadata: Dict[str, Any] = None
    ) -> Feedback:
        """
        Add feedback to a query
        
        Args:
            query_id: Query ID
            rating: Rating (1-5)
            helpful: Thumbs up/down
            comments: User comments
            metadata: Additional metadata
        
        Returns:
            Feedback object
        """
        with get_session_context() as session:
            # Check if feedback already exists
            existing_feedback = session.query(Feedback).filter_by(query_id=query_id).first()
            
            if existing_feedback:
                # Update existing feedback
                if rating is not None:
                    existing_feedback.rating = rating
                if helpful is not None:
                    existing_feedback.helpful = helpful
                if comments is not None:
                    existing_feedback.comments = comments
                if metadata is not None:
                    existing_feedback.metadata = metadata
                
                session.commit()
                logger.info(f"Updated feedback for query {query_id}")
                return existing_feedback
            
            else:
                # Create new feedback
                feedback = Feedback(
                    query_id=query_id,
                    rating=rating,
                    helpful=helpful,
                    comments=comments,
                    metadata=metadata,
                    created_at=datetime.utcnow()
                )
                
                session.add(feedback)
                session.commit()
                session.refresh(feedback)
                
                logger.info(f"Created feedback for query {query_id}")
                return feedback
    
    @staticmethod
    def get_query_feedback(query_id: int) -> Optional[Feedback]:
        """Get feedback for a query"""
        with get_session_context() as session:
            return session.query(Feedback).filter_by(query_id=query_id).first()
    
    @staticmethod
    def get_query_stats(user_id: int = None, days: int = 30) -> Dict[str, Any]:
        """
        Get query statistics
        
        Args:
            user_id: Filter by user (optional)
            days: Number of days to analyze
        
        Returns:
            Dictionary with statistics
        """
        with get_session_context() as session:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            query = session.query(Query).filter(Query.timestamp >= cutoff_date)
            
            if user_id:
                query = query.filter_by(user_id=user_id)
            
            queries = query.all()
            
            total_queries = len(queries)
            successful = sum(1 for q in queries if q.status == 'completed')
            failed = sum(1 for q in queries if q.status == 'failed')
            
            # Average metrics
            response_times = [q.response_time_ms for q in queries if q.response_time_ms]
            avg_response_time = sum(response_times) / len(response_times) if response_times else 0
            
            total_cost = sum(q.cost_usd for q in queries if q.cost_usd)
            total_tokens = sum(q.total_tokens for q in queries if q.total_tokens)
            
            # Feedback stats
            feedback_query = session.query(Feedback)\
                .join(Query)\
                .filter(Query.timestamp >= cutoff_date)
            
            if user_id:
                feedback_query = feedback_query.filter(Query.user_id == user_id)
            
            feedbacks = feedback_query.all()
            
            ratings = [f.rating for f in feedbacks if f.rating]
            avg_rating = sum(ratings) / len(ratings) if ratings else 0
            
            helpful_count = sum(1 for f in feedbacks if f.helpful)
            unhelpful_count = sum(1 for f in feedbacks if f.helpful is False)
            
            return {
                'total_queries': total_queries,
                'successful': successful,
                'failed': failed,
                'avg_response_time_ms': round(avg_response_time, 2),
                'total_cost_usd': round(total_cost, 4),
                'total_tokens': total_tokens,
                'feedback_count': len(feedbacks),
                'avg_rating': round(avg_rating, 2),
                'helpful_count': helpful_count,
                'unhelpful_count': unhelpful_count
            }
    
    @staticmethod
    def get_popular_questions(user_id: int = None, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get most frequently asked questions
        
        Args:
            user_id: Filter by user (optional)
            limit: Maximum results
        
        Returns:
            List of dictionaries with question and count
        """
        with get_session_context() as session:
            from sqlalchemy import func
            
            query = session.query(
                Query.question,
                func.count(Query.id).label('count')
            )
            
            if user_id:
                query = query.filter_by(user_id=user_id)
            
            results = query.group_by(Query.question)\
                .order_by(func.count(Query.id).desc())\
                .limit(limit)\
                .all()
            
            return [{'question': q, 'count': c} for q, c in results]
    
    @staticmethod
    def delete_query(query_id: int) -> bool:
        """
        Delete a query and its feedback
        
        Args:
            query_id: Query ID
        
        Returns:
            True if deleted, False if not found
        """
        with get_session_context() as session:
            query = session.query(Query).filter_by(id=query_id).first()
            
            if query:
                session.delete(query)
                session.commit()
                logger.info(f"Deleted query {query_id}")
                return True
            
            return False
