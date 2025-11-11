"""
Metrics Collection

Collect and aggregate analytics data.
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from collections import defaultdict
import json

logger = logging.getLogger(__name__)


class UserMetrics:
    """Track user engagement metrics"""
    
    def __init__(self, db_manager):
        self.db = db_manager
    
    def get_daily_active_users(self, date: Optional[datetime] = None) -> int:
        """
        Get count of users active on a specific date
        
        Args:
            date: Date to check (default: today)
        
        Returns:
            Number of active users
        """
        if date is None:
            date = datetime.now()
        
        start_date = date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = start_date + timedelta(days=1)
        
        with self.db.get_session() as session:
            from database.models import Query
            from sqlalchemy import func, distinct
            
            count = session.query(
                func.count(distinct(Query.user_id))
            ).filter(
                Query.created_at >= start_date,
                Query.created_at < end_date
            ).scalar()
            
            return count or 0
    
    def get_monthly_active_users(self, year: int, month: int) -> int:
        """
        Get count of users active in a specific month
        
        Args:
            year: Year
            month: Month (1-12)
        
        Returns:
            Number of active users
        """
        from calendar import monthrange
        
        start_date = datetime(year, month, 1)
        last_day = monthrange(year, month)[1]
        end_date = datetime(year, month, last_day, 23, 59, 59)
        
        with self.db.get_session() as session:
            from database.models import Query
            from sqlalchemy import func, distinct
            
            count = session.query(
                func.count(distinct(Query.user_id))
            ).filter(
                Query.created_at >= start_date,
                Query.created_at <= end_date
            ).scalar()
            
            return count or 0
    
    def get_user_retention(self, cohort_date: datetime) -> Dict[str, float]:
        """
        Calculate user retention for a cohort
        
        Args:
            cohort_date: Start date for cohort
        
        Returns:
            Retention rates by week
        """
        with self.db.get_session() as session:
            from database.models import User, Query
            from sqlalchemy import func
            
            # Get cohort users (signed up in this period)
            cohort_start = cohort_date.replace(hour=0, minute=0, second=0)
            cohort_end = cohort_start + timedelta(days=7)
            
            cohort_users = session.query(User.id).filter(
                User.created_at >= cohort_start,
                User.created_at < cohort_end
            ).all()
            
            cohort_user_ids = [u.id for u in cohort_users]
            total_cohort = len(cohort_user_ids)
            
            if total_cohort == 0:
                return {}
            
            # Calculate retention for each week
            retention = {}
            for week in range(1, 13):  # 12 weeks
                week_start = cohort_end + timedelta(weeks=week-1)
                week_end = week_start + timedelta(weeks=1)
                
                active_count = session.query(
                    func.count(func.distinct(Query.user_id))
                ).filter(
                    Query.user_id.in_(cohort_user_ids),
                    Query.created_at >= week_start,
                    Query.created_at < week_end
                ).scalar() or 0
                
                retention[f'week_{week}'] = (active_count / total_cohort) * 100
            
            return retention
    
    def get_average_session_duration(self, user_id: Optional[int] = None, 
                                    days: int = 30) -> float:
        """
        Calculate average session duration
        
        Args:
            user_id: Specific user (None for all users)
            days: Number of days to look back
        
        Returns:
            Average session duration in minutes
        """
        start_date = datetime.now() - timedelta(days=days)
        
        with self.db.get_session() as session:
            from database.models import Session
            from sqlalchemy import func
            
            query = session.query(
                func.avg(
                    func.extract('epoch', Session.last_activity - Session.created_at) / 60
                )
            ).filter(
                Session.created_at >= start_date,
                Session.last_activity.isnot(None)
            )
            
            if user_id:
                query = query.filter(Session.user_id == user_id)
            
            avg_duration = query.scalar()
            return float(avg_duration) if avg_duration else 0.0
    
    def get_user_engagement_score(self, user_id: int) -> Dict[str, Any]:
        """
        Calculate comprehensive engagement score for a user
        
        Args:
            user_id: User ID
        
        Returns:
            Engagement metrics
        """
        with self.db.get_session() as session:
            from database.models import User, Query, Document, Feedback
            from sqlalchemy import func
            
            user = session.query(User).filter(User.id == user_id).first()
            if not user:
                return {}
            
            # Query activity
            query_count = session.query(func.count(Query.id)).filter(
                Query.user_id == user_id
            ).scalar() or 0
            
            # Document activity
            doc_count = session.query(func.count(Document.id)).filter(
                Document.user_id == user_id
            ).scalar() or 0
            
            # Feedback provided
            feedback_count = session.query(func.count(Feedback.id)).filter(
                Feedback.user_id == user_id
            ).scalar() or 0
            
            # Last activity
            last_query = session.query(Query).filter(
                Query.user_id == user_id
            ).order_by(Query.created_at.desc()).first()
            
            days_since_last_activity = None
            if last_query:
                days_since_last_activity = (datetime.now() - last_query.created_at).days
            
            # Calculate engagement score (0-100)
            score = min(100, (
                (query_count * 2) +
                (doc_count * 5) +
                (feedback_count * 3) +
                (max(0, 50 - (days_since_last_activity or 50)) * 0.5)
            ))
            
            return {
                'user_id': user_id,
                'username': user.username,
                'engagement_score': round(score, 2),
                'query_count': query_count,
                'document_count': doc_count,
                'feedback_count': feedback_count,
                'days_since_last_activity': days_since_last_activity,
                'account_age_days': (datetime.now() - user.created_at).days
            }


class DocumentMetrics:
    """Track document processing metrics"""
    
    def __init__(self, db_manager):
        self.db = db_manager
    
    def get_document_statistics(self, days: int = 30) -> Dict[str, Any]:
        """
        Get document processing statistics
        
        Args:
            days: Number of days to look back
        
        Returns:
            Document statistics
        """
        start_date = datetime.now() - timedelta(days=days)
        
        with self.db.get_session() as session:
            from database.models import Document, DocumentChunk
            from sqlalchemy import func
            
            # Total documents
            total_docs = session.query(func.count(Document.id)).filter(
                Document.created_at >= start_date
            ).scalar() or 0
            
            # Documents by status
            status_counts = session.query(
                Document.status,
                func.count(Document.id)
            ).filter(
                Document.created_at >= start_date
            ).group_by(Document.status).all()
            
            # Documents by type
            type_counts = session.query(
                Document.file_type,
                func.count(Document.id)
            ).filter(
                Document.created_at >= start_date
            ).group_by(Document.file_type).all()
            
            # Average chunks per document
            avg_chunks = session.query(
                func.avg(func.count(DocumentChunk.id))
            ).join(Document).filter(
                Document.created_at >= start_date
            ).group_by(Document.id).scalar()
            
            # Total file size
            total_size = session.query(
                func.sum(Document.file_size)
            ).filter(
                Document.created_at >= start_date
            ).scalar() or 0
            
            return {
                'total_documents': total_docs,
                'by_status': dict(status_counts),
                'by_type': dict(type_counts),
                'average_chunks_per_document': float(avg_chunks) if avg_chunks else 0,
                'total_size_bytes': int(total_size),
                'total_size_mb': round(total_size / (1024 * 1024), 2)
            }
    
    def get_most_popular_document_types(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get most frequently uploaded document types
        
        Args:
            limit: Number of results to return
        
        Returns:
            List of document types with counts
        """
        with self.db.get_session() as session:
            from database.models import Document
            from sqlalchemy import func
            
            results = session.query(
                Document.file_type,
                func.count(Document.id).label('count')
            ).group_by(
                Document.file_type
            ).order_by(
                func.count(Document.id).desc()
            ).limit(limit).all()
            
            return [
                {'file_type': ft, 'count': count}
                for ft, count in results
            ]
    
    def get_processing_success_rate(self, days: int = 30) -> float:
        """
        Calculate document processing success rate
        
        Args:
            days: Number of days to look back
        
        Returns:
            Success rate as percentage
        """
        start_date = datetime.now() - timedelta(days=days)
        
        with self.db.get_session() as session:
            from database.models import Document
            from sqlalchemy import func
            
            total = session.query(func.count(Document.id)).filter(
                Document.created_at >= start_date
            ).scalar() or 0
            
            if total == 0:
                return 100.0
            
            processed = session.query(func.count(Document.id)).filter(
                Document.created_at >= start_date,
                Document.status == 'processed'
            ).scalar() or 0
            
            return (processed / total) * 100


class QueryMetrics:
    """Track query performance metrics"""
    
    def __init__(self, db_manager):
        self.db = db_manager
    
    def get_query_statistics(self, days: int = 30) -> Dict[str, Any]:
        """
        Get query performance statistics
        
        Args:
            days: Number of days to look back
        
        Returns:
            Query statistics
        """
        start_date = datetime.now() - timedelta(days=days)
        
        with self.db.get_session() as session:
            from database.models import Query, Feedback
            from sqlalchemy import func
            
            # Total queries
            total_queries = session.query(func.count(Query.id)).filter(
                Query.created_at >= start_date
            ).scalar() or 0
            
            # Average response time
            avg_response_time = session.query(
                func.avg(Query.response_time)
            ).filter(
                Query.created_at >= start_date,
                Query.response_time.isnot(None)
            ).scalar()
            
            # Success rate (queries with non-null response)
            successful = session.query(func.count(Query.id)).filter(
                Query.created_at >= start_date,
                Query.response.isnot(None)
            ).scalar() or 0
            
            success_rate = (successful / total_queries * 100) if total_queries > 0 else 0
            
            # Feedback statistics
            positive_feedback = session.query(func.count(Feedback.id)).filter(
                Feedback.created_at >= start_date,
                Feedback.rating >= 4
            ).scalar() or 0
            
            negative_feedback = session.query(func.count(Feedback.id)).filter(
                Feedback.created_at >= start_date,
                Feedback.rating < 3
            ).scalar() or 0
            
            total_feedback = positive_feedback + negative_feedback
            
            return {
                'total_queries': total_queries,
                'average_response_time_ms': float(avg_response_time) if avg_response_time else 0,
                'success_rate': round(success_rate, 2),
                'positive_feedback': positive_feedback,
                'negative_feedback': negative_feedback,
                'feedback_rate': round((total_feedback / total_queries * 100), 2) if total_queries > 0 else 0
            }
    
    def get_query_complexity_analysis(self, days: int = 30) -> Dict[str, Any]:
        """
        Analyze query complexity
        
        Args:
            days: Number of days to look back
        
        Returns:
            Complexity analysis
        """
        start_date = datetime.now() - timedelta(days=days)
        
        with self.db.get_session() as session:
            from database.models import Query
            
            queries = session.query(Query).filter(
                Query.created_at >= start_date
            ).all()
            
            if not queries:
                return {
                    'total_queries': 0,
                    'average_length': 0,
                    'complexity_distribution': {}
                }
            
            # Analyze query text
            lengths = []
            complexity_counts = defaultdict(int)
            
            for query in queries:
                length = len(query.query_text.split())
                lengths.append(length)
                
                # Classify complexity
                if length < 5:
                    complexity_counts['simple'] += 1
                elif length < 15:
                    complexity_counts['medium'] += 1
                else:
                    complexity_counts['complex'] += 1
            
            return {
                'total_queries': len(queries),
                'average_length': sum(lengths) / len(lengths),
                'min_length': min(lengths),
                'max_length': max(lengths),
                'complexity_distribution': dict(complexity_counts)
            }
    
    def get_popular_queries(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get most common queries
        
        Args:
            limit: Number of results to return
        
        Returns:
            List of popular queries
        """
        with self.db.get_session() as session:
            from database.models import Query
            from sqlalchemy import func
            
            # Group similar queries (normalized)
            results = session.query(
                Query.query_text,
                func.count(Query.id).label('count')
            ).group_by(
                Query.query_text
            ).order_by(
                func.count(Query.id).desc()
            ).limit(limit).all()
            
            return [
                {'query': q, 'count': count}
                for q, count in results
            ]


class CostMetrics:
    """Track API usage and costs"""
    
    def __init__(self, db_manager):
        self.db = db_manager
        
        # Pricing (adjust based on your provider)
        self.pricing = {
            'embedding': 0.0001,  # per 1K tokens
            'completion': 0.002,  # per 1K tokens
        }
    
    def estimate_query_cost(self, query_text: str, response_text: str) -> float:
        """
        Estimate cost for a single query
        
        Args:
            query_text: Query text
            response_text: Response text
        
        Returns:
            Estimated cost in USD
        """
        # Rough token estimation (1 token ≈ 4 characters)
        query_tokens = len(query_text) / 4
        response_tokens = len(response_text) / 4
        
        cost = (
            (query_tokens / 1000) * self.pricing['completion'] +
            (response_tokens / 1000) * self.pricing['completion']
        )
        
        return cost
    
    def get_cost_analysis(self, days: int = 30) -> Dict[str, Any]:
        """
        Get API cost analysis
        
        Args:
            days: Number of days to look back
        
        Returns:
            Cost analysis
        """
        start_date = datetime.now() - timedelta(days=days)
        
        with self.db.get_session() as session:
            from database.models import Query, Document
            
            # Query costs
            queries = session.query(Query).filter(
                Query.created_at >= start_date
            ).all()
            
            total_query_cost = sum(
                self.estimate_query_cost(q.query_text, q.response or '')
                for q in queries
            )
            
            # Document processing costs (embedding)
            documents = session.query(Document).filter(
                Document.created_at >= start_date
            ).all()
            
            total_embedding_cost = sum(
                (doc.file_size / 4 / 1000) * self.pricing['embedding']
                for doc in documents
            )
            
            total_cost = total_query_cost + total_embedding_cost
            
            return {
                'total_cost_usd': round(total_cost, 4),
                'query_cost_usd': round(total_query_cost, 4),
                'embedding_cost_usd': round(total_embedding_cost, 4),
                'total_queries': len(queries),
                'total_documents': len(documents),
                'average_cost_per_query': round(total_query_cost / len(queries), 4) if queries else 0,
                'average_cost_per_document': round(total_embedding_cost / len(documents), 4) if documents else 0
            }
    
    def get_daily_costs(self, days: int = 30) -> List[Dict[str, Any]]:
        """
        Get daily cost breakdown
        
        Args:
            days: Number of days to look back
        
        Returns:
            Daily costs
        """
        costs = []
        
        for i in range(days):
            date = datetime.now() - timedelta(days=i)
            start = date.replace(hour=0, minute=0, second=0, microsecond=0)
            end = start + timedelta(days=1)
            
            with self.db.get_session() as session:
                from database.models import Query
                
                queries = session.query(Query).filter(
                    Query.created_at >= start,
                    Query.created_at < end
                ).all()
                
                daily_cost = sum(
                    self.estimate_query_cost(q.query_text, q.response or '')
                    for q in queries
                )
                
                costs.append({
                    'date': start.strftime('%Y-%m-%d'),
                    'cost': round(daily_cost, 4),
                    'queries': len(queries)
                })
        
        return list(reversed(costs))


class MetricsCollector:
    """Main metrics collection interface"""
    
    def __init__(self, db_manager):
        self.db = db_manager
        self.user_metrics = UserMetrics(db_manager)
        self.document_metrics = DocumentMetrics(db_manager)
        self.query_metrics = QueryMetrics(db_manager)
        self.cost_metrics = CostMetrics(db_manager)
    
    def collect_all_metrics(self, days: int = 30) -> Dict[str, Any]:
        """
        Collect all metrics
        
        Args:
            days: Number of days to look back
        
        Returns:
            Complete metrics dictionary
        """
        return {
            'timestamp': datetime.now().isoformat(),
            'period_days': days,
            'users': {
                'daily_active': self.user_metrics.get_daily_active_users(),
                'monthly_active': self.user_metrics.get_monthly_active_users(
                    datetime.now().year, 
                    datetime.now().month
                ),
                'average_session_duration': self.user_metrics.get_average_session_duration(days=days)
            },
            'documents': self.document_metrics.get_document_statistics(days),
            'queries': self.query_metrics.get_query_statistics(days),
            'costs': self.cost_metrics.get_cost_analysis(days),
            'popular_queries': self.query_metrics.get_popular_queries(limit=10),
            'popular_document_types': self.document_metrics.get_most_popular_document_types(limit=10)
        }
    
    def export_metrics(self, filepath: str, days: int = 30):
        """
        Export metrics to JSON file
        
        Args:
            filepath: Output file path
            days: Number of days to look back
        """
        metrics = self.collect_all_metrics(days)
        
        with open(filepath, 'w') as f:
            json.dump(metrics, f, indent=2)
        
        logger.info(f"Metrics exported to {filepath}")
