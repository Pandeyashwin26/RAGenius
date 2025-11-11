"""
Query routes for asking questions
"""
from fastapi import APIRouter, HTTPException, status, Depends
from datetime import datetime
import time

from api.models.requests import QueryRequest
from api.models.responses import QueryResponse, ChunkResponse
from api.middleware.auth import get_current_user
from src.vector_store import VectorStore
from src.rag_engine import RAGEngine
from src.auth import get_user_index_path

router = APIRouter(prefix="/api/v1/query", tags=["Query"])


@router.post("", response_model=QueryResponse)
async def query_documents(
    query: QueryRequest,
    username: str = Depends(get_current_user)
):
    """
    Query documents and get AI-generated answer
    
    Args:
        query: Query request with question and parameters
        username: Authenticated username
        
    Returns:
        AI-generated answer with source chunks
        
    Raises:
        HTTPException: If query fails or no documents indexed
    """
    try:
        start_time = time.time()
        
        # Initialize vector store for user
        index_path = get_user_index_path(username)
        vector_store = VectorStore(index_path=index_path)
        
        # Load user's index
        try:
            vector_store.load_index()
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No documents indexed. Please upload documents first."
            )
        
        # Check if index has data
        if not vector_store.index or vector_store.index.ntotal == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No documents indexed. Please upload documents first."
            )
        
        # Initialize RAG engine
        rag_engine = RAGEngine(vector_store=vector_store)
        
        # Get answer
        result = rag_engine.answer_question(
            query.question,
            top_k=query.top_k,
            return_chunks=query.return_chunks
        )
        
        # Calculate processing time
        processing_time = (time.time() - start_time) * 1000  # Convert to ms
        
        # Format chunks
        chunks = []
        if query.return_chunks and result.get('chunks'):
            for chunk in result['chunks']:
                chunks.append(ChunkResponse(
                    text=chunk['text'],
                    metadata=chunk.get('metadata', {}),
                    score=chunk.get('score')
                ))
        
        return QueryResponse(
            answer=result['answer'],
            chunks=chunks,
            question=query.question,
            processing_time_ms=processing_time
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Query failed: {str(e)}"
        )


@router.get("/history")
async def get_query_history(
    limit: int = 100,
    username: str = Depends(get_current_user)
):
    """
    Get query history for user
    
    Args:
        limit: Maximum number of queries to return
        username: Authenticated username
        
    Returns:
        List of previous queries and answers
    """
    # This would require a database to store history
    # For now, return empty list as a placeholder
    return {
        "history": [],
        "total": 0,
        "message": "Query history feature coming soon. Use Streamlit UI for history tracking."
    }
