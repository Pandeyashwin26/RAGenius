# 🧠 RAGenius - AI Research Assistant

RAGenius is an advanced AI-powered research assistant that answers questions based on multiple uploaded documents (PDFs, DOCXs) using Retrieval-Augmented Generation (RAG).

## 🆕 NEW: Comprehensive Analytics Dashboard!

**RAGenius now includes enterprise-grade analytics:**

- 📊 **Admin Analytics Dashboard** - Deep insights into system performance
- 👥 **User Engagement Tracking** - DAU/MAU, retention, session duration
- 🔍 **Query Analytics** - Success rates, complexity analysis, popular queries
- 💰 **Cost Analysis** - API spending, projections, cost per query
- ⭐ **Feedback System** - Thumbs up/down, ratings, comments
- 🧪 **A/B Testing Framework** - Compare models and configurations
- � **Automated Reports** - Daily/monthly reports in CSV/PDF/JSON

**→ See [ANALYTICS_QUICKSTART.md](ANALYTICS_QUICKSTART.md) for analytics setup!**

## 📊 Performance Monitoring

**Built-in performance monitoring system:**

- ⏱️ **Response Time Tracking** - Monitor query and processing times
- 📈 **Real-time Metrics** - Performance visualization dashboard
- ⚠️ **Error Tracking** - Identify and resolve issues quickly

**→ See [MONITORING_GUIDE.md](MONITORING_GUIDE.md) for monitoring setup!**

## 🚀 FastAPI REST API

**RESTful API for programmatic access:**

- ✅ RESTful endpoints for all operations
- ✅ JWT authentication with OpenAPI docs
- ✅ Async document processing
- ✅ Rate limiting and CORS support
- ✅ Interactive Swagger UI documentation

**→ See [API_QUICKSTART.md](API_QUICKSTART.md) and [API_DOCUMENTATION.md](API_DOCUMENTATION.md) for API guide!**

## 🔒 Secure Multi-User Version

**Enterprise authentication and security:**

- ✅ User registration and login (bcrypt password hashing)
- ✅ JWT token-based authentication
- ✅ Rate limiting (30 calls/min per user)
- ✅ User-specific document storage
- ✅ Input validation and XSS prevention

**→ See [AUTHENTICATION_COMPLETE.md](AUTHENTICATION_COMPLETE.md) for the secure version guide!**


## 🌟 Features

- **Multi-Document Processing**: Upload and process PDF and DOCX files
- **Smart Chunking**: Automatically splits documents into ~500 token chunks with 50-token overlap
- **Vector Search**: Uses FAISS for fast similarity-based retrieval
- **AI-Powered Answers**: Leverages OpenAI GPT-4 (with GPT-3.5 fallback) for accurate responses
- **Interactive UI**: Clean Streamlit interface for document upload and Q&A
- **REST API**: FastAPI backend for programmatic access
- **Audit Trail**: Optional Google Sheets logging for questions and answers
- **n8n Integration**: Webhook support for automated workflows
- **Persistent Storage**: Save and load vector indices for reuse

## 📋 System Architecture

```
User Question
     ↓
RAGenius Streamlit UI
     ↓
Document Processor → Text Extraction → Chunking (500 tokens, 50 overlap)
     ↓
OpenAI Embeddings (text-embedding-3-small)
     ↓
FAISS Vector Database
     ↓
Similarity Search (Top 3-5 chunks)
     ↓
GPT-4 Answer Generation
     ↓
Response + Optional Logging
```

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- OpenAI API key
- (Optional) Google Sheets API credentials for logging

### Installation

1. **Clone or download the repository**
   ```bash
   cd RAGenius
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   venv\Scripts\activate  # Windows
   # source venv/bin/activate  # Linux/Mac
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   
   Copy `.env.example` to `.env` and add your credentials:
   ```bash
   copy .env.example .env  # Windows
   # cp .env.example .env  # Linux/Mac
   ```
   
   Edit `.env` and add your OpenAI API key:
   ```env
   OPENAI_API_KEY=your_openai_api_key_here
   ```

5. **Run the application**
   ```bash
   streamlit run app.py
   ```

6. **Open your browser**
   
   Navigate to `http://localhost:8501`

## 📖 Usage Guide

### 1. Upload Documents

- Click the file uploader in the sidebar
- Select one or more PDF or DOCX files
- Click "Process Documents"
- Wait for embedding generation to complete

### 2. Ask Questions

- Type your question in the text input
- Click "Get Answer"
- View the AI-generated response based on your documents

### 3. View Retrieved Chunks

- Enable "Show Retrieved Chunks" in the sidebar
- See which document sections were used to generate the answer
- Review similarity scores and source files

### 4. Save/Load Index

- **Save Index**: Preserve your vector database for later use
- **Load Index**: Restore a previously saved index
- **Clear Index**: Remove all documents and start fresh

## 🔧 Configuration

All configuration is managed through the `.env` file:

```env
# Required
OPENAI_API_KEY=your_openai_api_key_here

# Model Configuration
EMBEDDING_MODEL=text-embedding-3-small
GPT_MODEL=gpt-4
FALLBACK_MODEL=gpt-3.5-turbo

# Chunking Parameters
CHUNK_SIZE=500
CHUNK_OVERLAP=50
TOP_K_RESULTS=5

# Paths
FAISS_INDEX_PATH=./data/faiss_index

# Optional: Google Sheets Logging
ENABLE_LOGGING=false
GOOGLE_SHEETS_CREDENTIALS=./credentials/google_credentials.json
GOOGLE_SHEET_ID=your_sheet_id_here

# Optional: n8n Webhook
N8N_WEBHOOK_URL=your_n8n_webhook_url_here
```

## 📊 Optional Features

### Google Sheets Logging

Track all questions and answers for audit purposes:

1. Create a Google Cloud project and enable Sheets API
2. Download service account credentials JSON
3. Place credentials in `credentials/google_credentials.json`
4. Create a Google Sheet and note the Sheet ID
5. Update `.env`:
   ```env
   ENABLE_LOGGING=true
   GOOGLE_SHEETS_CREDENTIALS=./credentials/google_credentials.json
   GOOGLE_SHEET_ID=your_sheet_id_here
   ```

### n8n Workflow Integration

Automate document ingestion:

1. Set up an n8n workflow with a webhook trigger
2. Configure the workflow to:
   - Monitor Google Drive or email for new documents
   - Send documents to RAGenius via webhook
   - Notify on completion via Slack/email
3. Update `.env` with webhook URL:
   ```env
   N8N_WEBHOOK_URL=https://your-n8n-instance.com/webhook/ragenius
   ```

## 🛠️ Project Structure

```
RAGenius/
├── app.py                      # Streamlit web interface
├── requirements.txt            # Python dependencies
├── .env.example               # Environment variables template
├── .gitignore                 # Git ignore rules
├── README.md                  # This file
├── src/
│   ├── __init__.py           # Package initialization
│   ├── config.py             # Configuration management
│   ├── document_processor.py # Document ingestion & chunking
│   ├── vector_store.py       # FAISS vector database
│   ├── rag_engine.py         # RAG orchestration
│   ├── logger.py             # Google Sheets logging
│   └── n8n_integration.py    # n8n webhook support
├── data/                      # Vector indices (auto-created)
├── uploads/                   # Uploaded documents (auto-created)
└── credentials/              # API credentials (you create)
```

## 🔍 How RAGenius Works

### Document Processing

1. **Text Extraction**: Uses `pypdf` for PDFs and `python-docx` for DOCX files
2. **Chunking**: Splits text into ~500 token chunks with 50-token overlap using LangChain's `RecursiveCharacterTextSplitter`
3. **Embedding**: Converts each chunk to a 1536-dimension vector using OpenAI's `text-embedding-3-small`
4. **Storage**: Stores embeddings in FAISS index for fast similarity search

### Question Answering

1. **Query Embedding**: Converts user question to embedding vector
2. **Retrieval**: Finds top 3-5 most similar chunks from FAISS
3. **Context Formatting**: Formats retrieved chunks with metadata
4. **Answer Generation**: Sends context + question to GPT-4 with specialized prompt
5. **Response**: Returns concise, accurate answer (150-200 words)

### RAGenius Prompt Instructions

RAGenius follows these rules when generating answers:

- ✅ Use only retrieved chunks to answer
- ✅ Reply "The documents do not contain the information" if info is missing
- ✅ Summarize in simple, easy-to-understand language
- ✅ Provide numbered or bullet-point answers when appropriate
- ✅ Reference chunk IDs if helpful
- ✅ Maintain concise (150-200 words), professional tone
- ✅ Indicate uncertainty if information is ambiguous
- ✅ Include actionable insights when relevant

## 📝 Example Questions

Once you've uploaded documents, try questions like:

- "What are the main findings in the research paper?"
- "Summarize the key recommendations from the report"
- "How does [concept X] relate to [concept Y]?"
- "What evidence supports [claim]?"
- "Compare the approaches described in the documents"

## 🧪 Development

### Running Tests

```bash
# Install dev dependencies
pip install pytest pytest-cov

# Run tests
pytest tests/

# With coverage
pytest --cov=src tests/
```

### Code Structure

- **`src/config.py`**: Centralized configuration management
- **`src/document_processor.py`**: Document ingestion, extraction, chunking
- **`src/vector_store.py`**: FAISS operations, embeddings, search
- **`src/rag_engine.py`**: RAG pipeline orchestration
- **`src/logger.py`**: Logging to Google Sheets or files
- **`src/n8n_integration.py`**: Webhook integration
- **`app.py`**: Streamlit UI

## 🐛 Troubleshooting

### "Import could not be resolved" errors

These are expected before installing dependencies. Run:
```bash
pip install -r requirements.txt
```

### "OPENAI_API_KEY is required" error

1. Create a `.env` file from `.env.example`
2. Add your OpenAI API key
3. Restart the application

### FAISS errors on Windows

If you encounter FAISS installation issues:
```bash
pip install faiss-cpu --no-cache-dir
```

### Embedding generation is slow

- Embeddings are generated in batches of 100 for efficiency
- First-time processing is slower; subsequent queries are fast
- Consider using GPT-3.5 for faster (but potentially less accurate) answers

## 🔐 Security Notes

- Never commit `.env` file or API keys to version control
- Keep `credentials/` directory private
- Use environment-specific `.env` files for different deployments
- Regularly rotate API keys
- Review Google Sheets permissions

## 📚 Dependencies

Core libraries:
- **OpenAI**: GPT-4 and embeddings API
- **LangChain**: Text splitting and RAG utilities
- **FAISS**: Vector similarity search
- **Streamlit**: Web interface
- **pypdf**: PDF text extraction
- **python-docx**: DOCX text extraction

Optional:
- **gspread**: Google Sheets integration
- **requests**: n8n webhook support

## 🤝 Contributing

Contributions are welcome! Areas for improvement:

- [ ] Support for more document formats (TXT, MD, HTML)
- [ ] Gradio alternative interface
- [ ] Advanced chunking strategies
- [ ] Multi-language support
- [ ] Conversation history with follow-up questions
- [ ] Document comparison features
- [ ] Export answers to PDF/DOCX
- [ ] API endpoint for programmatic access

## 📄 License

This project is open source and available under the MIT License.

## 🙏 Acknowledgments

- OpenAI for GPT-4 and embeddings API
- FAISS team at Facebook AI Research
- LangChain community
- Streamlit for the amazing framework

## 📞 Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Check existing documentation
- Review configuration examples

---

**RAGenius** - Empowering research with AI-powered document understanding 🧠✨
