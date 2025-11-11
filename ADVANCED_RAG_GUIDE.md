# Advanced RAG Features - Complete Guide

Welcome to the **Advanced RAG** capabilities in RAGenius! This guide covers all advanced features that take your RAG system to the next level.

## Table of Contents

1. [Overview](#overview)
2. [Conversation Memory](#conversation-memory)
3. [Hybrid Search](#hybrid-search)
4. [Advanced Chunking](#advanced-chunking)
5. [Answer Quality Assessment](#answer-quality-assessment)
6. [Installation & Setup](#installation--setup)
7. [Integration Examples](#integration-examples)
8. [Best Practices](#best-practices)
9. [Performance Tuning](#performance-tuning)

---

## Overview

The Advanced RAG module provides 5 powerful capabilities:

| Feature | Description | Key Benefits |
|---------|-------------|--------------|
| **Conversation Memory** | Context-aware conversations with history tracking | Natural follow-up questions, coherent dialogues |
| **Hybrid Search** | FAISS semantic + BM25 keyword + re-ranking | Better retrieval, handles diverse queries |
| **Advanced Chunking** | Semantic, hierarchical, and optimized chunking | Improved context, better boundaries |
| **Answer Quality** | Confidence scoring, source attribution, fact verification | Trustworthy answers, citation support |

### Quick Start

```python
from advanced_rag import (
    ConversationMemory,
    HybridSearchEngine,
    chunk_text,
    assess_answer_quality,
    ChunkingStrategy
)

# Enable all advanced features
conversation_memory = ConversationMemory(db_manager)
hybrid_search = HybridSearchEngine(vector_store)
```

---

## Conversation Memory

Track conversation history and enable context-aware follow-up questions.

### Features

- ✅ **Conversation History**: Store and retrieve past Q&A pairs
- ✅ **Context Building**: Automatically include relevant previous turns
- ✅ **Follow-up Detection**: Identify when users ask follow-up questions
- ✅ **Reference Resolution**: "What about that?" → understands "that"
- ✅ **Pattern Analysis**: Analyze user behavior and preferences

### Basic Usage

```python
from advanced_rag import ConversationMemory
from database import DatabaseManager

# Initialize
db = DatabaseManager()
memory = ConversationMemory(db, max_turns=10, max_age_hours=24)

# Add conversation turn
turn_id = memory.add_turn(
    user_id="user123",
    question="What is machine learning?",
    answer="Machine learning is a subset of AI...",
    sources=["ml_intro.pdf"],
    metadata={"session_id": "abc123"}
)

# Build context for follow-up question
context = memory.build_context_prompt(
    user_id="user123",
    current_question="How does it differ from deep learning?",
    include_turns=3  # Include last 3 turns
)

# Detect if question is a follow-up
follow_up_info = memory.detect_follow_up(
    user_id="user123",
    question="What about that in practice?"
)

if follow_up_info['is_follow_up']:
    print(f"Confidence: {follow_up_info['confidence']:.2f}")
    print(f"Previous context: {follow_up_info['previous_context']}")
```

### Context-Aware RAG

```python
def query_with_memory(user_id: str, question: str):
    # Check if follow-up
    follow_up = memory.detect_follow_up(user_id, question)
    
    if follow_up['is_follow_up']:
        # Build context from previous conversation
        context = memory.build_context_prompt(user_id, question)
        
        # Use context in prompt
        enhanced_prompt = f"{context}\n\nPlease answer considering the above conversation."
        
        # Query RAG with enhanced prompt
        answer = rag_engine.query(enhanced_prompt)
    else:
        # Fresh query
        answer = rag_engine.query(question)
    
    # Store conversation
    memory.add_turn(user_id, question, answer, sources=answer.get('sources', []))
    
    return answer
```

### Conversation Analysis

```python
# Get conversation summary
summary = memory.summarize_conversation("user123")
print(f"Total turns: {summary['total_turns']}")
print(f"Topics: {', '.join(summary['topics'])}")
print(f"Duration: {summary['duration_minutes']} minutes")

# Analyze user patterns
from advanced_rag import ConversationAnalyzer

analyzer = ConversationAnalyzer(db)
patterns = analyzer.analyze_user_patterns("user123", days=30)

print(f"Average question length: {patterns['avg_question_length']:.1f} words")
print(f"Most active hour: {patterns['most_active_hour']}:00")
print(f"Queries per day: {patterns['queries_per_day']:.2f}")
```

---

## Hybrid Search

Combine semantic (FAISS) and keyword (BM25) search with optional re-ranking.

### Features

- ✅ **FAISS Semantic Search**: Dense vector similarity
- ✅ **BM25 Keyword Search**: Sparse keyword matching
- ✅ **Configurable Weights**: Adjust semantic vs keyword balance
- ✅ **Cross-Encoder Re-ranking**: Neural re-ranking with transformers
- ✅ **Query Expansion**: Automatic synonym expansion

### Architecture

```
Query → [Semantic Search (FAISS)] → Top K results
     ↓  [Keyword Search (BM25)]  → Top K results
     ↓
     → [Score Normalization] → Weighted combination
     → [Deduplication] → Unique results
     → [Cross-Encoder Re-ranking] → Final top K results
```

### Basic Usage

```python
from advanced_rag import HybridSearchEngine, create_hybrid_search

# Method 1: Factory function
hybrid_search = create_hybrid_search(
    vector_store=vector_store,
    documents=documents,
    metadata=metadata,
    semantic_weight=0.7  # 70% semantic, 30% keyword
)

# Method 2: Manual setup
hybrid_search = HybridSearchEngine(
    vector_store=vector_store,
    semantic_weight=0.7,
    keyword_weight=0.3
)
hybrid_search.build_index(documents, metadata)

# Perform hybrid search
results = hybrid_search.search(
    query="What is the cost reduction method?",
    top_k=5,
    use_reranking=True,  # Enable cross-encoder re-ranking
    expand_query=True    # Enable query expansion
)

# Process results
for result in results:
    print(f"Score: {result.score:.3f}")
    print(f"Source: {result.source}")
    print(f"Content: {result.content[:200]}...")
    print("---")
```

### Weight Optimization

```python
# Experiment with different weights
test_queries = [
    "machine learning algorithms",
    "data preprocessing steps",
    "model evaluation metrics"
]

for semantic_weight in [0.5, 0.6, 0.7, 0.8]:
    keyword_weight = 1.0 - semantic_weight
    
    hybrid_search.set_weights(semantic_weight, keyword_weight)
    
    results = hybrid_search.search(test_queries[0], top_k=5)
    print(f"Weights: {semantic_weight:.1f}/{keyword_weight:.1f}")
    print(f"Top result: {results[0].source} (score: {results[0].score:.3f})")
```

### Performance Tips

```python
# For keyword-heavy queries (exact terms important)
hybrid_search.set_weights(semantic_weight=0.4, keyword_weight=0.6)

# For semantic queries (meaning important)
hybrid_search.set_weights(semantic_weight=0.8, keyword_weight=0.2)

# Disable re-ranking for speed
results = hybrid_search.search(query, use_reranking=False)

# Use query expansion for short queries
results = hybrid_search.search(query, expand_query=len(query.split()) < 5)
```

---

## Advanced Chunking

Smart document chunking strategies for better retrieval.

### Strategies

| Strategy | Best For | Chunk Size | Preserves Structure |
|----------|----------|------------|---------------------|
| **Fixed** | General purpose, simple docs | Configurable | ❌ |
| **Semantic** | Topic-focused docs | Variable | ✅ |
| **Hierarchical** | Structured docs (papers, manuals) | Variable | ✅✅ |
| **Overlap** | High precision needed | Configurable | ⚠️ |

### Usage

```python
from advanced_rag import chunk_text, ChunkingStrategy

# Read document
with open("document.txt") as f:
    text = f.read()

# 1. Fixed-size chunks
chunks = chunk_text(
    text,
    strategy=ChunkingStrategy.FIXED,
    chunk_size=1000,
    overlap=0
)

# 2. Semantic chunks (topic-based)
chunks = chunk_text(
    text,
    strategy=ChunkingStrategy.SEMANTIC,
    chunk_size=1000,
    embed_function=lambda x: embeddings.embed_query(x)
)

# 3. Hierarchical chunks (sections)
chunks = chunk_text(
    text,
    strategy=ChunkingStrategy.HIERARCHICAL
)

# 4. Overlapping chunks (sliding window)
chunks = chunk_text(
    text,
    strategy=ChunkingStrategy.FIXED,
    chunk_size=1000,
    overlap=200  # 200 char overlap
)

# Inspect chunks
for chunk in chunks:
    print(f"Chunk {chunk.chunk_id}:")
    print(f"  Size: {len(chunk)} chars")
    print(f"  Position: {chunk.start_index}-{chunk.end_index}")
    if chunk.metadata:
        print(f"  Metadata: {chunk.metadata}")
```

### Advanced: Hierarchical Chunking

```python
from advanced_rag import HierarchicalChunker

chunker = HierarchicalChunker()
chunks = chunker.chunk(text, preserve_structure=True)

# Find parent-child relationships
for chunk in chunks:
    if chunk.parent_chunk_id is not None:
        print(f"Child chunk {chunk.chunk_id} → Parent {chunk.parent_chunk_id}")
    
    if chunk.children_chunk_ids:
        print(f"Parent chunk {chunk.chunk_id} has {len(chunk.children_chunk_ids)} children")

# Retrieve with context
def retrieve_with_parents(query, top_k=3):
    # Search child chunks
    results = hybrid_search.search(query, top_k=top_k)
    
    # Add parent context
    enhanced_results = []
    for result in results:
        chunk_id = result.chunk_id
        chunk = chunks[chunk_id]
        
        # Include parent chunk for context
        if chunk.parent_chunk_id is not None:
            parent = chunks[chunk.parent_chunk_id]
            result.content = f"{parent.content}\n\n{result.content}"
        
        enhanced_results.append(result)
    
    return enhanced_results
```

### Chunk Optimization

```python
from advanced_rag import optimize_chunks

# Create chunks
chunks = chunk_text(text, strategy=ChunkingStrategy.SEMANTIC)

# Optimize: merge small, split large
optimized = optimize_chunks(
    chunks,
    min_size=100,   # Merge chunks < 100 chars
    max_size=2000   # Split chunks > 2000 chars
)

print(f"Original: {len(chunks)} chunks")
print(f"Optimized: {len(optimized)} chunks")
```

---

## Answer Quality Assessment

Measure answer quality with confidence scoring, source attribution, and fact verification.

### Features

- ✅ **Confidence Scoring**: Overall answer confidence (0-1)
- ✅ **Source Attribution**: Map answer segments to sources
- ✅ **Fact Verification**: Verify claims against sources
- ✅ **Hallucination Detection**: Flag unsupported claims
- ✅ **Citation Generation**: APA/MLA style citations

### Basic Usage

```python
from advanced_rag import assess_answer_quality

# Generate answer
answer = "Machine learning is a subset of AI that enables systems to learn from data. According to recent studies, it has shown 95% accuracy in image recognition."

sources = [
    {
        'content': 'Machine learning allows computers to learn without being explicitly programmed...',
        'source': 'ml_intro.pdf',
        'page': 5
    },
    {
        'content': 'Image recognition accuracy has improved significantly...',
        'source': 'vision_paper.pdf',
        'page': 12
    }
]

retrieval_scores = [0.85, 0.72]  # FAISS similarity scores

# Assess quality
quality = assess_answer_quality(
    answer=answer,
    sources=sources,
    retrieval_scores=retrieval_scores,
    embed_function=lambda x: embeddings.embed_query(x)
)

# Review results
print(f"Overall Score: {quality['overall_score']:.2f}")
print(f"Confidence: {quality['confidence']:.2f}")
print(f"Verification: {quality['verification_score']:.2f}")
print(f"Attribution: {quality['attribution_score']:.2f}")

if quality['warnings']:
    print("Warnings:")
    for warning in quality['warnings']:
        print(f"  - {warning}")
```

### Detailed Assessment

```python
from advanced_rag import AnswerQualityAssessor

assessor = AnswerQualityAssessor(
    embed_function=lambda x: embeddings.embed_query(x),
    strict_mode=True  # Stricter verification rules
)

quality_score = assessor.assess_answer(answer, sources, retrieval_scores)

# Access individual components
print("\n=== Quality Breakdown ===")
print(f"Confidence: {quality_score.confidence:.2f}")
print(f"Completeness: {quality_score.completeness:.2f}")
print(f"Attribution: {quality_score.attribution_score:.2f}")
print(f"Verification: {quality_score.verification_score:.2f}")

# Get citations
citations = assessor.source_attributor.attribute_sources(answer, sources)
citation_text = assessor.source_attributor.generate_citations(citations, style="apa")
print(f"\nCitations: {citation_text}")

# Verify facts
verification = assessor.fact_verifier.verify_answer(answer, sources)
print(f"\nVerified claims: {len(verification['verified_claims'])}/{verification['total_claims']}")
if verification['unverified_claims']:
    print("Unverified claims:")
    for claim in verification['unverified_claims']:
        print(f"  - {claim}")
```

### Integration with RAG

```python
def enhanced_rag_query(question: str):
    # Retrieve documents
    results = hybrid_search.search(question, top_k=5, use_reranking=True)
    
    # Extract sources
    sources = [
        {
            'content': r.content,
            'source': r.source,
            'page': r.metadata.get('page')
        }
        for r in results
    ]
    
    retrieval_scores = [r.score for r in results]
    
    # Generate answer with LLM
    answer = generate_answer(question, sources)
    
    # Assess quality
    quality = assess_answer_quality(
        answer=answer,
        sources=sources,
        retrieval_scores=retrieval_scores
    )
    
    # Add quality info to response
    return {
        'answer': answer,
        'sources': sources,
        'quality': quality,
        'confidence': quality['confidence'],
        'warnings': quality['warnings']
    }
```

---

## Installation & Setup

### 1. Install Dependencies

```bash
# Core dependencies (required)
pip install openai langchain faiss-cpu numpy

# Advanced RAG dependencies
pip install sentence-transformers pymupdf Pillow pytesseract

# Optional: For OCR support
# Windows: Download and install Tesseract from https://github.com/UB-Mannheim/tesseract/wiki
# Linux: sudo apt-get install tesseract-ocr
# Mac: brew install tesseract
```

### 2. Initialize Components

```python
from database import DatabaseManager
from src.vector_store import VectorStore
from advanced_rag import *

# Initialize database
db = DatabaseManager()

# Initialize vector store
vector_store = VectorStore()

# Initialize advanced features
conversation_memory = ConversationMemory(db)
hybrid_search = HybridSearchEngine(vector_store)
```

### 3. Verify Installation

```python
# Test conversation memory
turn_id = conversation_memory.add_turn(
    user_id="test",
    question="Test question",
    answer="Test answer"
)
print(f"✓ Conversation memory working (turn {turn_id})")

# Test hybrid search
results = hybrid_search.search("test query", top_k=1)
print(f"✓ Hybrid search working ({len(results)} results)")

# Test chunking
chunks = chunk_text("Test document text", strategy=ChunkingStrategy.FIXED)
print(f"✓ Chunking working ({len(chunks)} chunks)")

# Test quality assessment
quality = assess_answer_quality("Test answer", [{'content': 'Test', 'source': 'test'}])
print(f"✓ Quality assessment working (score: {quality['overall_score']:.2f})")
```

---

## Integration Examples

### Example 1: Complete Enhanced RAG

```python
class EnhancedRAG:
    def __init__(self):
        self.db = DatabaseManager()
        self.vector_store = VectorStore()
        self.memory = ConversationMemory(self.db)
        self.hybrid_search = create_hybrid_search(
            self.vector_store,
            documents=[],
            metadata=[]
        )
    
    def query(self, user_id: str, question: str):
        # 1. Check for follow-up
        follow_up = self.memory.detect_follow_up(user_id, question)
        
        # 2. Build context if needed
        if follow_up['is_follow_up']:
            context = self.memory.build_context_prompt(user_id, question)
            enhanced_question = f"{context}\n\n{question}"
        else:
            enhanced_question = question
        
        # 3. Hybrid search
        results = self.hybrid_search.search(
            enhanced_question,
            top_k=5,
            use_reranking=True
        )
        
        # 4. Generate answer
        sources = [{'content': r.content, 'source': r.source} for r in results]
        answer = self._generate_answer(enhanced_question, sources)
        
        # 5. Assess quality
        quality = assess_answer_quality(
            answer,
            sources,
            retrieval_scores=[r.score for r in results]
        )
        
        # 6. Store conversation
        self.memory.add_turn(user_id, question, answer, sources=[s['source'] for s in sources])
        
        # 7. Return enhanced response
        return {
            'answer': answer,
            'sources': sources,
            'quality': quality,
            'is_follow_up': follow_up['is_follow_up']
        }
```

### Example 2: Document Processing Pipeline

```python
def process_document_advanced(file_path: str):
    # 1. Read document
    with open(file_path) as f:
        text = f.read()
    
    # 2. Choose chunking strategy based on content
    if "section" in text.lower() or "#" in text:
        strategy = ChunkingStrategy.HIERARCHICAL
    else:
        strategy = ChunkingStrategy.SEMANTIC
    
    # 3. Chunk with strategy
    chunks = chunk_text(
        text,
        strategy=strategy,
        chunk_size=1000,
        embed_function=lambda x: embeddings.embed_query(x)
    )
    
    # 4. Optimize chunks
    chunks = optimize_chunks(chunks, min_size=100, max_size=2000)
    
    # 5. Build hybrid search index
    documents = [chunk.content for chunk in chunks]
    metadata = [chunk.metadata or {} for chunk in chunks]
    
    hybrid_search.build_index(documents, metadata)
    
    print(f"Processed {file_path}: {len(chunks)} chunks indexed")
```

---

## Best Practices

### Conversation Memory

1. **Set appropriate time windows**: Default 24 hours works for most cases
2. **Limit conversation turns**: 10 turns prevents context overload
3. **Clear old conversations**: Periodically clean up old history
4. **Use metadata**: Store session IDs, timestamps for better tracking

### Hybrid Search

1. **Tune weights per domain**:
   - Technical docs: 50/50 semantic/keyword
   - Natural language: 70/30 semantic/keyword
   - Code search: 30/70 semantic/keyword

2. **Use re-ranking selectively**: Enable for important queries only (slower)
3. **Query expansion for short queries**: Helps with 1-2 word queries
4. **Monitor performance**: Track search latency and adjust

### Chunking

1. **Match strategy to content**:
   - Structured docs (papers, manuals) → Hierarchical
   - Topic-focused content → Semantic
   - General content → Fixed or Overlap

2. **Optimize chunk sizes**:
   - Embedding model context: 512-1024 chars
   - LLM context: 1000-2000 chars

3. **Use overlap for precision**: 20-30% overlap recommended

### Answer Quality

1. **Set quality thresholds**: Reject answers with confidence < 0.5
2. **Display warnings to users**: Show unverified claims
3. **Cite sources**: Always provide attribution
4. **Monitor hallucinations**: Track and log for improvement

---

## Performance Tuning

### Speed Optimization

```python
# 1. Disable expensive features for speed
results = hybrid_search.search(
    query,
    use_reranking=False,  # Saves ~200ms
    expand_query=False    # Saves ~50ms
)

# 2. Reduce top_k
results = hybrid_search.search(query, top_k=3)  # Instead of 10

# 3. Use fixed chunking
chunks = chunk_text(text, strategy=ChunkingStrategy.FIXED)  # Fastest

# 4. Skip quality assessment for low-stakes queries
if is_important_query:
    quality = assess_answer_quality(answer, sources)
```

### Quality Optimization

```python
# 1. Enable all quality features
results = hybrid_search.search(
    query,
    top_k=10,  # More candidates
    use_reranking=True,  # Better ranking
    expand_query=True  # Better recall
)

# 2. Use semantic chunking
chunks = chunk_text(
    text,
    strategy=ChunkingStrategy.SEMANTIC,
    embed_function=embed_fn
)

# 3. Strict fact verification
assessor = AnswerQualityAssessor(strict_mode=True)
quality = assessor.assess_answer(answer, sources)

# 4. Include conversation context
context = memory.build_context_prompt(user_id, question, include_turns=5)
```

### Memory Optimization

```python
# 1. Limit conversation history
memory = ConversationMemory(db, max_turns=5, max_age_hours=12)

# 2. Clear old conversations periodically
from datetime import datetime, timedelta

cutoff = datetime.now() - timedelta(days=7)
# Delete conversations older than 7 days (implement in DB)

# 3. Use smaller chunk sizes
chunks = chunk_text(text, chunk_size=500)  # Instead of 1000
```

---

## Troubleshooting

### Common Issues

**Issue**: "sentence-transformers not found"
```python
# Solution: Install or use without re-ranking
pip install sentence-transformers

# Or disable re-ranking:
results = hybrid_search.search(query, use_reranking=False)
```

**Issue**: Low confidence scores
```python
# Solution 1: Add more source documents
results = hybrid_search.search(query, top_k=10)  # More sources

# Solution 2: Improve chunking
chunks = chunk_text(text, strategy=ChunkingStrategy.SEMANTIC)

# Solution 3: Use query expansion
results = hybrid_search.search(query, expand_query=True)
```

**Issue**: Hallucination detection too strict
```python
# Solution: Disable strict mode
assessor = AnswerQualityAssessor(strict_mode=False)
```

---

## Next Steps

1. **Try the features**: Start with conversation memory and hybrid search
2. **Experiment with weights**: Find optimal balance for your domain
3. **Monitor quality metrics**: Track confidence and verification scores
4. **Integrate gradually**: Add features one at a time
5. **Provide feedback**: Report issues and suggest improvements

For more help, see:
- [API Documentation](API_DOCUMENTATION.md)
- [Integration Examples](advanced_rag/integration_example.py)
- [GitHub Issues](https://github.com/yourusername/RAGenius/issues)

---

**Built with ❤️ for better RAG systems**
