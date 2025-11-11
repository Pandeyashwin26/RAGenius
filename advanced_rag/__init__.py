"""
Advanced RAG Capabilities

Enhanced features for RAGenius including conversation memory,
hybrid search, advanced chunking, and answer quality improvements.
"""

from advanced_rag.conversation_memory import (
    ConversationMemory,
    ConversationTurn,
    ConversationAnalyzer,
    get_conversation_context
)

from advanced_rag.hybrid_search import (
    HybridSearchEngine,
    BM25Retriever,
    CrossEncoderReranker,
    SearchResult,
    create_hybrid_search
)

from advanced_rag.chunking import (
    SemanticChunker,
    HierarchicalChunker,
    OverlapChunker,
    ChunkingStrategy,
    Chunk,
    chunk_text,
    optimize_chunks
)

from advanced_rag.answer_quality import (
    AnswerQualityAssessor,
    ConfidenceScorer,
    SourceAttributor,
    FactVerifier,
    QualityScore,
    Citation,
    assess_answer_quality
)

__all__ = [
    # Conversation Memory
    'ConversationMemory',
    'ConversationTurn',
    'ConversationAnalyzer',
    'get_conversation_context',
    
    # Hybrid Search
    'HybridSearchEngine',
    'BM25Retriever',
    'CrossEncoderReranker',
    'SearchResult',
    'create_hybrid_search',
    
    # Chunking
    'SemanticChunker',
    'HierarchicalChunker',
    'OverlapChunker',
    'ChunkingStrategy',
    'Chunk',
    'chunk_text',
    'optimize_chunks',
    
    # Answer Quality
    'AnswerQualityAssessor',
    'ConfidenceScorer',
    'SourceAttributor',
    'FactVerifier',
    'QualityScore',
    'Citation',
    'assess_answer_quality',
]
