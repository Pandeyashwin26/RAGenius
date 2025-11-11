"""
Tests for RAGEngine class
"""
import pytest
from unittest.mock import MagicMock, patch
from src.rag_engine import RAGEngine, quick_answer


class TestRAGEngine:
    """Test suite for RAGEngine"""
    
    def test_init(self, mocker, mock_config, mock_openai_client):
        """Test RAGEngine initialization"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        mocker.patch('src.rag_engine.OpenAI', return_value=mock_openai_client)
        
        engine = RAGEngine()
        
        assert engine is not None
        assert engine.client is not None
        assert engine.vector_store is not None
        assert engine.gpt_model is not None
    
    def test_init_with_vector_store(self, mocker, mock_config, mock_openai_client):
        """Test RAGEngine initialization with custom vector store"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        mocker.patch('src.rag_engine.OpenAI', return_value=mock_openai_client)
        
        from src.vector_store import VectorStore
        custom_store = VectorStore()
        engine = RAGEngine(vector_store=custom_store)
        
        assert engine.vector_store is custom_store
    
    def test_retrieve_context(self, mocker, mock_config, mock_openai_client, sample_chunks):
        """Test context retrieval"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        mocker.patch('src.rag_engine.OpenAI', return_value=mock_openai_client)
        
        engine = RAGEngine()
        
        # Mock vector store search
        mocker.patch.object(engine.vector_store, 'search', return_value=sample_chunks[:2])
        
        results = engine.retrieve_context("test question", top_k=2)
        
        assert len(results) == 2
        assert all('text' in chunk for chunk in results)
    
    def test_retrieve_context_default_top_k(self, mocker, mock_config, mock_openai_client, sample_chunks):
        """Test context retrieval with default top_k"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        mocker.patch('src.rag_engine.OpenAI', return_value=mock_openai_client)
        
        engine = RAGEngine()
        mocker.patch.object(engine.vector_store, 'search', return_value=sample_chunks)
        
        results = engine.retrieve_context("test question")
        
        assert len(results) > 0
    
    def test_format_context(self, mocker, mock_config, mock_openai_client, sample_chunks):
        """Test context formatting"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        mocker.patch('src.rag_engine.OpenAI', return_value=mock_openai_client)
        
        engine = RAGEngine()
        formatted = engine.format_context(sample_chunks)
        
        assert isinstance(formatted, str)
        assert len(formatted) > 0
        # Check that chunks are included
        assert "Artificial Intelligence" in formatted
        assert "chunk_id" in formatted
    
    def test_format_context_empty(self, mocker, mock_config, mock_openai_client):
        """Test formatting empty context"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        mocker.patch('src.rag_engine.OpenAI', return_value=mock_openai_client)
        
        engine = RAGEngine()
        formatted = engine.format_context([])
        
        assert formatted == ""
    
    def test_generate_answer(self, mocker, mock_config, mock_openai_client):
        """Test answer generation"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        mocker.patch('src.rag_engine.OpenAI', return_value=mock_openai_client)
        
        engine = RAGEngine()
        context = "AI is transforming technology."
        question = "What is AI doing?"
        
        answer = engine.generate_answer(question, context)
        
        assert isinstance(answer, str)
        assert len(answer) > 0
        mock_openai_client.chat.completions.create.assert_called_once()
    
    def test_generate_answer_with_fallback(self, mocker, mock_config):
        """Test answer generation with fallback model"""
        mock_client = MagicMock()
        
        # First call fails, second succeeds
        mock_client.chat.completions.create.side_effect = [
            Exception("Primary model error"),
            MagicMock(choices=[MagicMock(message=MagicMock(content="Fallback answer"))])
        ]
        
        mocker.patch('src.vector_store.OpenAI', return_value=mock_client)
        mocker.patch('src.rag_engine.OpenAI', return_value=mock_client)
        mocker.patch('src.config.Config.FALLBACK_MODEL', 'gpt-3.5-turbo')
        
        engine = RAGEngine()
        answer = engine.generate_answer("test question", "test context")
        
        assert answer == "Fallback answer"
        assert mock_client.chat.completions.create.call_count == 2
    
    def test_generate_answer_error(self, mocker, mock_config):
        """Test answer generation with error and no fallback"""
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = Exception("API Error")
        
        mocker.patch('src.vector_store.OpenAI', return_value=mock_client)
        mocker.patch('src.rag_engine.OpenAI', return_value=mock_client)
        mocker.patch('src.config.Config.FALLBACK_MODEL', None)
        
        engine = RAGEngine()
        
        with pytest.raises(ValueError, match="Error generating answer"):
            engine.generate_answer("test question", "test context")
    
    def test_answer_question(self, mocker, mock_config, mock_openai_client, sample_chunks):
        """Test complete question answering pipeline"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        mocker.patch('src.rag_engine.OpenAI', return_value=mock_openai_client)
        
        engine = RAGEngine()
        
        # Mock retrieve_context
        mocker.patch.object(engine, 'retrieve_context', return_value=sample_chunks[:2])
        
        result = engine.answer_question("What is AI?")
        
        assert 'answer' in result
        assert 'question' in result
        assert 'num_chunks_retrieved' in result
        assert result['question'] == "What is AI?"
        assert result['num_chunks_retrieved'] == 2
    
    def test_answer_question_no_chunks(self, mocker, mock_config, mock_openai_client):
        """Test answering when no relevant chunks found"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        mocker.patch('src.rag_engine.OpenAI', return_value=mock_openai_client)
        
        engine = RAGEngine()
        mocker.patch.object(engine, 'retrieve_context', return_value=[])
        
        result = engine.answer_question("What is AI?")
        
        assert 'answer' in result
        assert "do not contain" in result['answer'].lower()
    
    def test_answer_question_with_chunks(self, mocker, mock_config, mock_openai_client, sample_chunks):
        """Test answering with return_chunks=True"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        mocker.patch('src.rag_engine.OpenAI', return_value=mock_openai_client)
        
        engine = RAGEngine()
        mocker.patch.object(engine, 'retrieve_context', return_value=sample_chunks[:2])
        
        result = engine.answer_question("What is AI?", return_chunks=True)
        
        assert 'chunks' in result
        assert len(result['chunks']) == 2
    
    def test_answer_question_custom_top_k(self, mocker, mock_config, mock_openai_client, sample_chunks):
        """Test answering with custom top_k"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        mocker.patch('src.rag_engine.OpenAI', return_value=mock_openai_client)
        
        engine = RAGEngine()
        mocker.patch.object(engine, 'retrieve_context', return_value=sample_chunks[:3])
        
        result = engine.answer_question("What is AI?", top_k=3)
        
        assert result['num_chunks_retrieved'] == 3
    
    def test_batch_answer_questions(self, mocker, mock_config, mock_openai_client, sample_chunks):
        """Test batch question answering"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        mocker.patch('src.rag_engine.OpenAI', return_value=mock_openai_client)
        
        engine = RAGEngine()
        mocker.patch.object(engine, 'retrieve_context', return_value=sample_chunks[:2])
        
        questions = ["What is AI?", "How does ML work?"]
        results = engine.batch_answer_questions(questions)
        
        assert len(results) == 2
        assert all('answer' in result for result in results)
        assert all('question' in result for result in results)
    
    def test_batch_answer_questions_with_errors(self, mocker, mock_config, mock_openai_client):
        """Test batch answering with some errors"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        mocker.patch('src.rag_engine.OpenAI', return_value=mock_openai_client)
        
        engine = RAGEngine()
        
        # First question succeeds, second fails
        def mock_answer(question, top_k=None, return_chunks=False):
            if "error" in question.lower():
                raise Exception("Test error")
            return {"answer": "Test answer", "question": question}
        
        mocker.patch.object(engine, 'answer_question', side_effect=mock_answer)
        
        questions = ["What is AI?", "This will error"]
        results = engine.batch_answer_questions(questions)
        
        assert len(results) == 2
        assert 'error' not in results[0]
        assert results[1].get('error') == True
    
    def test_batch_answer_empty_list(self, mocker, mock_config, mock_openai_client):
        """Test batch answering with empty question list"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        mocker.patch('src.rag_engine.OpenAI', return_value=mock_openai_client)
        
        engine = RAGEngine()
        results = engine.batch_answer_questions([])
        
        assert results == []
    
    def test_quick_answer_function(self, mocker, mock_config, mock_openai_client, sample_chunks):
        """Test quick_answer helper function"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        mocker.patch('src.rag_engine.OpenAI', return_value=mock_openai_client)
        
        # Mock the answer_question method
        mock_engine = MagicMock()
        mock_engine.answer_question.return_value = {
            "answer": "Quick answer test",
            "question": "Test question"
        }
        
        mocker.patch('src.rag_engine.RAGEngine', return_value=mock_engine)
        
        answer = quick_answer("Test question")
        
        assert answer == "Quick answer test"
    
    def test_answer_uses_prompt_template(self, mocker, mock_config, mock_openai_client, sample_chunks):
        """Test that answer generation uses the RAG prompt template"""
        mocker.patch('src.vector_store.OpenAI', return_value=mock_openai_client)
        mocker.patch('src.rag_engine.OpenAI', return_value=mock_openai_client)
        
        engine = RAGEngine()
        mocker.patch.object(engine, 'retrieve_context', return_value=sample_chunks[:1])
        
        engine.answer_question("What is AI?")
        
        # Check that chat completion was called with formatted prompt
        call_args = mock_openai_client.chat.completions.create.call_args
        assert call_args is not None
        messages = call_args.kwargs['messages']
        assert len(messages) == 2
        assert messages[0]['role'] == 'system'
        assert 'RAGenius' in messages[0]['content']
