# Changelog

All notable changes to RAGenius will be documented in this file.

## [1.0.0] - 2025-11-11

### Added
- Initial release of RAGenius
- PDF and DOCX document processing with automatic text extraction
- Intelligent text chunking (500 tokens with 50-token overlap)
- OpenAI embeddings integration (text-embedding-3-small)
- FAISS vector database for fast similarity search
- GPT-4 answer generation with GPT-3.5 fallback
- Streamlit web interface with document upload
- Question answering with context retrieval
- Save/load vector index functionality
- Question history tracking in UI
- Optional Google Sheets logging for audit trail
- Optional n8n webhook integration
- CLI tool for batch processing
- Comprehensive documentation and examples
- Configuration management via .env file
- Error handling and fallback mechanisms

### Features
- Multi-document support
- Real-time embedding generation
- Similarity-based retrieval (top-k results)
- Chunk metadata tracking (filename, source, scores)
- Persistent vector storage
- Professional UI with custom styling
- Progress indicators for long operations
- Index statistics dashboard

### Documentation
- README.md with full setup instructions
- QUICKSTART.md for rapid deployment
- Google Sheets setup guide
- n8n workflow examples
- Example usage scripts
- Setup automation script (PowerShell)

### Technical
- Python 3.8+ support
- LangChain integration for text splitting
- OpenAI API integration
- FAISS CPU-optimized vector search
- Streamlit responsive UI
- Modular architecture for easy extension
- Environment-based configuration
- Comprehensive error handling

## [Unreleased]

### Planned Features
- Support for additional document formats (TXT, MD, HTML, RTF)
- Gradio alternative interface
- Conversation memory with follow-up questions
- Multi-language support
- Document comparison features
- Advanced chunking strategies (semantic, sliding window)
- Export answers to PDF/DOCX
- REST API for programmatic access
- Batch question processing UI
- Enhanced search with filters
- Document highlighting in results
- Cost tracking for API usage
- Scheduled document ingestion
- Email notification system
- User authentication and multi-tenancy
