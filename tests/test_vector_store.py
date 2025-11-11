"""
Tests for VectorStore class
"""
import pytest
import numpy as np
from unittest.mock import MagicMock, patch
from src.vector_store import VectorStore


class TestVectorStore:
    """Test suite for VectorStore"""
    
    def test_init(self, mocker, mock_config, temp_dir):
        """Test VectorStore initialization"""
        mocker.patch('src.vector_store.OpenAI')
        index_path = str(temp_dir / "test_index")
        
        store = VectorStore(index_path=index_path)
        
        assert store is not None
        assert store.index_path == index_path
        assert store.chunks == []
        assert store.index is None
    
    def test_generate_embedding(self, mocker, mock_config, mock_openai_client):
        """Test single embedding generation"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        
        store = VectorStore()
        embedding = store.generate_embedding("Test text")
        
        assert isinstance(embedding, list)
        assert len(embedding) == 1536
        assert all(isinstance(x, float) for x in embedding)
        mock_openai_client.embeddings.create.assert_called_once()
    
    def test_generate_embedding_error(self, mocker, mock_config):
        """Test embedding generation with error"""
        mock_client = MagicMock()
        mock_client.embeddings.create.side_effect = Exception("API Error")
        mocker.patch('src.vector_store.OpenAI', return_value=mock_client)
        
        store = VectorStore()
        
        with pytest.raises(ValueError, match="Error generating embedding"):
            store.generate_embedding("Test text")
    
    def test_generate_embeddings_batch(self, mocker, mock_config, mock_openai_client):
        """Test batch embedding generation"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        
        # Mock batch response
        mock_data = [MagicMock(embedding=[0.1] * 1536) for _ in range(3)]
        mock_response = MagicMock()
        mock_response.data = mock_data
        mock_openai_client.embeddings.create.return_value = mock_response
        
        store = VectorStore()
        texts = ["Text 1", "Text 2", "Text 3"]
        embeddings = store.generate_embeddings_batch(texts)
        
        assert len(embeddings) == 3
        assert all(len(emb) == 1536 for emb in embeddings)
    
    def test_generate_embeddings_batch_empty(self, mocker, mock_config, mock_openai_client):
        """Test batch embedding with empty list"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        
        store = VectorStore()
        embeddings = store.generate_embeddings_batch([])
        
        assert embeddings == []
    
    def test_create_index(self, mocker, mock_config, mock_openai_client, sample_chunks):
        """Test FAISS index creation"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        
        # Mock batch embeddings
        mock_embeddings = [[0.1] * 1536 for _ in range(len(sample_chunks))]
        mocker.patch.object(VectorStore, 'generate_embeddings_batch', return_value=mock_embeddings)
        
        store = VectorStore()
        store.create_index(sample_chunks)
        
        assert store.index is not None
        assert len(store.chunks) == len(sample_chunks)
        assert store.index.ntotal == len(sample_chunks)
    
    def test_create_index_empty_chunks(self, mocker, mock_config, mock_openai_client):
        """Test index creation with empty chunks"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        
        store = VectorStore()
        
        with pytest.raises(ValueError, match="No chunks provided"):
            store.create_index([])
    
    def test_search(self, mocker, mock_config, mock_openai_client, sample_chunks):
        """Test similarity search"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        
        # Create index
        mock_embeddings = [[0.1] * 1536 for _ in range(len(sample_chunks))]
        mocker.patch.object(VectorStore, 'generate_embeddings_batch', return_value=mock_embeddings)
        
        store = VectorStore()
        store.create_index(sample_chunks)
        
        # Mock query embedding
        query_embedding = [0.1] * 1536
        mocker.patch.object(store, 'generate_embedding', return_value=query_embedding)
        
        results = store.search("test query", top_k=2)
        
        assert len(results) <= 2
        assert all('text' in result for result in results)
        assert all('metadata' in result for result in results)
        assert all('score' in result for result in results)
    
    def test_search_no_index(self, mocker, mock_config, mock_openai_client):
        """Test search without index"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        
        store = VectorStore()
        results = store.search("test query")
        
        assert results == []
    
    def test_add_chunks(self, mocker, mock_config, mock_openai_client, sample_chunks):
        """Test adding chunks to existing index"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        
        # Create initial index
        mock_embeddings = [[0.1] * 1536 for _ in range(len(sample_chunks))]
        mocker.patch.object(VectorStore, 'generate_embeddings_batch', return_value=mock_embeddings)
        
        store = VectorStore()
        store.create_index(sample_chunks[:2])
        initial_count = len(store.chunks)
        
        # Add more chunks
        new_chunks = sample_chunks[2:]
        store.add_chunks(new_chunks)
        
        assert len(store.chunks) == initial_count + len(new_chunks)
        assert store.index.ntotal == len(sample_chunks)
    
    def test_save_and_load_index(self, mocker, mock_config, mock_openai_client, sample_chunks, temp_dir):
        """Test saving and loading index"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        index_path = str(temp_dir / "test_index")
        
        # Create and save index
        mock_embeddings = [[0.1] * 1536 for _ in range(len(sample_chunks))]
        mocker.patch.object(VectorStore, 'generate_embeddings_batch', return_value=mock_embeddings)
        
        store1 = VectorStore(index_path=index_path)
        store1.create_index(sample_chunks)
        store1.save_index()
        
        # Load index in new instance
        store2 = VectorStore(index_path=index_path)
        store2.load_index()
        
        assert store2.index is not None
        assert len(store2.chunks) == len(sample_chunks)
        assert store2.index.ntotal == len(sample_chunks)
    
    def test_load_nonexistent_index(self, mocker, mock_config, temp_dir):
        """Test loading non-existent index"""
        mocker.patch('src.vector_store.OpenAI')
        index_path = str(temp_dir / "nonexistent_index")
        
        store = VectorStore(index_path=index_path)
        store.load_index()
        
        assert store.index is None
        assert store.chunks == []
    
    def test_dimension_consistency(self, mocker, mock_config, mock_openai_client):
        """Test that embedding dimension is consistent"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        
        store = VectorStore()
        
        assert store.dimension == 1536  # Standard OpenAI embedding size
    
    def test_search_with_custom_top_k(self, mocker, mock_config, mock_openai_client, sample_chunks):
        """Test search with custom top_k value"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        
        mock_embeddings = [[0.1] * 1536 for _ in range(len(sample_chunks))]
        mocker.patch.object(VectorStore, 'generate_embeddings_batch', return_value=mock_embeddings)
        
        store = VectorStore()
        store.create_index(sample_chunks)
        
        query_embedding = [0.1] * 1536
        mocker.patch.object(store, 'generate_embedding', return_value=query_embedding)
        
        # Test different top_k values
        results_1 = store.search("test query", top_k=1)
        results_2 = store.search("test query", top_k=2)
        
        assert len(results_1) <= 1
        assert len(results_2) <= 2
