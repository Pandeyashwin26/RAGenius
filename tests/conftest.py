"""
Pytest configuration and shared fixtures
"""
import pytest
import os
import tempfile
from pathlib import Path
from unittest.mock import MagicMock


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_text():
    """Sample text for testing"""
    return """
    Artificial Intelligence (AI) is transforming how we live and work. 
    Machine learning algorithms can analyze vast amounts of data to identify patterns.
    Natural Language Processing (NLP) enables computers to understand human language.
    Deep learning models have achieved remarkable results in image recognition.
    The future of AI includes autonomous vehicles, personalized medicine, and smart cities.
    """


@pytest.fixture
def sample_chunks():
    """Sample document chunks for testing"""
    return [
        {
            "text": "Artificial Intelligence is transforming technology.",
            "metadata": {"filename": "test.pdf", "page": 1},
            "chunk_id": 0
        },
        {
            "text": "Machine learning enables pattern recognition.",
            "metadata": {"filename": "test.pdf", "page": 1},
            "chunk_id": 1
        },
        {
            "text": "Deep learning has revolutionized computer vision.",
            "metadata": {"filename": "test.pdf", "page": 2},
            "chunk_id": 2
        }
    ]


@pytest.fixture
def mock_openai_client(mocker):
    """Mock OpenAI client for testing"""
    mock_client = MagicMock()
    
    # Mock embeddings response
    mock_embedding_response = MagicMock()
    mock_embedding_data = MagicMock()
    mock_embedding_data.embedding = [0.1] * 1536  # Standard embedding dimension
    mock_embedding_response.data = [mock_embedding_data]
    mock_client.embeddings.create.return_value = mock_embedding_response
    
    # Mock chat completion response
    mock_completion_response = MagicMock()
    mock_choice = MagicMock()
    mock_message = MagicMock()
    mock_message.content = "This is a test answer based on the provided context."
    mock_choice.message = mock_message
    mock_completion_response.choices = [mock_choice]
    mock_client.chat.completions.create.return_value = mock_completion_response
    
    return mock_client


@pytest.fixture
def mock_config(mocker):
    """Mock Config class for testing"""
    mocker.patch('src.config.Config.OPENAI_API_KEY', 'test-api-key')
    mocker.patch('src.config.Config.USE_FREE_MODEL', False)
    mocker.patch('src.config.Config.EMBEDDING_MODEL', 'text-embedding-3-small')
    mocker.patch('src.config.Config.GPT_MODEL', 'gpt-4')
    mocker.patch('src.config.Config.CHUNK_SIZE', 500)
    mocker.patch('src.config.Config.CHUNK_OVERLAP', 50)
    mocker.patch('src.config.Config.TOP_K_RESULTS', 5)


@pytest.fixture
def sample_pdf_path(temp_dir):
    """Create a sample PDF file path"""
    pdf_path = temp_dir / "test.pdf"
    return pdf_path


@pytest.fixture
def sample_docx_path(temp_dir):
    """Create a sample DOCX file path"""
    docx_path = temp_dir / "test.docx"
    return docx_path
