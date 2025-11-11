"""
Hybrid Search Engine

Combine semantic (FAISS) and keyword (BM25) search with re-ranking.
"""
import logging
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class SearchResult:
    """Search result with score and metadata"""
    content: str
    score: float
    source: str
    metadata: Dict[str, Any] = None
    chunk_id: Optional[int] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'content': self.content,
            'score': self.score,
            'source': self.source,
            'metadata': self.metadata or {},
            'chunk_id': self.chunk_id
        }


class BM25Retriever:
    """BM25 keyword-based retrieval"""
    
    def __init__(self, k1: float = 1.5, b: float = 0.75):
        """
        Initialize BM25 retriever
        
        Args:
            k1: Term frequency saturation parameter
            b: Length normalization parameter
        """
        self.k1 = k1
        self.b = b
        self.corpus = []
        self.corpus_metadata = []
        self.idf = {}
        self.doc_lengths = []
        self.avg_doc_length = 0
    
    def fit(self, documents: List[str], metadata: Optional[List[Dict]] = None):
        """
        Build BM25 index
        
        Args:
            documents: List of document texts
            metadata: Optional metadata for each document
        """
        self.corpus = documents
        self.corpus_metadata = metadata or [{} for _ in documents]
        
        # Tokenize documents
        tokenized_corpus = [doc.lower().split() for doc in documents]
        
        # Calculate document lengths
        self.doc_lengths = [len(doc) for doc in tokenized_corpus]
        self.avg_doc_length = sum(self.doc_lengths) / len(self.doc_lengths) if self.doc_lengths else 0
        
        # Calculate IDF
        doc_count = len(documents)
        word_doc_freq = {}
        
        for doc_tokens in tokenized_corpus:
            unique_tokens = set(doc_tokens)
            for token in unique_tokens:
                word_doc_freq[token] = word_doc_freq.get(token, 0) + 1
        
        for word, freq in word_doc_freq.items():
            self.idf[word] = np.log((doc_count - freq + 0.5) / (freq + 0.5) + 1.0)
        
        logger.info(f"Built BM25 index with {len(documents)} documents")
    
    def search(self, query: str, top_k: int = 5) -> List[SearchResult]:
        """
        Search using BM25
        
        Args:
            query: Search query
            top_k: Number of results to return
        
        Returns:
            List of search results
        """
        if not self.corpus:
            return []
        
        query_tokens = query.lower().split()
        
        # Calculate BM25 scores
        scores = []
        for i, doc in enumerate(self.corpus):
            doc_tokens = doc.lower().split()
            doc_length = self.doc_lengths[i]
            
            score = 0.0
            for token in query_tokens:
                if token in self.idf:
                    # Term frequency in document
                    tf = doc_tokens.count(token)
                    
                    # BM25 formula
                    numerator = tf * (self.k1 + 1)
                    denominator = tf + self.k1 * (1 - self.b + self.b * (doc_length / self.avg_doc_length))
                    
                    score += self.idf[token] * (numerator / denominator)
            
            scores.append((i, score))
        
        # Sort by score
        scores.sort(key=lambda x: x[1], reverse=True)
        
        # Return top-k results
        results = []
        for i, score in scores[:top_k]:
            result = SearchResult(
                content=self.corpus[i],
                score=score,
                source=self.corpus_metadata[i].get('source', 'unknown'),
                metadata=self.corpus_metadata[i]
            )
            results.append(result)
        
        return results


class CrossEncoderReranker:
    """Re-rank search results using cross-encoder model"""
    
    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        """
        Initialize cross-encoder reranker
        
        Args:
            model_name: HuggingFace cross-encoder model name
        """
        self.model_name = model_name
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Load cross-encoder model"""
        try:
            from sentence_transformers import CrossEncoder
            self.model = CrossEncoder(self.model_name)
            logger.info(f"Loaded cross-encoder model: {self.model_name}")
        except ImportError:
            logger.warning("sentence-transformers not installed. Install with: pip install sentence-transformers")
            self.model = None
        except Exception as e:
            logger.error(f"Error loading cross-encoder model: {e}")
            self.model = None
    
    def rerank(self, query: str, results: List[SearchResult], top_k: Optional[int] = None) -> List[SearchResult]:
        """
        Re-rank search results
        
        Args:
            query: Search query
            results: List of search results
            top_k: Number of top results to return (None = all)
        
        Returns:
            Re-ranked search results
        """
        if not self.model or not results:
            return results
        
        try:
            # Prepare query-document pairs
            pairs = [[query, result.content] for result in results]
            
            # Get cross-encoder scores
            scores = self.model.predict(pairs)
            
            # Update scores and sort
            for i, result in enumerate(results):
                result.score = float(scores[i])
            
            # Sort by new scores
            reranked = sorted(results, key=lambda x: x.score, reverse=True)
            
            # Return top-k
            if top_k:
                return reranked[:top_k]
            return reranked
        
        except Exception as e:
            logger.error(f"Error reranking results: {e}")
            return results


class HybridSearchEngine:
    """Combine semantic and keyword search"""
    
    def __init__(self, vector_store, semantic_weight: float = 0.7, keyword_weight: float = 0.3):
        """
        Initialize hybrid search engine
        
        Args:
            vector_store: FAISS vector store for semantic search
            semantic_weight: Weight for semantic search (0-1)
            keyword_weight: Weight for keyword search (0-1)
        """
        self.vector_store = vector_store
        self.semantic_weight = semantic_weight
        self.keyword_weight = keyword_weight
        self.bm25 = BM25Retriever()
        self.reranker = CrossEncoderReranker()
        self.corpus_built = False
    
    def build_index(self, documents: List[str], metadata: Optional[List[Dict]] = None):
        """
        Build search indexes
        
        Args:
            documents: List of document texts
            metadata: Optional metadata for each document
        """
        # Build BM25 index
        self.bm25.fit(documents, metadata)
        self.corpus_built = True
        
        logger.info(f"Built hybrid search index with {len(documents)} documents")
    
    def search(self, query: str, top_k: int = 5, use_reranking: bool = True, 
               expand_query: bool = False) -> List[SearchResult]:
        """
        Hybrid search combining semantic and keyword
        
        Args:
            query: Search query
            top_k: Number of results to return
            use_reranking: Whether to use cross-encoder reranking
            expand_query: Whether to expand query with synonyms
        
        Returns:
            List of search results
        """
        if not self.corpus_built:
            logger.warning("Search index not built. Call build_index() first.")
            return []
        
        # Expand query if requested
        if expand_query:
            query = self._expand_query(query)
        
        # Get semantic search results
        semantic_results = self._semantic_search(query, top_k * 2)
        
        # Get keyword search results
        keyword_results = self.bm25.search(query, top_k * 2)
        
        # Combine and normalize scores
        combined_results = self._combine_results(semantic_results, keyword_results)
        
        # Re-rank if requested
        if use_reranking:
            combined_results = self.reranker.rerank(query, combined_results, top_k)
        else:
            combined_results = sorted(combined_results, key=lambda x: x.score, reverse=True)[:top_k]
        
        return combined_results
    
    def _semantic_search(self, query: str, k: int) -> List[SearchResult]:
        """
        Perform semantic search using FAISS
        
        Args:
            query: Search query
            k: Number of results
        
        Returns:
            Search results
        """
        try:
            # Use vector store's similarity search
            if hasattr(self.vector_store, 'similarity_search_with_score'):
                docs = self.vector_store.similarity_search_with_score(query, k=k)
                
                results = []
                for doc, score in docs:
                    result = SearchResult(
                        content=doc.page_content,
                        score=float(score),
                        source=doc.metadata.get('source', 'unknown'),
                        metadata=doc.metadata
                    )
                    results.append(result)
                
                return results
            else:
                # Fallback to regular similarity search
                docs = self.vector_store.similarity_search(query, k=k)
                
                results = []
                for doc in docs:
                    result = SearchResult(
                        content=doc.page_content,
                        score=1.0,  # Default score
                        source=doc.metadata.get('source', 'unknown'),
                        metadata=doc.metadata
                    )
                    results.append(result)
                
                return results
        
        except Exception as e:
            logger.error(f"Error in semantic search: {e}")
            return []
    
    def _combine_results(self, semantic_results: List[SearchResult], 
                        keyword_results: List[SearchResult]) -> List[SearchResult]:
        """
        Combine and normalize scores from different search methods
        
        Args:
            semantic_results: Results from semantic search
            keyword_results: Results from keyword search
        
        Returns:
            Combined results
        """
        # Normalize scores to [0, 1]
        if semantic_results:
            max_sem_score = max(r.score for r in semantic_results)
            for r in semantic_results:
                r.score = r.score / max_sem_score if max_sem_score > 0 else 0
        
        if keyword_results:
            max_kw_score = max(r.score for r in keyword_results)
            for r in keyword_results:
                r.score = r.score / max_kw_score if max_kw_score > 0 else 0
        
        # Combine results using content as key
        combined = {}
        
        for result in semantic_results:
            key = result.content[:100]  # Use first 100 chars as key
            combined[key] = SearchResult(
                content=result.content,
                score=result.score * self.semantic_weight,
                source=result.source,
                metadata=result.metadata
            )
        
        for result in keyword_results:
            key = result.content[:100]
            if key in combined:
                # Add keyword score to existing
                combined[key].score += result.score * self.keyword_weight
            else:
                # New result from keyword search
                combined[key] = SearchResult(
                    content=result.content,
                    score=result.score * self.keyword_weight,
                    source=result.source,
                    metadata=result.metadata
                )
        
        return list(combined.values())
    
    def _expand_query(self, query: str) -> str:
        """
        Expand query with synonyms and related terms
        
        Args:
            query: Original query
        
        Returns:
            Expanded query
        """
        # Simple synonym expansion (can be enhanced with WordNet or custom dictionary)
        expansions = {
            'cost': 'cost price expense',
            'method': 'method approach technique way',
            'problem': 'problem issue challenge',
            'result': 'result outcome finding',
            'improve': 'improve enhance optimize better',
            'reduce': 'reduce decrease minimize lower',
            'increase': 'increase raise boost enhance',
        }
        
        words = query.lower().split()
        expanded_words = []
        
        for word in words:
            expanded_words.append(word)
            if word in expansions:
                expanded_words.append(expansions[word])
        
        return ' '.join(expanded_words)
    
    def set_weights(self, semantic_weight: float, keyword_weight: float):
        """
        Update search weights
        
        Args:
            semantic_weight: Weight for semantic search
            keyword_weight: Weight for keyword search
        """
        total = semantic_weight + keyword_weight
        self.semantic_weight = semantic_weight / total
        self.keyword_weight = keyword_weight / total
        
        logger.info(f"Updated weights: semantic={self.semantic_weight:.2f}, keyword={self.keyword_weight:.2f}")


def create_hybrid_search(vector_store, documents: List[str], 
                        metadata: Optional[List[Dict]] = None,
                        semantic_weight: float = 0.7) -> HybridSearchEngine:
    """
    Convenience function to create hybrid search engine
    
    Args:
        vector_store: FAISS vector store
        documents: List of document texts
        metadata: Optional metadata
        semantic_weight: Weight for semantic search
    
    Returns:
        Configured HybridSearchEngine
    """
    engine = HybridSearchEngine(
        vector_store,
        semantic_weight=semantic_weight,
        keyword_weight=1.0 - semantic_weight
    )
    
    engine.build_index(documents, metadata)
    
    return engine
