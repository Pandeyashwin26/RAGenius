"""
Document Service

Business logic for document management with database integration.
"""
from typing import List, Optional, Dict, Any
from pathlib import Path
from datetime import datetime
import uuid
import logging

from database.models import Document, DocumentChunk, User
from database.database import get_session_context

logger = logging.getLogger(__name__)


class DocumentService:
    """Service for managing documents in database"""
    
    @staticmethod
    def create_document(
        user_id: int,
        filename: str,
        file_path: str,
        file_size_bytes: int = None,
        file_type: str = None,
        metadata: Dict[str, Any] = None
    ) -> Document:
        """
        Create a new document record
        
        Args:
            user_id: User ID who owns the document
            filename: Original filename
            file_path: Path to stored file
            file_size_bytes: File size in bytes
            file_type: File type (PDF, DOCX, etc.)
            metadata: Additional metadata
        
        Returns:
            Document object
        """
        with get_session_context() as session:
            document = Document(
                user_id=user_id,
                document_id=str(uuid.uuid4()),
                filename=Path(filename).stem,
                original_filename=filename,
                file_path=file_path,
                file_size_bytes=file_size_bytes,
                file_type=file_type or Path(filename).suffix.upper().replace('.', ''),
                upload_date=datetime.utcnow(),
                status='processing',
                metadata=metadata
            )
            
            session.add(document)
            session.commit()
            session.refresh(document)
            
            logger.info(f"Created document: {document.document_id} for user {user_id}")
            return document
    
    @staticmethod
    def get_document_by_id(document_id: int) -> Optional[Document]:
        """Get document by database ID"""
        with get_session_context() as session:
            return session.query(Document).filter_by(id=document_id).first()
    
    @staticmethod
    def get_document_by_uuid(document_uuid: str) -> Optional[Document]:
        """Get document by UUID"""
        with get_session_context() as session:
            return session.query(Document).filter_by(document_id=document_uuid).first()
    
    @staticmethod
    def get_user_documents(user_id: int, status: str = None) -> List[Document]:
        """
        Get all documents for a user
        
        Args:
            user_id: User ID
            status: Filter by status (optional)
        
        Returns:
            List of Document objects
        """
        with get_session_context() as session:
            query = session.query(Document).filter_by(user_id=user_id)
            
            if status:
                query = query.filter_by(status=status)
            
            return query.order_by(Document.upload_date.desc()).all()
    
    @staticmethod
    def update_document_status(
        document_id: int,
        status: str,
        error_message: str = None,
        chunks_count: int = None,
        total_tokens: int = None,
        processing_time_ms: float = None,
        embedding_cost: float = None
    ):
        """
        Update document processing status
        
        Args:
            document_id: Document database ID
            status: New status (processing, completed, failed)
            error_message: Error message if failed
            chunks_count: Number of chunks created
            total_tokens: Total tokens in document
            processing_time_ms: Processing time in milliseconds
            embedding_cost: Cost of embeddings
        """
        with get_session_context() as session:
            document = session.query(Document).filter_by(id=document_id).first()
            
            if document:
                document.status = status
                
                if error_message:
                    document.error_message = error_message
                
                if chunks_count is not None:
                    document.chunks_count = chunks_count
                
                if total_tokens is not None:
                    document.total_tokens = total_tokens
                
                if processing_time_ms is not None:
                    document.processing_time_ms = processing_time_ms
                
                if embedding_cost is not None:
                    document.embedding_cost = embedding_cost
                
                session.commit()
                logger.info(f"Updated document {document_id} status to: {status}")
    
    @staticmethod
    def add_document_chunks(
        document_id: int,
        chunks: List[str],
        metadata: List[Dict[str, Any]] = None
    ) -> List[DocumentChunk]:
        """
        Add chunks to a document
        
        Args:
            document_id: Document database ID
            chunks: List of chunk text
            metadata: List of metadata dicts for each chunk
        
        Returns:
            List of created DocumentChunk objects
        """
        with get_session_context() as session:
            chunk_objects = []
            
            for idx, chunk_text in enumerate(chunks):
                chunk_metadata = metadata[idx] if metadata and idx < len(metadata) else None
                
                chunk = DocumentChunk(
                    document_id=document_id,
                    chunk_index=idx,
                    content=chunk_text,
                    token_count=len(chunk_text.split()),  # Simple approximation
                    metadata=chunk_metadata
                )
                
                chunk_objects.append(chunk)
                session.add(chunk)
            
            session.commit()
            logger.info(f"Added {len(chunk_objects)} chunks to document {document_id}")
            
            return chunk_objects
    
    @staticmethod
    def get_document_chunks(document_id: int) -> List[DocumentChunk]:
        """Get all chunks for a document"""
        with get_session_context() as session:
            return session.query(DocumentChunk)\
                .filter_by(document_id=document_id)\
                .order_by(DocumentChunk.chunk_index)\
                .all()
    
    @staticmethod
    def delete_document(document_id: int) -> bool:
        """
        Delete a document and all its chunks
        
        Args:
            document_id: Document database ID
        
        Returns:
            True if deleted, False if not found
        """
        with get_session_context() as session:
            document = session.query(Document).filter_by(id=document_id).first()
            
            if document:
                # Delete physical file
                try:
                    file_path = Path(document.file_path)
                    if file_path.exists():
                        file_path.unlink()
                        logger.info(f"Deleted file: {file_path}")
                except Exception as e:
                    logger.warning(f"Could not delete file {document.file_path}: {e}")
                
                # Delete FAISS index if exists
                if document.faiss_index_path:
                    try:
                        index_path = Path(document.faiss_index_path)
                        if index_path.exists():
                            index_path.unlink()
                            logger.info(f"Deleted FAISS index: {index_path}")
                    except Exception as e:
                        logger.warning(f"Could not delete FAISS index: {e}")
                
                # Delete database record (chunks deleted via cascade)
                session.delete(document)
                session.commit()
                
                logger.info(f"Deleted document {document_id}")
                return True
            
            return False
    
    @staticmethod
    def get_document_stats(user_id: int = None) -> Dict[str, Any]:
        """
        Get document statistics
        
        Args:
            user_id: Filter by user (optional)
        
        Returns:
            Dictionary with statistics
        """
        with get_session_context() as session:
            query = session.query(Document)
            
            if user_id:
                query = query.filter_by(user_id=user_id)
            
            total_documents = query.count()
            completed = query.filter_by(status='completed').count()
            processing = query.filter_by(status='processing').count()
            failed = query.filter_by(status='failed').count()
            
            # Total chunks
            chunk_query = session.query(DocumentChunk)
            if user_id:
                chunk_query = chunk_query.join(Document).filter(Document.user_id == user_id)
            
            total_chunks = chunk_query.count()
            
            return {
                'total_documents': total_documents,
                'completed': completed,
                'processing': processing,
                'failed': failed,
                'total_chunks': total_chunks
            }
