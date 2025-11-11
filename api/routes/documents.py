"""
Document management routes
"""
from fastapi import APIRouter, UploadFile, File, HTTPException, status, Depends, BackgroundTasks
from fastapi.responses import JSONResponse
from typing import List
from pathlib import Path
import asyncio
import uuid
from datetime import datetime
import os

from api.models.requests import UploadResponse, DocumentMetadata
from api.models.responses import DocumentListResponse, SuccessResponse, ErrorResponse
from api.middleware.auth import get_current_user
from src.document_processor import DocumentProcessor
from src.vector_store import VectorStore
from src.auth import (
    SecurityManager,
    get_user_uploads_directory,
    get_user_index_path
)

router = APIRouter(prefix="/api/v1/documents", tags=["Documents"])
security_manager = SecurityManager()


async def process_document_async(
    file_path: str,
    document_id: str,
    username: str,
    vector_store: VectorStore
):
    """
    Process document asynchronously
    
    Args:
        file_path: Path to uploaded file
        document_id: Unique document ID
        username: Username of the owner
        vector_store: VectorStore instance
    """
    try:
        processor = DocumentProcessor()
        
        # Process document
        chunks = processor.process_document(file_path)
        
        # Add document_id to metadata
        for chunk in chunks:
            chunk['metadata']['document_id'] = document_id
            chunk['metadata']['username'] = username
        
        # Add to vector store
        if vector_store.index is None:
            vector_store.create_index(chunks)
        else:
            vector_store.add_chunks(chunks)
        
        # Save index
        vector_store.save_index()
        
    except Exception as e:
        print(f"Error processing document {document_id}: {str(e)}")


@router.post("/upload", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    username: str = Depends(get_current_user)
):
    """
    Upload and process a document
    
    Args:
        background_tasks: FastAPI background tasks
        file: Uploaded file (PDF or DOCX)
        username: Authenticated username
        
    Returns:
        Upload response with document metadata
        
    Raises:
        HTTPException: If file validation fails or processing errors occur
    """
    try:
        # Validate file
        is_valid, error_msg = security_manager.validate_file_upload(
            file.filename,
            file.size if hasattr(file, 'size') else 0
        )
        
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_msg
            )
        
        # Generate document ID
        document_id = str(uuid.uuid4())
        
        # Sanitize filename
        safe_filename = security_manager.sanitize_filename(file.filename)
        
        # Save file
        uploads_dir = get_user_uploads_directory(username)
        file_path = uploads_dir / f"{document_id}_{safe_filename}"
        
        # Read and save file
        content = await file.read()
        with open(file_path, 'wb') as f:
            f.write(content)
        
        file_size = len(content)
        
        # Initialize vector store for user
        index_path = get_user_index_path(username)
        vector_store = VectorStore(index_path=index_path)
        
        # Try to load existing index
        try:
            vector_store.load_index()
        except:
            pass  # No existing index
        
        # Process document in background
        background_tasks.add_task(
            process_document_async,
            str(file_path),
            document_id,
            username,
            vector_store
        )
        
        return UploadResponse(
            document_id=document_id,
            filename=safe_filename,
            file_size=file_size,
            chunks_created=0,  # Will be processed in background
            uploaded_at=datetime.now(),
            message="File uploaded successfully. Processing in background."
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Upload failed: {str(e)}"
        )


@router.get("", response_model=DocumentListResponse)
async def list_documents(username: str = Depends(get_current_user)):
    """
    List all documents for the authenticated user
    
    Args:
        username: Authenticated username
        
    Returns:
        List of documents with metadata
    """
    try:
        uploads_dir = get_user_uploads_directory(username)
        
        documents = []
        total_chunks = 0
        
        # Get all files in user's uploads directory
        if uploads_dir.exists():
            for file_path in uploads_dir.iterdir():
                if file_path.is_file():
                    # Extract document ID and filename from filename
                    filename = file_path.name
                    if '_' in filename:
                        doc_id, original_name = filename.split('_', 1)
                    else:
                        doc_id = str(uuid.uuid4())
                        original_name = filename
                    
                    stat = file_path.stat()
                    
                    documents.append({
                        'document_id': doc_id,
                        'filename': original_name,
                        'file_size': stat.st_size,
                        'upload_date': datetime.fromtimestamp(stat.st_ctime),
                        'file_type': file_path.suffix.replace('.', '').upper()
                    })
        
        # Get chunk count from vector store
        index_path = get_user_index_path(username)
        vector_store = VectorStore(index_path=index_path)
        
        try:
            vector_store.load_index()
            if vector_store.index:
                total_chunks = vector_store.index.ntotal
        except:
            pass
        
        return DocumentListResponse(
            documents=documents,
            total_count=len(documents),
            total_chunks=total_chunks
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list documents: {str(e)}"
        )


@router.delete("/{document_id}", response_model=SuccessResponse)
async def delete_document(
    document_id: str,
    username: str = Depends(get_current_user)
):
    """
    Delete a document
    
    Args:
        document_id: Document ID to delete
        username: Authenticated username
        
    Returns:
        Success response
        
    Raises:
        HTTPException: If document not found or deletion fails
    """
    try:
        uploads_dir = get_user_uploads_directory(username)
        
        # Find and delete file
        deleted = False
        for file_path in uploads_dir.iterdir():
            if file_path.name.startswith(f"{document_id}_"):
                file_path.unlink()
                deleted = True
                break
        
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )
        
        return SuccessResponse(
            message=f"Document {document_id} deleted successfully"
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete document: {str(e)}"
        )


@router.get("/{document_id}", response_model=DocumentMetadata)
async def get_document(
    document_id: str,
    username: str = Depends(get_current_user)
):
    """
    Get document metadata
    
    Args:
        document_id: Document ID
        username: Authenticated username
        
    Returns:
        Document metadata
        
    Raises:
        HTTPException: If document not found
    """
    try:
        uploads_dir = get_user_uploads_directory(username)
        
        # Find file
        for file_path in uploads_dir.iterdir():
            if file_path.name.startswith(f"{document_id}_"):
                stat = file_path.stat()
                original_name = file_path.name.split('_', 1)[1]
                
                return DocumentMetadata(
                    document_id=document_id,
                    filename=original_name,
                    file_size=stat.st_size,
                    upload_date=datetime.fromtimestamp(stat.st_ctime),
                    chunks_count=0,  # Would need to track this separately
                    file_type=file_path.suffix.replace('.', '').upper()
                )
        
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get document: {str(e)}"
        )
