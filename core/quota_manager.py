"""
Resource Quota Management

Enforce resource limits and track usage across organizations.
"""
import logging
from typing import Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from core.multi_tenancy import Organization, User, UsageLog
from core.exceptions import QuotaExceededError, RateLimitError

logger = logging.getLogger(__name__)


class QuotaManager:
    """Manage and enforce resource quotas"""
    
    def __init__(self, db: Session):
        """
        Initialize quota manager
        
        Args:
            db: Database session
        """
        self.db = db
    
    def check_user_quota(self, organization: Organization) -> bool:
        """
        Check if organization can add more users
        
        Args:
            organization: Organization
        
        Returns:
            True if can add user
        
        Raises:
            QuotaExceededError: If quota exceeded
        """
        if organization.max_users == -1:  # Unlimited
            return True
        
        if not organization.can_add_user():
            raise QuotaExceededError(
                quota_type="users",
                limit=organization.max_users,
                current=organization.current_users
            )
        
        return True
    
    def check_document_quota(self, organization: Organization) -> bool:
        """
        Check if organization can add more documents
        
        Args:
            organization: Organization
        
        Returns:
            True if can add document
        
        Raises:
            QuotaExceededError: If quota exceeded
        """
        if organization.max_documents == -1:  # Unlimited
            return True
        
        if not organization.can_add_document():
            raise QuotaExceededError(
                quota_type="documents",
                limit=organization.max_documents,
                current=organization.current_documents
            )
        
        return True
    
    def check_storage_quota(self, organization: Organization, required_mb: float) -> bool:
        """
        Check if organization has enough storage
        
        Args:
            organization: Organization
            required_mb: Required storage in MB
        
        Returns:
            True if has storage
        
        Raises:
            QuotaExceededError: If quota exceeded
        """
        if organization.max_storage_mb == -1:  # Unlimited
            return True
        
        if not organization.has_storage_space(required_mb):
            raise QuotaExceededError(
                quota_type="storage",
                limit=organization.max_storage_mb,
                current=organization.current_storage_mb
            )
        
        return True
    
    def check_query_quota(self, organization: Organization) -> bool:
        """
        Check if organization can make more queries
        
        Args:
            organization: Organization
        
        Returns:
            True if can query
        
        Raises:
            QuotaExceededError: If quota exceeded
        """
        if organization.max_queries_per_month == -1:  # Unlimited
            return True
        
        if not organization.can_query():
            # Calculate reset time (first day of next month)
            now = datetime.utcnow()
            if now.month == 12:
                reset_time = datetime(now.year + 1, 1, 1)
            else:
                reset_time = datetime(now.year, now.month + 1, 1)
            
            seconds_until_reset = int((reset_time - now).total_seconds())
            
            raise QuotaExceededError(
                quota_type="queries",
                limit=organization.max_queries_per_month,
                current=organization.queries_this_month,
                reset_time=seconds_until_reset
            )
        
        return True
    
    def check_api_quota(self, organization: Organization) -> bool:
        """
        Check if organization can make more API calls
        
        Args:
            organization: Organization
        
        Returns:
            True if can make API call
        
        Raises:
            QuotaExceededError: If quota exceeded
        """
        if organization.max_api_calls_per_day == -1:  # Unlimited
            return True
        
        if not organization.can_api_call():
            # Calculate reset time (tomorrow midnight)
            now = datetime.utcnow()
            tomorrow = now + timedelta(days=1)
            reset_time = datetime(tomorrow.year, tomorrow.month, tomorrow.day)
            seconds_until_reset = int((reset_time - now).total_seconds())
            
            raise QuotaExceededError(
                quota_type="API calls",
                limit=organization.max_api_calls_per_day,
                current=organization.api_calls_today,
                reset_time=seconds_until_reset
            )
        
        return True
    
    def increment_query_count(self, organization: Organization, count: int = 1):
        """Increment query count"""
        organization.increment_usage("queries", count)
        self.db.commit()
        logger.info(
            f"Org {organization.id} query count: {organization.queries_this_month}/{organization.max_queries_per_month}"
        )
    
    def increment_api_count(self, organization: Organization, count: int = 1):
        """Increment API call count"""
        organization.increment_usage("api_calls", count)
        self.db.commit()
        logger.info(
            f"Org {organization.id} API count: {organization.api_calls_today}/{organization.max_api_calls_per_day}"
        )
    
    def add_storage_usage(self, organization: Organization, mb: float):
        """Add storage usage"""
        organization.add_storage(mb)
        self.db.commit()
        logger.info(
            f"Org {organization.id} storage: {organization.current_storage_mb:.2f}/{organization.max_storage_mb}MB"
        )
    
    def remove_storage_usage(self, organization: Organization, mb: float):
        """Remove storage usage"""
        organization.remove_storage(mb)
        self.db.commit()
    
    def reset_monthly_quotas(self):
        """Reset monthly quotas for all organizations"""
        organizations = self.db.query(Organization).all()
        
        for org in organizations:
            org.reset_monthly_quotas()
        
        self.db.commit()
        logger.info("Monthly quotas reset for all organizations")
    
    def reset_daily_quotas(self):
        """Reset daily quotas for all organizations"""
        organizations = self.db.query(Organization).all()
        
        for org in organizations:
            org.reset_daily_quotas()
        
        self.db.commit()
        logger.info("Daily quotas reset for all organizations")
    
    def log_usage(
        self,
        organization_id: int,
        event_type: str,
        user_id: Optional[int] = None,
        tokens_used: int = 0,
        processing_time_ms: int = 0,
        cost_usd: float = 0.0,
        event_data: Optional[dict] = None
    ):
        """
        Log usage event
        
        Args:
            organization_id: Organization ID
            event_type: Type of event
            user_id: User ID (optional)
            tokens_used: Tokens used
            processing_time_ms: Processing time in ms
            cost_usd: Cost in USD
            event_data: Additional event data
        """
        log = UsageLog(
            organization_id=organization_id,
            user_id=user_id,
            event_type=event_type,
            event_data=event_data or {},
            tokens_used=tokens_used,
            processing_time_ms=processing_time_ms,
            cost_usd=cost_usd
        )
        
        self.db.add(log)
        self.db.commit()
    
    def get_usage_stats(
        self,
        organization_id: int,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> dict:
        """
        Get usage statistics
        
        Args:
            organization_id: Organization ID
            start_date: Start date
            end_date: End date
        
        Returns:
            Usage statistics
        """
        query = self.db.query(UsageLog).filter(
            UsageLog.organization_id == organization_id
        )
        
        if start_date:
            query = query.filter(UsageLog.created_at >= start_date)
        if end_date:
            query = query.filter(UsageLog.created_at <= end_date)
        
        logs = query.all()
        
        stats = {
            'total_events': len(logs),
            'total_tokens': sum(log.tokens_used for log in logs),
            'total_cost_usd': sum(log.cost_usd for log in logs),
            'avg_processing_time_ms': sum(log.processing_time_ms for log in logs) / len(logs) if logs else 0,
            'events_by_type': {}
        }
        
        # Count by event type
        for log in logs:
            event_type = log.event_type
            if event_type not in stats['events_by_type']:
                stats['events_by_type'][event_type] = 0
            stats['events_by_type'][event_type] += 1
        
        return stats


class RateLimiter:
    """Rate limiting for API calls"""
    
    def __init__(self):
        self.windows = {}  # {key: {'count': int, 'reset_time': datetime}}
    
    def check_rate_limit(
        self,
        key: str,
        limit: int,
        window_seconds: int = 60
    ) -> bool:
        """
        Check rate limit
        
        Args:
            key: Rate limit key (e.g., "org:123:api")
            limit: Maximum requests per window
            window_seconds: Time window in seconds
        
        Returns:
            True if within limit
        
        Raises:
            RateLimitError: If rate limit exceeded
        """
        now = datetime.utcnow()
        
        if key not in self.windows:
            self.windows[key] = {
                'count': 0,
                'reset_time': now + timedelta(seconds=window_seconds)
            }
        
        window = self.windows[key]
        
        # Reset window if expired
        if now >= window['reset_time']:
            window['count'] = 0
            window['reset_time'] = now + timedelta(seconds=window_seconds)
        
        # Check limit
        if window['count'] >= limit:
            retry_after = int((window['reset_time'] - now).total_seconds())
            raise RateLimitError(limit, window_seconds, retry_after)
        
        # Increment count
        window['count'] += 1
        
        return True
    
    def reset(self, key: str):
        """Reset rate limit for key"""
        if key in self.windows:
            del self.windows[key]


# Global rate limiter instance
rate_limiter = RateLimiter()
