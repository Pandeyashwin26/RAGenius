"""
Advanced Chunking Strategies

Semantic, hierarchical, and optimized chunking for better retrieval.
"""
import logging
from typing import List, Dict, Any, Optional, Tuple
from enum import Enum
from dataclasses import dataclass
import re

logger = logging.getLogger(__name__)


class ChunkingStrategy(Enum):
    """Chunking strategy types"""
    FIXED = "fixed"  # Fixed-size chunks
    SEMANTIC = "semantic"  # Topic-based chunks
    HIERARCHICAL = "hierarchical"  # Section-based chunks
    SENTENCE = "sentence"  # Sentence-based chunks


@dataclass
class Chunk:
    """Document chunk with metadata"""
    content: str
    start_index: int
    end_index: int
    chunk_id: int
    metadata: Dict[str, Any] = None
    parent_chunk_id: Optional[int] = None
    children_chunk_ids: Optional[List[int]] = None
    
    def __len__(self) -> int:
        return len(self.content)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'content': self.content,
            'start_index': self.start_index,
            'end_index': self.end_index,
            'chunk_id': self.chunk_id,
            'metadata': self.metadata or {},
            'parent_chunk_id': self.parent_chunk_id,
            'children_chunk_ids': self.children_chunk_ids or []
        }


class SemanticChunker:
    """Chunk documents based on semantic similarity"""
    
    def __init__(self, embed_function=None, similarity_threshold: float = 0.5):
        """
        Initialize semantic chunker
        
        Args:
            embed_function: Function to generate embeddings
            similarity_threshold: Threshold for semantic similarity
        """
        self.embed_function = embed_function
        self.similarity_threshold = similarity_threshold
    
    def chunk(self, text: str, max_chunk_size: int = 1000) -> List[Chunk]:
        """
        Chunk text based on semantic similarity
        
        Args:
            text: Input text
            max_chunk_size: Maximum chunk size in characters
        
        Returns:
            List of semantic chunks
        """
        # Split into sentences
        sentences = self._split_sentences(text)
        
        if not sentences:
            return []
        
        # If no embedding function, fall back to fixed chunking
        if not self.embed_function:
            return self._fixed_chunk(text, max_chunk_size)
        
        try:
            # Generate embeddings for each sentence
            embeddings = [self.embed_function(s) for s in sentences]
            
            # Group sentences by semantic similarity
            chunks = []
            current_chunk = [sentences[0]]
            current_start = 0
            chunk_id = 0
            
            for i in range(1, len(sentences)):
                # Calculate similarity with current chunk
                similarity = self._cosine_similarity(
                    embeddings[i],
                    embeddings[i-1]
                )
                
                # Check if should start new chunk
                should_split = (
                    similarity < self.similarity_threshold or
                    sum(len(s) for s in current_chunk) + len(sentences[i]) > max_chunk_size
                )
                
                if should_split:
                    # Create chunk from current sentences
                    chunk_text = " ".join(current_chunk)
                    chunk = Chunk(
                        content=chunk_text,
                        start_index=current_start,
                        end_index=current_start + len(chunk_text),
                        chunk_id=chunk_id,
                        metadata={'num_sentences': len(current_chunk)}
                    )
                    chunks.append(chunk)
                    
                    # Start new chunk
                    current_chunk = [sentences[i]]
                    current_start = current_start + len(chunk_text) + 1
                    chunk_id += 1
                else:
                    current_chunk.append(sentences[i])
            
            # Add final chunk
            if current_chunk:
                chunk_text = " ".join(current_chunk)
                chunk = Chunk(
                    content=chunk_text,
                    start_index=current_start,
                    end_index=current_start + len(chunk_text),
                    chunk_id=chunk_id,
                    metadata={'num_sentences': len(current_chunk)}
                )
                chunks.append(chunk)
            
            logger.info(f"Created {len(chunks)} semantic chunks")
            return chunks
        
        except Exception as e:
            logger.error(f"Error in semantic chunking: {e}")
            return self._fixed_chunk(text, max_chunk_size)
    
    def _split_sentences(self, text: str) -> List[str]:
        """Split text into sentences"""
        # Simple sentence splitting (can be improved with NLTK)
        sentences = re.split(r'[.!?]+\s+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def _cosine_similarity(self, vec1, vec2) -> float:
        """Calculate cosine similarity between vectors"""
        try:
            import numpy as np
            vec1 = np.array(vec1)
            vec2 = np.array(vec2)
            
            dot_product = np.dot(vec1, vec2)
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            return dot_product / (norm1 * norm2)
        except:
            return 0.0
    
    def _fixed_chunk(self, text: str, chunk_size: int) -> List[Chunk]:
        """Fallback to fixed-size chunking"""
        chunks = []
        chunk_id = 0
        
        for i in range(0, len(text), chunk_size):
            chunk_text = text[i:i + chunk_size]
            chunk = Chunk(
                content=chunk_text,
                start_index=i,
                end_index=i + len(chunk_text),
                chunk_id=chunk_id
            )
            chunks.append(chunk)
            chunk_id += 1
        
        return chunks


class HierarchicalChunker:
    """Chunk documents hierarchically (sections, subsections, paragraphs)"""
    
    def __init__(self):
        self.chunk_counter = 0
    
    def chunk(self, text: str, preserve_structure: bool = True) -> List[Chunk]:
        """
        Create hierarchical chunks
        
        Args:
            text: Input text
            preserve_structure: Whether to preserve document structure
        
        Returns:
            List of hierarchical chunks
        """
        self.chunk_counter = 0
        
        # Detect document structure
        sections = self._detect_sections(text)
        
        if not sections or not preserve_structure:
            # No clear structure, chunk by paragraphs
            return self._chunk_by_paragraphs(text)
        
        # Create hierarchical chunks
        all_chunks = []
        
        for section in sections:
            # Create parent chunk for section
            parent_chunk = self._create_chunk(
                section['content'],
                section['start'],
                section['end'],
                metadata={'level': 'section', 'title': section['title']}
            )
            
            # Create child chunks for subsections/paragraphs
            child_chunks = self._chunk_section(section['content'], parent_chunk.chunk_id)
            
            # Link parent and children
            parent_chunk.children_chunk_ids = [c.chunk_id for c in child_chunks]
            for child in child_chunks:
                child.parent_chunk_id = parent_chunk.chunk_id
            
            all_chunks.append(parent_chunk)
            all_chunks.extend(child_chunks)
        
        logger.info(f"Created {len(all_chunks)} hierarchical chunks")
        return all_chunks
    
    def _detect_sections(self, text: str) -> List[Dict[str, Any]]:
        """Detect sections in document"""
        sections = []
        
        # Look for common section patterns
        patterns = [
            r'^#+\s+(.+)$',  # Markdown headers
            r'^(\d+\.?\s+.+)$',  # Numbered sections
            r'^([A-Z][A-Z\s]+)$',  # ALL CAPS headers
        ]
        
        lines = text.split('\n')
        current_section = None
        current_start = 0
        
        for i, line in enumerate(lines):
            line_stripped = line.strip()
            
            # Check if line is a header
            is_header = False
            title = None
            
            for pattern in patterns:
                match = re.match(pattern, line_stripped)
                if match:
                    is_header = True
                    title = match.group(1)
                    break
            
            if is_header:
                # Save previous section
                if current_section:
                    sections.append(current_section)
                
                # Start new section
                current_section = {
                    'title': title,
                    'start': current_start,
                    'end': 0,
                    'content': ''
                }
                current_start = sum(len(l) + 1 for l in lines[:i])
            
            if current_section:
                current_section['content'] += line + '\n'
        
        # Add final section
        if current_section:
            current_section['end'] = len(text)
            sections.append(current_section)
        
        return sections
    
    def _chunk_section(self, text: str, parent_id: int) -> List[Chunk]:
        """Chunk a section into smaller parts"""
        paragraphs = text.split('\n\n')
        chunks = []
        current_pos = 0
        
        for para in paragraphs:
            para = para.strip()
            if para:
                chunk = self._create_chunk(
                    para,
                    current_pos,
                    current_pos + len(para),
                    metadata={'level': 'paragraph'},
                    parent_id=parent_id
                )
                chunks.append(chunk)
            
            current_pos += len(para) + 2
        
        return chunks
    
    def _chunk_by_paragraphs(self, text: str) -> List[Chunk]:
        """Simple paragraph-based chunking"""
        paragraphs = text.split('\n\n')
        chunks = []
        current_pos = 0
        
        for para in paragraphs:
            para = para.strip()
            if para:
                chunk = self._create_chunk(
                    para,
                    current_pos,
                    current_pos + len(para),
                    metadata={'level': 'paragraph'}
                )
                chunks.append(chunk)
            
            current_pos += len(para) + 2
        
        return chunks
    
    def _create_chunk(self, content: str, start: int, end: int,
                     metadata: Optional[Dict] = None,
                     parent_id: Optional[int] = None) -> Chunk:
        """Create a chunk with auto-incrementing ID"""
        chunk = Chunk(
            content=content,
            start_index=start,
            end_index=end,
            chunk_id=self.chunk_counter,
            metadata=metadata,
            parent_chunk_id=parent_id
        )
        self.chunk_counter += 1
        return chunk


class OverlapChunker:
    """Create chunks with overlapping content"""
    
    def __init__(self, chunk_size: int = 1000, overlap: int = 200):
        """
        Initialize overlap chunker
        
        Args:
            chunk_size: Size of each chunk
            overlap: Overlap between chunks
        """
        self.chunk_size = chunk_size
        self.overlap = overlap
    
    def chunk(self, text: str) -> List[Chunk]:
        """
        Create overlapping chunks
        
        Args:
            text: Input text
        
        Returns:
            List of overlapping chunks
        """
        chunks = []
        chunk_id = 0
        start = 0
        
        while start < len(text):
            # Calculate end position
            end = min(start + self.chunk_size, len(text))
            
            # Extract chunk
            chunk_text = text[start:end]
            
            # Find good break point (end of sentence)
            if end < len(text):
                # Look for sentence end
                last_period = chunk_text.rfind('.')
                last_question = chunk_text.rfind('?')
                last_exclaim = chunk_text.rfind('!')
                
                break_point = max(last_period, last_question, last_exclaim)
                
                if break_point > len(chunk_text) * 0.7:  # Only if found in last 30%
                    end = start + break_point + 1
                    chunk_text = text[start:end]
            
            # Create chunk
            chunk = Chunk(
                content=chunk_text,
                start_index=start,
                end_index=end,
                chunk_id=chunk_id,
                metadata={
                    'chunk_size': len(chunk_text),
                    'overlap': self.overlap if chunk_id > 0 else 0
                }
            )
            chunks.append(chunk)
            
            # Move to next chunk with overlap
            start = end - self.overlap
            chunk_id += 1
            
            # Prevent infinite loop
            if start >= len(text) - self.overlap:
                break
        
        logger.info(f"Created {len(chunks)} overlapping chunks")
        return chunks


def chunk_text(text: str, strategy: ChunkingStrategy = ChunkingStrategy.FIXED,
               chunk_size: int = 1000, overlap: int = 200,
               embed_function=None) -> List[Chunk]:
    """
    Convenience function to chunk text
    
    Args:
        text: Input text
        strategy: Chunking strategy to use
        chunk_size: Chunk size for fixed/overlap strategies
        overlap: Overlap for overlap strategy
        embed_function: Embedding function for semantic chunking
    
    Returns:
        List of chunks
    """
    if strategy == ChunkingStrategy.SEMANTIC:
        chunker = SemanticChunker(embed_function=embed_function)
        return chunker.chunk(text, max_chunk_size=chunk_size)
    
    elif strategy == ChunkingStrategy.HIERARCHICAL:
        chunker = HierarchicalChunker()
        return chunker.chunk(text)
    
    elif strategy == ChunkingStrategy.FIXED:
        chunker = OverlapChunker(chunk_size=chunk_size, overlap=0)
        return chunker.chunk(text)
    
    else:  # Default to overlap
        chunker = OverlapChunker(chunk_size=chunk_size, overlap=overlap)
        return chunker.chunk(text)


def optimize_chunks(chunks: List[Chunk], min_size: int = 100, max_size: int = 2000) -> List[Chunk]:
    """
    Optimize chunks by merging small ones and splitting large ones
    
    Args:
        chunks: List of chunks
        min_size: Minimum chunk size
        max_size: Maximum chunk size
    
    Returns:
        Optimized chunks
    """
    optimized = []
    current_chunk = None
    chunk_id = 0
    
    for chunk in chunks:
        chunk_len = len(chunk.content)
        
        if chunk_len > max_size:
            # Split large chunk
            if current_chunk:
                optimized.append(current_chunk)
                current_chunk = None
            
            # Split into smaller chunks
            text = chunk.content
            for i in range(0, len(text), max_size):
                sub_chunk = Chunk(
                    content=text[i:i + max_size],
                    start_index=chunk.start_index + i,
                    end_index=chunk.start_index + i + min(max_size, len(text) - i),
                    chunk_id=chunk_id,
                    metadata=chunk.metadata
                )
                optimized.append(sub_chunk)
                chunk_id += 1
        
        elif chunk_len < min_size:
            # Merge small chunks
            if current_chunk is None:
                current_chunk = Chunk(
                    content=chunk.content,
                    start_index=chunk.start_index,
                    end_index=chunk.end_index,
                    chunk_id=chunk_id,
                    metadata=chunk.metadata
                )
            else:
                # Merge with current
                current_chunk.content += " " + chunk.content
                current_chunk.end_index = chunk.end_index
            
            # If merged chunk is big enough, add it
            if len(current_chunk.content) >= min_size:
                optimized.append(current_chunk)
                current_chunk = None
                chunk_id += 1
        
        else:
            # Normal size chunk
            if current_chunk:
                optimized.append(current_chunk)
                current_chunk = None
                chunk_id += 1
            
            chunk.chunk_id = chunk_id
            optimized.append(chunk)
            chunk_id += 1
    
    # Add remaining chunk
    if current_chunk:
        optimized.append(current_chunk)
    
    logger.info(f"Optimized {len(chunks)} chunks to {len(optimized)} chunks")
    return optimized
