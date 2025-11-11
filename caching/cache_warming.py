"""
Cache Warming

Pre-load frequently accessed data into cache.
"""
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from caching.redis_client import get_cache_client, generate_cache_key
from caching.cache_decorators import get_cache_stats

logger = logging.getLogger(__name__)


class CacheWarmer:
    """Manages cache warming operations"""
    
    def __init__(self, db_manager=None, vector_store=None, rag_engine=None):
        """
        Initialize cache warmer
        
        Args:
            db_manager: Database manager instance
            vector_store: Vector store instance
            rag_engine: RAG engine instance
        """
        self.db_manager = db_manager
        self.vector_store = vector_store
        self.rag_engine = rag_engine
        self.cache = get_cache_client()
    
    def warm_popular_queries(self, limit: int = 100):
        """
        Pre-warm cache with most popular queries
        
        Args:
            limit: Number of popular queries to cache
        """
        if not self.db_manager:
            logger.warning("Database manager not available for query warming")
            return
        
        try:
            from database.query_service import QueryService
            
            query_service = QueryService(self.db_manager)
            
            # Get popular queries from last 30 days
            start_date = datetime.now() - timedelta(days=30)
            popular_queries = query_service.get_popular_queries(
                start_date=start_date,
                limit=limit
            )
            
            warmed = 0
            for query_data in popular_queries:
                question = query_data.get('query_text')
                user_id = query_data.get('user_id')
                
                if question and self.rag_engine:
                    try:
                        # Pre-generate answer (will be cached by decorator)
                        self.rag_engine.query(question, username=str(user_id))
                        warmed += 1
                    except Exception as e:
                        logger.error(f"Error warming query '{question}': {e}")
            
            logger.info(f"Warmed cache with {warmed}/{limit} popular queries")
            
        except Exception as e:
            logger.error(f"Error warming popular queries: {e}")
    
    def warm_user_documents(self, user_id: int):
        """
        Pre-warm cache with user's document embeddings
        
        Args:
            user_id: User ID
        """
        if not self.db_manager or not self.vector_store:
            logger.warning("Required components not available for document warming")
            return
        
        try:
            from database.document_service import DocumentService
            
            doc_service = DocumentService(self.db_manager)
            
            # Get user's documents
            documents = doc_service.get_user_documents(user_id)
            
            warmed_docs = 0
            warmed_chunks = 0
            
            for doc in documents:
                # Get document chunks
                chunks = doc_service.get_document_chunks(doc.id)
                
                for chunk in chunks:
                    try:
                        # Pre-generate embedding (will be cached by decorator)
                        if hasattr(self.vector_store, 'embed_query'):
                            self.vector_store.embed_query(chunk.content)
                            warmed_chunks += 1
                    except Exception as e:
                        logger.error(f"Error warming chunk {chunk.id}: {e}")
                
                warmed_docs += 1
            
            logger.info(f"Warmed cache with {warmed_chunks} chunks from {warmed_docs} documents for user {user_id}")
            
        except Exception as e:
            logger.error(f"Error warming user documents: {e}")
    
    def warm_common_embeddings(self, texts: List[str]):
        """
        Pre-warm cache with common text embeddings
        
        Args:
            texts: List of texts to cache embeddings for
        """
        if not self.vector_store:
            logger.warning("Vector store not available for embedding warming")
            return
        
        warmed = 0
        
        for text in texts:
            try:
                # Pre-generate embedding (will be cached by decorator)
                if hasattr(self.vector_store, 'embed_query'):
                    self.vector_store.embed_query(text)
                    warmed += 1
            except Exception as e:
                logger.error(f"Error warming embedding for '{text[:50]}': {e}")
        
        logger.info(f"Warmed cache with {warmed} common embeddings")
    
    def warm_user_session(self, user_id: int):
        """
        Pre-warm cache with user session data
        
        Args:
            user_id: User ID
        """
        if not self.db_manager:
            logger.warning("Database manager not available for session warming")
            return
        
        try:
            # Cache user's recent queries
            from database.query_service import QueryService
            
            query_service = QueryService(self.db_manager)
            
            recent_queries = query_service.get_user_queries(
                user_id=user_id,
                limit=50
            )
            
            # Cache query history
            cache_key = generate_cache_key('session', 'queries', str(user_id))
            self.cache.set_json(cache_key, [q.to_dict() for q in recent_queries], ex=3600)
            
            logger.info(f"Warmed session cache for user {user_id}")
            
        except Exception as e:
            logger.error(f"Error warming user session: {e}")
    
    def warm_startup(self):
        """
        Warm cache on application startup
        """
        logger.info("Starting cache warmup...")
        
        # Warm most popular queries
        self.warm_popular_queries(limit=50)
        
        # Warm common system prompts/templates
        common_texts = [
            "What is this document about?",
            "Summarize the main points",
            "Explain the key concepts",
            "What are the important details?"
        ]
        self.warm_common_embeddings(common_texts)
        
        logger.info("Cache warmup complete")
    
    def schedule_periodic_warmup(self, interval_hours: int = 6):
        """
        Schedule periodic cache warmup
        
        Args:
            interval_hours: Hours between warmup runs
        """
        import threading
        import time
        
        def warmup_task():
            while True:
                try:
                    self.warm_startup()
                    time.sleep(interval_hours * 3600)
                except Exception as e:
                    logger.error(f"Error in periodic warmup: {e}")
                    time.sleep(3600)  # Retry in 1 hour
        
        thread = threading.Thread(target=warmup_task, daemon=True)
        thread.start()
        logger.info(f"Scheduled cache warmup every {interval_hours} hours")
    
    def get_warmup_stats(self) -> Dict[str, Any]:
        """
        Get cache warmup statistics
        
        Returns:
            Dictionary with warmup stats
        """
        cache_stats = get_cache_stats()
        
        return {
            'timestamp': datetime.now().isoformat(),
            'cache_stats': cache_stats,
            'health': self.cache.health_check()
        }


def warm_cache_on_startup(db_manager=None, vector_store=None, rag_engine=None):
    """
    Convenience function to warm cache on application startup
    
    Args:
        db_manager: Database manager instance
        vector_store: Vector store instance
        rag_engine: RAG engine instance
    """
    warmer = CacheWarmer(db_manager, vector_store, rag_engine)
    warmer.warm_startup()


def warm_user_on_login(user_id: int, db_manager=None, vector_store=None):
    """
    Warm cache when user logs in
    
    Args:
        user_id: User ID
        db_manager: Database manager instance
        vector_store: Vector store instance
    """
    warmer = CacheWarmer(db_manager, vector_store)
    warmer.warm_user_session(user_id)
    warmer.warm_user_documents(user_id)
