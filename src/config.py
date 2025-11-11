"""
Configuration management for RAGenius
"""
import os
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
load_dotenv()

class Config:
    """Central configuration class"""
    
    # Free Model Configuration
    USE_FREE_MODEL = os.getenv("USE_FREE_MODEL", "false").lower() == "true"
    FREE_MODEL_PROVIDER = os.getenv("FREE_MODEL_PROVIDER", "openrouter")
    
    # OpenRouter Configuration
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
    OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
    OPENROUTER_LLM_MODEL = os.getenv("OPENROUTER_LLM_MODEL", "meta-llama/llama-3.2-3b-instruct:free")
    OPENROUTER_EMBEDDING_MODEL = os.getenv("OPENROUTER_EMBEDDING_MODEL", "text-embedding-3-small")
    
    # Ollama Configuration
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_EMBEDDING_MODEL = os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text")
    OLLAMA_LLM_MODEL = os.getenv("OLLAMA_LLM_MODEL", "llama3.2")
    
    # OpenAI Configuration
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
    GPT_MODEL = os.getenv("GPT_MODEL", "gpt-4")
    FALLBACK_MODEL = os.getenv("FALLBACK_MODEL", "gpt-3.5-turbo")
    
    # Chunking Configuration
    CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "500"))
    CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "50"))
    TOP_K_RESULTS = int(os.getenv("TOP_K_RESULTS", "5"))
    
    # Paths
    BASE_DIR = Path(__file__).parent.parent
    FAISS_INDEX_PATH = os.getenv("FAISS_INDEX_PATH", str(BASE_DIR / "data" / "faiss_index"))
    UPLOADS_DIR = BASE_DIR / "uploads"
    DATA_DIR = BASE_DIR / "data"
    
    # Google Sheets Configuration
    ENABLE_LOGGING = os.getenv("ENABLE_LOGGING", "false").lower() == "true"
    GOOGLE_SHEETS_CREDENTIALS = os.getenv("GOOGLE_SHEETS_CREDENTIALS")
    GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID")
    
    # n8n Configuration
    N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL")
    
    # RAGenius Prompt Template
    RAG_PROMPT_TEMPLATE = """You are RAGenius, an advanced AI research assistant. Your task is to answer questions based on the provided document chunks.

Rules:
- Use ONLY the retrieved chunks to answer the question
- If information is missing, reply: "The documents do not contain the information."
- Summarize complex ideas in simple, easy-to-understand language
- Provide numbered or bullet-point answers when appropriate
- Reference chunk IDs if helpful
- Maintain a concise (150–200 words), professional tone
- Indicate uncertainty if the information is ambiguous
- Include actionable insights if relevant

Context (Document Chunks):
{context}

User Question:
{question}

Answer:"""

    @classmethod
    def validate(cls):
        """Validate required configuration"""
        # Only require API key if not using free model
        if not cls.USE_FREE_MODEL and not cls.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is required. Please set it in .env file or enable USE_FREE_MODEL=true")
        
        # Require OpenRouter key if using OpenRouter
        if cls.USE_FREE_MODEL and cls.FREE_MODEL_PROVIDER == "openrouter" and not cls.OPENROUTER_API_KEY:
            raise ValueError("OPENROUTER_API_KEY is required when using OpenRouter. Get it free at https://openrouter.ai")
        
        # Create necessary directories
        cls.UPLOADS_DIR.mkdir(exist_ok=True)
        cls.DATA_DIR.mkdir(exist_ok=True)
        
        return True
