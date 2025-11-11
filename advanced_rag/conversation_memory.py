"""
Conversation Memory

Store and manage conversation history for context-aware interactions.
"""
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
import json

logger = logging.getLogger(__name__)


@dataclass
class ConversationTurn:
    """Single turn in a conversation"""
    turn_id: int
    user_id: int
    question: str
    answer: str
    sources: List[str]
    timestamp: datetime
    metadata: Dict[str, Any] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        data = asdict(self)
        data['timestamp'] = self.timestamp.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ConversationTurn':
        """Create from dictionary"""
        data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        return cls(**data)


class ConversationMemory:
    """Manage conversation history and context"""
    
    def __init__(self, db_manager, max_turns: int = 10, max_age_hours: int = 24):
        """
        Initialize conversation memory
        
        Args:
            db_manager: Database manager instance
            max_turns: Maximum turns to keep in memory
            max_age_hours: Maximum age of conversations in hours
        """
        self.db = db_manager
        self.max_turns = max_turns
        self.max_age_hours = max_age_hours
    
    def add_turn(self, user_id: int, question: str, answer: str, 
                 sources: List[str], metadata: Optional[Dict[str, Any]] = None) -> int:
        """
        Add a conversation turn
        
        Args:
            user_id: User ID
            question: User's question
            answer: System's answer
            sources: Source documents used
            metadata: Additional metadata
        
        Returns:
            Turn ID
        """
        try:
            with self.db.get_session() as session:
                from database.models import Query
                
                # Create query record
                query = Query(
                    user_id=user_id,
                    query_text=question,
                    response=answer,
                    sources_used=sources,
                    extra_metadata=metadata or {}
                )
                
                session.add(query)
                session.commit()
                
                logger.info(f"Added conversation turn for user {user_id}")
                return query.id
        
        except Exception as e:
            logger.error(f"Error adding conversation turn: {e}")
            raise
    
    def get_conversation_history(self, user_id: int, limit: Optional[int] = None) -> List[ConversationTurn]:
        """
        Get conversation history for a user
        
        Args:
            user_id: User ID
            limit: Maximum number of turns to retrieve (default: max_turns)
        
        Returns:
            List of conversation turns
        """
        if limit is None:
            limit = self.max_turns
        
        cutoff_time = datetime.now() - timedelta(hours=self.max_age_hours)
        
        try:
            with self.db.get_session() as session:
                from database.models import Query
                
                queries = session.query(Query).filter(
                    Query.user_id == user_id,
                    Query.created_at >= cutoff_time
                ).order_by(Query.created_at.desc()).limit(limit).all()
                
                turns = []
                for q in reversed(queries):  # Chronological order
                    turn = ConversationTurn(
                        turn_id=q.id,
                        user_id=q.user_id,
                        question=q.query_text,
                        answer=q.response or "",
                        sources=q.sources_used or [],
                        timestamp=q.created_at,
                        metadata=q.extra_metadata
                    )
                    turns.append(turn)
                
                return turns
        
        except Exception as e:
            logger.error(f"Error getting conversation history: {e}")
            return []
    
    def build_context_prompt(self, user_id: int, current_question: str, 
                            include_turns: int = 3) -> str:
        """
        Build context-aware prompt with conversation history
        
        Args:
            user_id: User ID
            current_question: Current question
            include_turns: Number of previous turns to include
        
        Returns:
            Context-enhanced prompt
        """
        history = self.get_conversation_history(user_id, limit=include_turns)
        
        if not history:
            return current_question
        
        # Build context
        context_parts = ["Previous conversation:"]
        
        for turn in history:
            context_parts.append(f"\nUser: {turn.question}")
            context_parts.append(f"Assistant: {turn.answer[:200]}...")  # Truncate long answers
        
        context_parts.append(f"\nCurrent question: {current_question}")
        
        return "\n".join(context_parts)
    
    def detect_follow_up(self, user_id: int, question: str) -> Dict[str, Any]:
        """
        Detect if question is a follow-up to previous conversation
        
        Args:
            user_id: User ID
            question: Current question
        
        Returns:
            Follow-up detection results
        """
        history = self.get_conversation_history(user_id, limit=3)
        
        if not history:
            return {
                'is_follow_up': False,
                'confidence': 0.0,
                'related_turns': []
            }
        
        # Simple heuristics for follow-up detection
        follow_up_indicators = [
            'that', 'this', 'it', 'them', 'they',
            'also', 'too', 'more', 'another',
            'what about', 'how about', 'tell me more',
            'explain', 'elaborate', 'clarify'
        ]
        
        question_lower = question.lower()
        
        # Check for pronouns and follow-up words
        has_indicators = any(indicator in question_lower for indicator in follow_up_indicators)
        
        # Check if question is short (likely a follow-up)
        is_short = len(question.split()) < 8
        
        # Calculate confidence
        confidence = 0.0
        if has_indicators:
            confidence += 0.5
        if is_short:
            confidence += 0.3
        
        # Get most recent turn as potential context
        related_turns = [history[-1].turn_id] if history else []
        
        return {
            'is_follow_up': confidence > 0.4,
            'confidence': min(confidence, 1.0),
            'related_turns': related_turns,
            'previous_context': history[-1].question if history else None
        }
    
    def get_referenced_context(self, user_id: int, question: str) -> Optional[str]:
        """
        Extract referenced context from conversation history
        
        Args:
            user_id: User ID
            question: Current question
        
        Returns:
            Referenced context or None
        """
        follow_up_info = self.detect_follow_up(user_id, question)
        
        if not follow_up_info['is_follow_up']:
            return None
        
        history = self.get_conversation_history(user_id, limit=1)
        
        if history:
            return f"Previous question: {history[-1].question}\nPrevious answer: {history[-1].answer}"
        
        return None
    
    def clear_user_history(self, user_id: int):
        """
        Clear conversation history for a user
        
        Args:
            user_id: User ID
        """
        try:
            with self.db.get_session() as session:
                from database.models import Query
                
                session.query(Query).filter(Query.user_id == user_id).delete()
                session.commit()
                
                logger.info(f"Cleared conversation history for user {user_id}")
        
        except Exception as e:
            logger.error(f"Error clearing conversation history: {e}")
            raise
    
    def summarize_conversation(self, user_id: int) -> Dict[str, Any]:
        """
        Generate conversation summary
        
        Args:
            user_id: User ID
        
        Returns:
            Conversation summary
        """
        history = self.get_conversation_history(user_id)
        
        if not history:
            return {
                'total_turns': 0,
                'topics': [],
                'duration_minutes': 0
            }
        
        # Calculate duration
        if len(history) > 1:
            duration = (history[-1].timestamp - history[0].timestamp).total_seconds() / 60
        else:
            duration = 0
        
        # Extract topics (simple keyword extraction)
        all_questions = " ".join([turn.question for turn in history])
        words = all_questions.lower().split()
        
        # Common question words to ignore
        stop_words = {'what', 'how', 'why', 'when', 'where', 'who', 'is', 'are', 'the', 'a', 'an'}
        keywords = [w for w in words if len(w) > 4 and w not in stop_words]
        
        # Count frequency
        from collections import Counter
        topic_counts = Counter(keywords).most_common(5)
        
        return {
            'total_turns': len(history),
            'topics': [word for word, count in topic_counts],
            'duration_minutes': round(duration, 1),
            'first_question': history[0].question if history else None,
            'last_question': history[-1].question if history else None
        }


def get_conversation_context(db_manager, user_id: int, current_question: str, 
                            max_turns: int = 3) -> str:
    """
    Convenience function to get conversation context
    
    Args:
        db_manager: Database manager
        user_id: User ID
        current_question: Current question
        max_turns: Maximum turns to include
    
    Returns:
        Context-enhanced question
    """
    memory = ConversationMemory(db_manager, max_turns=max_turns)
    return memory.build_context_prompt(user_id, current_question, include_turns=max_turns)


class ConversationAnalyzer:
    """Analyze conversation patterns"""
    
    def __init__(self, db_manager):
        self.db = db_manager
    
    def analyze_user_patterns(self, user_id: int, days: int = 30) -> Dict[str, Any]:
        """
        Analyze user's conversation patterns
        
        Args:
            user_id: User ID
            days: Number of days to analyze
        
        Returns:
            Pattern analysis
        """
        cutoff_date = datetime.now() - timedelta(days=days)
        
        try:
            with self.db.get_session() as session:
                from database.models import Query
                from sqlalchemy import func
                
                queries = session.query(Query).filter(
                    Query.user_id == user_id,
                    Query.created_at >= cutoff_date
                ).all()
                
                if not queries:
                    return {'total_queries': 0}
                
                # Calculate metrics
                total_queries = len(queries)
                
                # Average question length
                avg_question_length = sum(len(q.query_text.split()) for q in queries) / total_queries
                
                # Most active hours
                hours = [q.created_at.hour for q in queries]
                from collections import Counter
                hour_counts = Counter(hours)
                most_active_hour = hour_counts.most_common(1)[0][0] if hour_counts else 0
                
                # Average response length
                responses = [q.response for q in queries if q.response]
                avg_response_length = sum(len(r.split()) for r in responses) / len(responses) if responses else 0
                
                return {
                    'total_queries': total_queries,
                    'avg_question_length_words': round(avg_question_length, 1),
                    'avg_response_length_words': round(avg_response_length, 1),
                    'most_active_hour': most_active_hour,
                    'queries_per_day': round(total_queries / days, 1)
                }
        
        except Exception as e:
            logger.error(f"Error analyzing user patterns: {e}")
            return {'error': str(e)}
