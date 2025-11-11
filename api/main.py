"""
RAGenius FastAPI Application

REST API for RAGenius - AI Research Assistant with RAG
"""
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from datetime import datetime
import os

from api.routes import (
    auth_router,
    documents_router,
    query_router,
    health_router
)
from api.routes.monitoring import router as monitoring_router
from api.middleware import (
    configure_cors,
    RateLimitMiddleware
)
from api.middleware.enterprise import setup_enterprise_middleware
from api.models.responses import ErrorResponse

# Create FastAPI app
app = FastAPI(
    title="RAGenius API",
    description="""
    **RAGenius REST API** - AI Research Assistant with Retrieval-Augmented Generation
    
    ## Features
    
    * 🔐 **Secure Authentication** - JWT token-based auth with bcrypt password hashing
    * 📄 **Document Management** - Upload, list, and delete PDF/DOCX documents
    * 🤖 **AI-Powered Q&A** - Ask questions and get AI-generated answers from your documents
    * 🚀 **Async Processing** - Background processing for large documents
    * 🛡️ **Rate Limiting** - 30 requests/minute per user
    * 📊 **User Isolation** - Private document storage and FAISS indices
    
    ## Authentication
    
    1. Register: `POST /api/v1/auth/register`
    2. Login: `POST /api/v1/auth/login` (get JWT token)
    3. Use token in `Authorization: Bearer <token>` header for all requests
    
    ## Workflow
    
    1. **Register/Login** → Get JWT token
    2. **Upload Documents** → `POST /api/v1/documents/upload`
    3. **Ask Questions** → `POST /api/v1/query`
    4. **Manage Documents** → `GET/DELETE /api/v1/documents`
    
    ## Rate Limits
    
    * 30 requests per minute per user
    * Headers: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`
    """,
    version="1.0.0",
    contact={
        "name": "RAGenius Support",
        "url": "https://github.com/yourusername/ragenius",
        "email": "support@ragenius.ai"
    },
    license_info={
        "name": "MIT",
        "url": "https://opensource.org/licenses/MIT"
    },
    openapi_tags=[
        {
            "name": "System",
            "description": "Health check and system information"
        },
        {
            "name": "Authentication",
            "description": "User registration, login, and token management"
        },
        {
            "name": "Documents",
            "description": "Upload, list, and manage documents"
        },
        {
            "name": "Query",
            "description": "Ask questions and get AI-generated answers"
        }
    ]
)

# Configure CORS
configure_cors(app)

# Add enterprise middleware
setup_enterprise_middleware(app)

# Add rate limiting middleware
rate_limit_calls = int(os.getenv('RATE_LIMIT_CALLS_PER_MINUTE', 30))
app.add_middleware(RateLimitMiddleware, calls_per_minute=rate_limit_calls)

# Register routes
app.include_router(health_router)
app.include_router(monitoring_router)
app.include_router(auth_router)
app.include_router(documents_router)
app.include_router(query_router)


# Exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors"""
    errors = []
    for error in exc.errors():
        errors.append({
            "field": " -> ".join(str(x) for x in error['loc']),
            "message": error['msg'],
            "type": error['type']
        })
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "Validation Error",
            "detail": "Request validation failed",
            "errors": errors,
            "timestamp": datetime.now().isoformat()
        }
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle unexpected errors"""
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal Server Error",
            "detail": str(exc) if os.getenv('DEBUG', 'False') == 'True' else "An unexpected error occurred",
            "timestamp": datetime.now().isoformat()
        }
    )


@app.get("/", tags=["System"])
async def root():
    """
    API root endpoint
    
    Returns:
        Welcome message and API info
    """
    return {
        "message": "Welcome to RAGenius API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/api/v1/health"
    }


if __name__ == "__main__":
    import uvicorn
    
    # Run server
    uvicorn.run(
        "api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
