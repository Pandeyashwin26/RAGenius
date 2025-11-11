"""
Vector store module for RAGenius
Handles FAISS vector database operations, embeddings, and similarity search
"""
import os
import pickle
from typing import List, Dict, Optional
import numpy as np
import faiss
from openai import OpenAI
from pathlib import Path
import requests
from src.config import Config


class VectorStore:
    """Manages FAISS vector database and embeddings"""
    
    def __init__(self, index_path: str = None):
        """
        Initialize vector store
        
        Args:
            index_path: Path to save/load FAISS index
        """
        self.index_path = index_path or Config.FAISS_INDEX_PATH
        self.use_free_model = Config.USE_FREE_MODEL
        
        # Initialize appropriate client
        if self.use_free_model and Config.FREE_MODEL_PROVIDER == "openrouter":
            # OpenRouter uses OpenAI-compatible API
            self.client = OpenAI(
                api_key=Config.OPENROUTER_API_KEY,
                base_url=Config.OPENROUTER_BASE_URL
            )
            self.embedding_model = Config.OPENROUTER_EMBEDDING_MODEL
            self.dimension = 1536  # text-embedding-3-small dimension
        elif self.use_free_model and Config.FREE_MODEL_PROVIDER == "ollama":
            self.client = None  # Ollama uses requests
            self.ollama_base_url = Config.OLLAMA_BASE_URL
            self.embedding_model = Config.OLLAMA_EMBEDDING_MODEL
            self.dimension = 768  # nomic-embed-text dimension
        else:
            self.client = OpenAI(api_key=Config.OPENAI_API_KEY)
            self.embedding_model = Config.EMBEDDING_MODEL
            self.dimension = 1536  # text-embedding-3-small dimension
        
        self.index = None
        self.chunks = []
        
        # Try to load existing index
        self.load_index()
    
    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector as list of floats
        """
        try:
            if self.use_free_model and Config.FREE_MODEL_PROVIDER == "ollama":
                # Use Ollama
                response = requests.post(
                    f"{self.ollama_base_url}/api/embeddings",
                    json={"model": self.embedding_model, "prompt": text}
                )
                response.raise_for_status()
                return response.json()["embedding"]
            else:
                # Use OpenAI or OpenRouter (both use same API format)
                response = self.client.embeddings.create(
                    input=text,
                    model=self.embedding_model
                )
                return response.data[0].embedding
        except Exception as e:
            raise ValueError(f"Error generating embedding: {str(e)}")
    
    def generate_embeddings_batch(self, texts: List[str], batch_size: int = 100) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in batches
        
        Args:
            texts: List of texts to embed
            batch_size: Number of texts per batch
            
        Returns:
            List of embedding vectors
        """
        embeddings = []
        
        if self.use_free_model and Config.FREE_MODEL_PROVIDER == "ollama":
            # Ollama processes one at a time
            for text in texts:
                try:
                    embeddings.append(self.generate_embedding(text))
                except Exception as e:
                    print(f"Error generating embedding: {str(e)}")
                    embeddings.append([0.0] * self.dimension)
        else:
            # OpenAI and OpenRouter batch processing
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
                    print(f"Error in batch {i//batch_size}: {str(e)}")
                    # Generate embeddings one by one for failed batch
                    for text in batch:
                        try:
                            embeddings.append(self.generate_embedding(text))
                        except:
                            embeddings.append([0.0] * self.dimension)
        
        return embeddings
    
    def create_index(self, chunks: List[Dict]) -> None:
        """
        Create FAISS index from document chunks
        
        Args:
            chunks: List of chunk dictionaries with text and metadata
        """
        if not chunks:
            raise ValueError("No chunks provided to create index")
        
        # Extract texts
        texts = [chunk["text"] for chunk in chunks]
        
        # Generate embeddings
        print(f"Generating embeddings for {len(texts)} chunks...")
        embeddings = self.generate_embeddings_batch(texts)
        
        # Convert to numpy array
        embeddings_array = np.array(embeddings, dtype=np.float32)
        
        # Create FAISS index
        self.dimension = embeddings_array.shape[1]
        self.index = faiss.IndexFlatL2(self.dimension)
        self.index.add(embeddings_array)
        
        # Store chunks
        self.chunks = chunks
        
        print(f"Created FAISS index with {len(chunks)} chunks")
    
    def add_chunks(self, new_chunks: List[Dict]) -> None:
        """
        Add new chunks to existing index
        
        Args:
            new_chunks: List of new chunk dictionaries
        """
        if not new_chunks:
            return
        
        # If no index exists, create one
        if self.index is None:
            self.create_index(new_chunks)
            return
        
        # Extract texts
        texts = [chunk["text"] for chunk in new_chunks]
        
        # Generate embeddings
        print(f"Generating embeddings for {len(texts)} new chunks...")
        embeddings = self.generate_embeddings_batch(texts)
        
        # Convert to numpy array
        embeddings_array = np.array(embeddings, dtype=np.float32)
        
        # Add to index
        self.index.add(embeddings_array)
        
        # Update chunk IDs
        start_id = len(self.chunks)
        for i, chunk in enumerate(new_chunks):
            chunk["chunk_id"] = start_id + i
        
        # Add to chunks list
        self.chunks.extend(new_chunks)
        
        print(f"Added {len(new_chunks)} chunks. Total: {len(self.chunks)}")
    
    def search(self, query: str, top_k: int = None) -> List[Dict]:
        """
        Search for similar chunks using query
        
        Args:
            query: Search query
            top_k: Number of results to return (default from config)
            
        Returns:
            List of most similar chunks with similarity scores
        """
        if self.index is None or len(self.chunks) == 0:
            raise ValueError("No index available. Please create or load an index first.")
        
        top_k = top_k or Config.TOP_K_RESULTS
        top_k = min(top_k, len(self.chunks))  # Don't exceed available chunks
        
        # Generate query embedding
        query_embedding = self.generate_embedding(query)
        query_vector = np.array([query_embedding], dtype=np.float32)
        
        # Search
        distances, indices = self.index.search(query_vector, top_k)
        
        # Prepare results
        results = []
        for i, idx in enumerate(indices[0]):
            if idx < len(self.chunks):
                chunk = self.chunks[idx].copy()
                chunk["similarity_score"] = float(1 / (1 + distances[0][i]))  # Convert distance to similarity
                chunk["distance"] = float(distances[0][i])
                results.append(chunk)
        
        return results
    
    def save_index(self, path: str = None) -> None:
        """
        Save FAISS index and chunks to disk
        
        Args:
            path: Path to save index (default from config)
        """
        if self.index is None:
            print("No index to save")
            return
        
        save_path = path or self.index_path
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Save FAISS index
        faiss.write_index(self.index, f"{save_path}.faiss")
        
        # Save chunks
        with open(f"{save_path}.pkl", "wb") as f:
            pickle.dump(self.chunks, f)
        
        print(f"Saved index to {save_path}")
    
    def load_index(self, path: str = None) -> bool:
        """
        Load FAISS index and chunks from disk
        
        Args:
            path: Path to load index from (default from config)
            
        Returns:
            True if loaded successfully, False otherwise
        """
        load_path = path or self.index_path
        index_file = f"{load_path}.faiss"
        chunks_file = f"{load_path}.pkl"
        
        if not os.path.exists(index_file) or not os.path.exists(chunks_file):
            print("No existing index found")
            return False
        
        try:
            # Load FAISS index
            self.index = faiss.read_index(index_file)
            
            # Load chunks
            with open(chunks_file, "rb") as f:
                self.chunks = pickle.load(f)
            
            print(f"Loaded index with {len(self.chunks)} chunks")
            return True
        except Exception as e:
            print(f"Error loading index: {str(e)}")
            return False
    
    def clear_index(self) -> None:
        """Clear the current index and chunks"""
        self.index = None
        self.chunks = []
        print("Index cleared")
    
    def get_stats(self) -> Dict:
        """
        Get statistics about the vector store
        
        Returns:
            Dictionary with statistics
        """
        return {
            "total_chunks": len(self.chunks),
            "index_exists": self.index is not None,
            "dimension": self.dimension,
            "embedding_model": self.embedding_model,
            "unique_documents": len(set(chunk.get("metadata", {}).get("filename", "") for chunk in self.chunks))
        }
