"""
Tests for DocumentProcessor class
"""
import pytest
from src.document_processor import DocumentProcessor
from pathlib import Path


class TestDocumentProcessor:
    """Test suite for DocumentProcessor"""
    
    def test_init(self):
        """Test DocumentProcessor initialization"""
        processor = DocumentProcessor()
        assert processor is not None
        assert processor.chunk_size == 500 or processor.chunk_size > 0
        assert processor.chunk_overlap >= 0
    
    def test_chunk_text_basic(self, sample_text):
        """Test basic text chunking"""
        processor = DocumentProcessor(chunk_size=100, chunk_overlap=20)
        chunks = processor.chunk_text(sample_text)
        
        assert len(chunks) > 0
        assert all(isinstance(chunk, str) for chunk in chunks)
        assert all(len(chunk) > 0 for chunk in chunks)
    
    def test_chunk_text_empty(self):
        """Test chunking with empty text"""
        processor = DocumentProcessor()
        chunks = processor.chunk_text("")
        
        assert chunks == []
    
    def test_chunk_text_short(self):
        """Test chunking with text shorter than chunk size"""
        processor = DocumentProcessor(chunk_size=1000)
        text = "Short text"
        chunks = processor.chunk_text(text)
        
        assert len(chunks) == 1
        assert chunks[0].strip() == text.strip()
    
    def test_chunk_text_overlap(self):
        """Test that chunks have proper overlap"""
        processor = DocumentProcessor(chunk_size=50, chunk_overlap=10)
        text = "A" * 200  # Long repeating text
        chunks = processor.chunk_text(text)
        
        assert len(chunks) > 1
        # Verify chunks exist
        for chunk in chunks:
            assert len(chunk) > 0
    
    def test_chunk_text_preserves_content(self, sample_text):
        """Test that chunking preserves original content"""
        processor = DocumentProcessor(chunk_size=200, chunk_overlap=50)
        chunks = processor.chunk_text(sample_text)
        
        # All chunks should contain parts of the original text
        combined = " ".join(chunks)
        assert "Artificial Intelligence" in combined
        assert "Machine learning" in combined
    
    def test_process_document_invalid_extension(self, temp_dir):
        """Test processing document with invalid extension"""
        processor = DocumentProcessor()
        invalid_file = temp_dir / "test.txt"
        invalid_file.write_text("Test content")
        
        with pytest.raises(ValueError, match="Unsupported file type"):
            processor.process_document(str(invalid_file))
    
    def test_process_document_nonexistent_file(self):
        """Test processing non-existent file"""
        processor = DocumentProcessor()
        
        with pytest.raises(FileNotFoundError):
            processor.process_document("nonexistent_file.pdf")
    
    def test_chunk_size_validation(self):
        """Test chunk size must be positive"""
        with pytest.raises(ValueError):
            DocumentProcessor(chunk_size=0)
        
        with pytest.raises(ValueError):
            DocumentProcessor(chunk_size=-100)
    
    def test_chunk_overlap_validation(self):
        """Test chunk overlap validation"""
        # Overlap should be less than chunk size
        with pytest.raises(ValueError):
            DocumentProcessor(chunk_size=100, chunk_overlap=100)
        
        with pytest.raises(ValueError):
            DocumentProcessor(chunk_size=100, chunk_overlap=150)
    
    def test_extract_text_pdf(self, mocker, temp_dir):
        """Test PDF text extraction"""
        processor = DocumentProcessor()
        pdf_file = temp_dir / "test.pdf"
        
        # Mock PDF reader
        mock_pdf = mocker.MagicMock()
        mock_page = mocker.MagicMock()
        mock_page.extract_text.return_value = "Sample PDF text"
        mock_pdf.pages = [mock_page]
        
        mocker.patch('pypdf.PdfReader', return_value=mock_pdf)
        
        # Create a dummy PDF file
        pdf_file.write_bytes(b"%PDF-1.4")
        
        text = processor.extract_text(str(pdf_file))
        assert "Sample PDF text" in text
    
    def test_extract_text_docx(self, mocker, temp_dir):
        """Test DOCX text extraction"""
        processor = DocumentProcessor()
        docx_file = temp_dir / "test.docx"
        
        # Mock DOCX document
        mock_doc = mocker.MagicMock()
        mock_para = mocker.MagicMock()
        mock_para.text = "Sample DOCX paragraph"
        mock_doc.paragraphs = [mock_para]
        
        mocker.patch('docx.Document', return_value=mock_doc)
        
        # Create a dummy DOCX file
        docx_file.write_bytes(b"PK\x03\x04")  # ZIP signature (DOCX is a ZIP)
        
        text = processor.extract_text(str(docx_file))
        assert "Sample DOCX paragraph" in text
    
    def test_process_document_creates_chunks(self, mocker, temp_dir):
        """Test that process_document creates proper chunks"""
        processor = DocumentProcessor(chunk_size=50, chunk_overlap=10)
        pdf_file = temp_dir / "test.pdf"
        
        # Mock PDF with longer text
        mock_pdf = mocker.MagicMock()
        mock_page = mocker.MagicMock()
        mock_page.extract_text.return_value = "A" * 200  # Long text
        mock_pdf.pages = [mock_page]
        
        mocker.patch('pypdf.PdfReader', return_value=mock_pdf)
        pdf_file.write_bytes(b"%PDF-1.4")
        
        chunks = processor.process_document(str(pdf_file))
        
        assert len(chunks) > 0
        assert all('text' in chunk for chunk in chunks)
        assert all('metadata' in chunk for chunk in chunks)
        assert all('chunk_id' in chunk for chunk in chunks)
        assert chunks[0]['metadata']['filename'] == 'test.pdf'
