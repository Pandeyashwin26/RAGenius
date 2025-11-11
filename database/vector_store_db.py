"""
Database-Integrated Vector Store

Enhanced vector store with database integration for metadata management.
"""
import os
import pickle
from typing import List, Dict, Optional
import numpy as np
import faiss
from openai import OpenAI
from pathlib import Path
import requests
import logging

from src.config import Config
from database.models import Document, DocumentChunk
from database.database import get_session_context

logger = logging.getLogger(__name__)


class DatabaseVectorStore:
    """Vector store with database integration"""
    
    def __init__(self, user_id: int = None, document_id: int = None, index_path: str = None):
        """
        Initialize database-integrated vector store
        
        Args:
            user_id: User ID for user-specific index
            document_id: Document ID for document-specific index
            index_path: Custom path to FAISS index
        """
        self.user_id = user_id
        self.document_id = document_id
        self.use_free_model = Config.USE_FREE_MODEL
        
        # Determine index path
        if index_path:
            self.index_path = Path(index_path)
        elif user_id:
            self.index_path = Path(f"data/users/user_{user_id}/faiss_index.pkl")
        elif document_id:
            self.index_path = Path(f"data/documents/doc_{document_id}/faiss_index.pkl")
        else:
            self.index_path = Path(Config.FAISS_INDEX_PATH)
        
        # Ensure directory exists
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize embedding client
        if self.use_free_model and Config.FREE_MODEL_PROVIDER == "openrouter":
            self.client = OpenAI(
                api_key=Config.OPENROUTER_API_KEY,
                base_url=Config.OPENROUTER_BASE_URL
            )
            self.embedding_model = Config.OPENROUTER_EMBEDDING_MODEL
            self.dimension = 1536
        elif self.use_free_model and Config.FREE_MODEL_PROVIDER == "ollama":
            self.client = None
            self.ollama_base_url = Config.OLLAMA_BASE_URL
            self.embedding_model = Config.OLLAMA_EMBEDDING_MODEL
            self.dimension = 768
        else:
            self.client = OpenAI(api_key=Config.OPENAI_API_KEY)
            self.embedding_model = Config.EMBEDDING_MODEL
            self.dimension = 1536
        
        self.index = None
        self.chunk_ids = []  # Maps FAISS index to database chunk IDs
        
        # Try to load existing index
        self.load_index()
    
    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text"""
        try:
            if self.use_free_model and Config.FREE_MODEL_PROVIDER == "ollama":
                response = requests.post(
                    f"{self.ollama_base_url}/api/embeddings",
                    json={"model": self.embedding_model, "prompt": text}
                )
                response.raise_for_status()
                return response.json()["embedding"]
            else:
                response = self.client.embeddings.create(
                    input=text,
                    model=self.embedding_model
                )
                return response.data[0].embedding
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise
    
    def generate_embeddings_batch(self, texts: List[str], batch_size: int = 100) -> List[List[float]]:
        """Generate embeddings in batches"""
        embeddings = []
        
        if self.use_free_model and Config.FREE_MODEL_PROVIDER == "ollama":
            for text in texts:
                try:
                    embeddings.append(self.generate_embedding(text))
                except Exception as e:
                    logger.error(f"Error generating embedding: {e}")
                    embeddings.append([0.0] * self.dimension)
        else:
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                try:
                    response = self.client.embeddings.create(
                        input=batch,
                        model=self.embedding_model
                    )
                    batch_embeddings = [data.embedding for data in response.data]
                    embeddings.extend(batch_embeddings)
                except Exception as e:
                    logger.error(f"Error in batch {i//batch_size}: {e}")
                    for text in batch:
                        try:
                            embeddings.append(self.generate_embedding(text))
                        except:
                            embeddings.append([0.0] * self.dimension)
        
        return embeddings
    
    def create_index_from_database(self, document_id: int = None) -> None:
        """
        Create FAISS index from database chunks
        
        Args:
            document_id: Specific document ID (optional, otherwise uses all user documents)
        """
        with get_session_context() as session:
            # Query chunks
            query = session.query(DocumentChunk).join(Document)
            
            if document_id:
                query = query.filter(Document.id == document_id)
            elif self.user_id:
                query = query.filter(Document.user_id == self.user_id)
            
            chunks = query.order_by(DocumentChunk.id).all()
            
            if not chunks:
                logger.warning("No chunks found in database")
                return
            
            # Generate embeddings
            texts = [chunk.content for chunk in chunks]
            logger.info(f"Generating embeddings for {len(texts)} chunks...")
            embeddings = self.generate_embeddings_batch(texts)
            
            # Create FAISS index
            embeddings_array = np.array(embeddings, dtype=np.float32)
            self.index = faiss.IndexFlatL2(self.dimension)
            self.index.add(embeddings_array)
            
            # Store chunk ID mapping
            self.chunk_ids = [chunk.id for chunk in chunks]
            
            # Update database with vector IDs
            for idx, chunk in enumerate(chunks):
                chunk.embedding_vector_id = idx
            
            session.commit()
            
            logger.info(f"Created FAISS index with {len(chunks)} chunks")
            
            # Save index
            self.save_index()
    
    def add_document_chunks(self, document_db_id: int) -> None:
        """
        Add chunks from a document to the index
        
        Args:
            document_db_id: Database ID of document
        """
        with get_session_context() as session:
            chunks = session.query(DocumentChunk)\
                .filter_by(document_id=document_db_id)\
                .order_by(DocumentChunk.chunk_index)\
                .all()
            
            if not chunks:
                logger.warning(f"No chunks found for document {document_db_id}")
                return
            
            # If no index exists, create one
            if self.index is None:
                self.index = faiss.IndexFlatL2(self.dimension)
                self.chunk_ids = []
            
            # Generate embeddings
            texts = [chunk.content for chunk in chunks]
            logger.info(f"Adding {len(texts)} chunks to index...")
            embeddings = self.generate_embeddings_batch(texts)
            
            # Add to FAISS
            embeddings_array = np.array(embeddings, dtype=np.float32)
            start_idx = self.index.ntotal
            self.index.add(embeddings_array)
            
            # Update chunk mapping and database
            for i, chunk in enumerate(chunks):
                vector_id = start_idx + i
                chunk.embedding_vector_id = vector_id
                self.chunk_ids.append(chunk.id)
            
            session.commit()
            
            logger.info(f"Added {len(chunks)} chunks. Total vectors: {self.index.ntotal}")
            
            # Save index
            self.save_index()
    
    def search(self, query: str, top_k: int = 5) -> List[Dict]:
        """
        Search for similar chunks
        
        Args:
            query: Search query
            top_k: Number of results
        
        Returns:
            List of chunk dictionaries with content and metadata
        """
        if self.index is None or self.index.ntotal == 0:
            logger.warning("Index is empty, attempting to load from database...")
            self.create_index_from_database()
            
            if self.index is None or self.index.ntotal == 0:
                return []
        
        # Generate query embedding
        query_embedding = self.generate_embedding(query)
        query_vector = np.array([query_embedding], dtype=np.float32)
        
        # Search
        top_k = min(top_k, self.index.ntotal)
        distances, indices = self.index.search(query_vector, top_k)
        
        # Retrieve chunks from database
        results = []
        with get_session_context() as session:
            for idx, distance in zip(indices[0], distances[0]):
                if idx < len(self.chunk_ids):
                    chunk_db_id = self.chunk_ids[idx]
                    chunk = session.query(DocumentChunk).filter_by(id=chunk_db_id).first()
                    
                    if chunk:
                        document = session.query(Document).filter_by(id=chunk.document_id).first()
                        
                        results.append({
                            'text': chunk.content,
                            'chunk_id': chunk.id,
                            'chunk_index': chunk.chunk_index,
                            'document_id': chunk.document_id,
                            'document_name': document.filename if document else 'Unknown',
                            'distance': float(distance),
                            'metadata': chunk.metadata or {}
                        })
        
        return results
    
    def save_index(self) -> None:
        """Save FAISS index and chunk mapping to disk"""
        if self.index is None:
            logger.warning("No index to save")
            return
        
        try:
            self.index_path.parent.mkdir(parents=True, exist_ok=True)
            
            data = {
                'index': faiss.serialize_index(self.index),
                'chunk_ids': self.chunk_ids,
                'dimension': self.dimension
            }
            
            with open(self.index_path, 'wb') as f:
                pickle.dump(data, f)
            
            logger.info(f"Saved index to {self.index_path}")
            
            # Update database with index path
            if self.document_id:
                with get_session_context() as session:
                    document = session.query(Document).filter_by(id=self.document_id).first()
                    if document:
                        document.faiss_index_path = str(self.index_path)
                        document.vector_dimension = self.dimension
                        session.commit()
        
        except Exception as e:
            logger.error(f"Error saving index: {e}")
    
    def load_index(self) -> bool:
        """Load FAISS index from disk"""
        if not self.index_path.exists():
            logger.info(f"No index found at {self.index_path}")
            return False
        
        try:
            with open(self.index_path, 'rb') as f:
                data = pickle.load(f)
            
            self.index = faiss.deserialize_index(data['index'])
            self.chunk_ids = data['chunk_ids']
            self.dimension = data.get('dimension', self.dimension)
            
            logger.info(f"Loaded index from {self.index_path} ({self.index.ntotal} vectors)")
            return True
        
        except Exception as e:
            logger.error(f"Error loading index: {e}")
            return False
    
    def delete_document_from_index(self, document_db_id: int) -> None:
        """
        Remove document chunks from index
        
        Note: FAISS doesn't support efficient deletion, so we rebuild the index
        
        Args:
            document_db_id: Database ID of document to remove
        """
        logger.info(f"Rebuilding index after deleting document {document_db_id}")
        
        # Get all chunks except from deleted document
        with get_session_context() as session:
            query = session.query(DocumentChunk).join(Document)
            
            if self.user_id:
                query = query.filter(Document.user_id == self.user_id)
            
            query = query.filter(DocumentChunk.document_id != document_db_id)
            chunks = query.all()
            
            if not chunks:
                # No chunks left, clear index
                self.index = None
                self.chunk_ids = []
                if self.index_path.exists():
                    self.index_path.unlink()
                return
            
            # Rebuild index
            texts = [chunk.content for chunk in chunks]
            embeddings = self.generate_embeddings_batch(texts)
            
            embeddings_array = np.array(embeddings, dtype=np.float32)
            self.index = faiss.IndexFlatL2(self.dimension)
            self.index.add(embeddings_array)
            
            self.chunk_ids = [chunk.id for chunk in chunks]
            
            # Update vector IDs
            for idx, chunk in enumerate(chunks):
                chunk.embedding_vector_id = idx
            
            session.commit()
            
            logger.info(f"Rebuilt index with {len(chunks)} chunks")
            self.save_index()
    
    def get_stats(self) -> Dict:
        """Get index statistics"""
        return {
            'total_vectors': self.index.ntotal if self.index else 0,
            'dimension': self.dimension,
            'index_path': str(self.index_path),
            'user_id': self.user_id,
            'document_id': self.document_id
        }
