"""
CORS middleware configuration
"""
from fastapi.middleware.cors import CORSMiddleware


def configure_cors(app):
    """
    Configure CORS middleware for FastAPI app
    
    Args:
        app: FastAPI application instance
    """
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:8501",  # Streamlit default port
            "http://localhost:3000",  # React default port
            "http://localhost:8000",  # FastAPI default port
            "http://127.0.0.1:8501",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:8000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset"]
    )
