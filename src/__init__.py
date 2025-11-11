"""
RAGenius - AI Research Assistant
Main package initialization
"""
from src.config import Config
from src.document_processor import DocumentProcessor
from src.vector_store import VectorStore
from src.rag_engine import RAGEngine

__version__ = "1.0.0"
__all__ = [
    'Config',
    'DocumentProcessor',
    'VectorStore',
    'RAGEngine'
]
