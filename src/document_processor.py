"""
Document processing module for RAGenius
Handles PDF and DOCX file ingestion, text extraction, and chunking
"""
import os
from pathlib import Path
from typing import List, Dict
import tiktoken
from pypdf import PdfReader
from docx import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from src.config import Config


class DocumentProcessor:
    """Handles document ingestion and chunking"""
    
    def __init__(self, chunk_size: int = None, chunk_overlap: int = None):
        """
        Initialize document processor
        
        Args:
            chunk_size: Number of tokens per chunk (default from config)
            chunk_overlap: Number of overlapping tokens (default from config)
        """
        self.chunk_size = chunk_size or Config.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or Config.CHUNK_OVERLAP
        self.encoding = tiktoken.get_encoding("cl100k_base")
        
        # Initialize text splitter
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=self._token_length,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
    
    def _token_length(self, text: str) -> int:
        """Calculate token length of text"""
        return len(self.encoding.encode(text))
    
    def extract_text_from_pdf(self, file_path: str) -> str:
        """
        Extract text from PDF file
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Extracted text as string
        """
        try:
            reader = PdfReader(file_path)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text.strip()
        except Exception as e:
            raise ValueError(f"Error reading PDF file: {str(e)}")
    
    def extract_text_from_docx(self, file_path: str) -> str:
        """
        Extract text from DOCX file
        
        Args:
            file_path: Path to DOCX file
            
        Returns:
            Extracted text as string
        """
        try:
            doc = Document(file_path)
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            return text.strip()
        except Exception as e:
            raise ValueError(f"Error reading DOCX file: {str(e)}")
    
    def extract_text(self, file_path: str) -> str:
        """
        Extract text from file (auto-detect format)
        
        Args:
            file_path: Path to document file
            
        Returns:
            Extracted text as string
        """
        file_extension = Path(file_path).suffix.lower()
        
        if file_extension == ".pdf":
            return self.extract_text_from_pdf(file_path)
        elif file_extension in [".docx", ".doc"]:
            return self.extract_text_from_docx(file_path)
        else:
            raise ValueError(f"Unsupported file format: {file_extension}")
    
    def chunk_text(self, text: str, metadata: Dict = None) -> List[Dict]:
        """
        Split text into chunks with metadata
        
        Args:
            text: Text to chunk
            metadata: Optional metadata to attach to chunks
            
        Returns:
            List of chunk dictionaries with text and metadata
        """
        chunks = self.text_splitter.split_text(text)
        
        chunk_list = []
        for idx, chunk in enumerate(chunks):
            chunk_dict = {
                "chunk_id": idx,
                "text": chunk,
                "token_count": self._token_length(chunk),
                "metadata": metadata or {}
            }
            chunk_list.append(chunk_dict)
        
        return chunk_list
    
    def process_document(self, file_path: str, metadata: Dict = None) -> List[Dict]:
        """
        Complete document processing pipeline
        
        Args:
            file_path: Path to document file
            metadata: Optional metadata (filename, source, etc.)
            
        Returns:
            List of processed chunks with metadata
        """
        # Extract text
        text = self.extract_text(file_path)
        
        # Prepare metadata
        if metadata is None:
            metadata = {}
        
        metadata["filename"] = Path(file_path).name
        metadata["file_path"] = str(file_path)
        metadata["total_chars"] = len(text)
        
        # Chunk text
        chunks = self.chunk_text(text, metadata)
        
        return chunks
    
    def process_multiple_documents(self, file_paths: List[str]) -> List[Dict]:
        """
        Process multiple documents
        
        Args:
            file_paths: List of document file paths
            
        Returns:
            Combined list of all chunks from all documents
        """
        all_chunks = []
        global_chunk_id = 0
        
        for file_path in file_paths:
            try:
                chunks = self.process_document(file_path)
                
                # Update global chunk IDs
                for chunk in chunks:
                    chunk["chunk_id"] = global_chunk_id
                    global_chunk_id += 1
                
                all_chunks.extend(chunks)
            except Exception as e:
                print(f"Error processing {file_path}: {str(e)}")
                continue
        
        return all_chunks


def process_uploaded_file(uploaded_file, save_dir: str = None) -> List[Dict]:
    """
    Helper function to process uploaded file (for Streamlit/Gradio)
    
    Args:
        uploaded_file: File object from Streamlit/Gradio
        save_dir: Directory to save uploaded file
        
    Returns:
        List of processed chunks
    """
    if save_dir is None:
        save_dir = Config.UPLOADS_DIR
    
    # Save uploaded file
    file_path = Path(save_dir) / uploaded_file.name
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer() if hasattr(uploaded_file, 'getbuffer') else uploaded_file.read())
    
    # Process document
    processor = DocumentProcessor()
    chunks = processor.process_document(str(file_path))
    
    return chunks
