# 🚀 RAGenius REST API Documentation

## Overview

The RAGenius REST API provides programmatic access to RAGenius's document processing and AI-powered question-answering capabilities. Built with FastAPI, it features:

- 🔐 **JWT Authentication** - Secure token-based auth
- 📄 **Document Management** - Upload, list, delete documents
- 🤖 **AI Q&A** - Query documents with RAG
- 🚀 **Async Processing** - Background document processing
- 🛡️ **Rate Limiting** - 30 requests/minute per user
- 📊 **OpenAPI Docs** - Interactive documentation

## Base URL

```
http://localhost:8000
```

## Quick Start

### 1. Install Dependencies

```bash
# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Install FastAPI dependencies
pip install fastapi uvicorn python-multipart httpx aiofiles
```

### 2. Start API Server

```bash
# Run the API server
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

### 3. Access Documentation

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

## Authentication

### Register New User

**Endpoint:** `POST /api/v1/auth/register`

**Request Body:**
```json
{
  "username": "john_doe",
  "password": "SecurePass123!",
  "email": "john@example.com",
  "name": "John Doe"
}
```

**Response:** `201 Created`
```json
{
  "message": "User registered successfully",
  "data": {
    "username": "john_doe",
    "email": "john@example.com",
    "name": "John Doe"
  },
  "timestamp": "2024-01-15T10:30:00"
}
```

### Login

**Endpoint:** `POST /api/v1/auth/login`

**Request Body:**
```json
{
  "username": "john_doe",
  "password": "SecurePass123!"
}
```

**Response:** `200 OK`
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 86400,
  "username": "john_doe"
}
```

**Usage:**
```bash
# Store token for future requests
TOKEN="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."

# Use in Authorization header
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/documents
```

## Document Management

### Upload Document

**Endpoint:** `POST /api/v1/documents/upload`

**Headers:**
```
Authorization: Bearer <token>
Content-Type: multipart/form-data
```

**Request Body:** (multipart/form-data)
```
file: <binary file data>
```

**Response:** `201 Created`
```json
{
  "document_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "filename": "research_paper.pdf",
  "file_size": 1024576,
  "chunks_created": 0,
  "uploaded_at": "2024-01-15T10:35:00",
  "message": "File uploaded successfully. Processing in background."
}
```

**cURL Example:**
```bash
curl -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@/path/to/document.pdf" \
  http://localhost:8000/api/v1/documents/upload
```

**Python Example:**
```python
import requests

url = "http://localhost:8000/api/v1/documents/upload"
headers = {"Authorization": f"Bearer {token}"}
files = {"file": open("document.pdf", "rb")}

response = requests.post(url, headers=headers, files=files)
print(response.json())
```

### List Documents

**Endpoint:** `GET /api/v1/documents`

**Headers:**
```
Authorization: Bearer <token>
```

**Response:** `200 OK`
```json
{
  "documents": [
    {
      "document_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
      "filename": "research_paper.pdf",
      "file_size": 1024576,
      "upload_date": "2024-01-15T10:35:00",
      "file_type": "PDF"
    }
  ],
  "total_count": 1,
  "total_chunks": 42
}
```

### Get Document Details

**Endpoint:** `GET /api/v1/documents/{document_id}`

**Headers:**
```
Authorization: Bearer <token>
```

**Response:** `200 OK`
```json
{
  "document_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "filename": "research_paper.pdf",
  "file_size": 1024576,
  "upload_date": "2024-01-15T10:35:00",
  "chunks_count": 42,
  "file_type": "PDF"
}
```

### Delete Document

**Endpoint:** `DELETE /api/v1/documents/{document_id}`

**Headers:**
```
Authorization: Bearer <token>
```

**Response:** `200 OK`
```json
{
  "message": "Document a1b2c3d4-e5f6-7890-abcd-ef1234567890 deleted successfully",
  "timestamp": "2024-01-15T11:00:00"
}
```

## Query (Ask Questions)

### Query Documents

**Endpoint:** `POST /api/v1/query`

**Headers:**
```
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "question": "What is machine learning?",
  "top_k": 5,
  "return_chunks": true
}
```

**Parameters:**
- `question` (string, required): Question to ask (1-1000 chars)
- `top_k` (integer, optional): Number of chunks to retrieve (1-20, default: 5)
- `return_chunks` (boolean, optional): Whether to return source chunks (default: true)

**Response:** `200 OK`
```json
{
  "answer": "Machine learning is a subset of artificial intelligence that enables systems to learn and improve from experience without being explicitly programmed...",
  "chunks": [
    {
      "text": "Machine learning algorithms build a model based on sample data...",
      "metadata": {
        "filename": "ml_intro.pdf",
        "page": 1,
        "document_id": "a1b2c3d4-..."
      },
      "score": 0.95
    }
  ],
  "question": "What is machine learning?",
  "timestamp": "2024-01-15T11:05:00",
  "processing_time_ms": 245.3
}
```

**cURL Example:**
```bash
curl -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"question": "What is machine learning?", "top_k": 5}' \
  http://localhost:8000/api/v1/query
```

**Python Example:**
```python
import requests

url = "http://localhost:8000/api/v1/query"
headers = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json"
}
data = {
    "question": "What is machine learning?",
    "top_k": 5,
    "return_chunks": True
}

response = requests.post(url, headers=headers, json=data)
result = response.json()

print(f"Answer: {result['answer']}")
print(f"Processing time: {result['processing_time_ms']}ms")
```

## System Endpoints

### Health Check

**Endpoint:** `GET /api/v1/health`

**No authentication required**

**Response:** `200 OK`
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2024-01-15T11:10:00",
  "services": {
    "api": "running",
    "vector_store": "available",
    "llm": "configured"
  }
}
```

### Get Version

**Endpoint:** `GET /api/v1/version`

**Response:** `200 OK`
```json
{
  "version": "1.0.0",
  "name": "RAGenius API",
  "description": "REST API for RAGenius - AI Research Assistant"
}
```

## Rate Limiting

All endpoints are rate limited to **30 requests per minute per user**.

### Rate Limit Headers

Every response includes:

```
X-RateLimit-Limit: 30
X-RateLimit-Remaining: 25
X-RateLimit-Reset: 1705320000
```

### Rate Limit Exceeded

**Response:** `429 Too Many Requests`
```json
{
  "detail": "Rate limit exceeded. Try again in 45 seconds."
}
```

**Headers:**
```
Retry-After: 45
X-RateLimit-Limit: 30
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1705320045
```

## Error Responses

### Validation Error (422)

```json
{
  "error": "Validation Error",
  "detail": "Request validation failed",
  "errors": [
    {
      "field": "body -> question",
      "message": "field required",
      "type": "value_error.missing"
    }
  ],
  "timestamp": "2024-01-15T11:15:00"
}
```

### Unauthorized (401)

```json
{
  "detail": "Invalid or expired token"
}
```

### Forbidden (403)

```json
{
  "detail": "Missing or invalid authorization header"
}
```

### Not Found (404)

```json
{
  "detail": "No documents indexed. Please upload documents first."
}
```

### Conflict (409)

```json
{
  "detail": "Username already exists"
}
```

### Internal Server Error (500)

```json
{
  "error": "Internal Server Error",
  "detail": "An unexpected error occurred",
  "timestamp": "2024-01-15T11:20:00"
}
```

## Complete Workflow Example

### Python Client Example

```python
import requests
from pathlib import Path

# Base URL
BASE_URL = "http://localhost:8000"

# 1. Register
response = requests.post(
    f"{BASE_URL}/api/v1/auth/register",
    json={
        "username": "researcher",
        "password": "SecurePass123!",
        "email": "researcher@example.com",
        "name": "Research User"
    }
)
print(f"Registered: {response.status_code}")

# 2. Login
response = requests.post(
    f"{BASE_URL}/api/v1/auth/login",
    json={
        "username": "researcher",
        "password": "SecurePass123!"
    }
)
token = response.json()["access_token"]
print(f"Token: {token[:20]}...")

# 3. Upload document
headers = {"Authorization": f"Bearer {token}"}
files = {"file": open("paper.pdf", "rb")}
response = requests.post(
    f"{BASE_URL}/api/v1/documents/upload",
    headers=headers,
    files=files
)
print(f"Uploaded: {response.json()['filename']}")

# 4. List documents
response = requests.get(
    f"{BASE_URL}/api/v1/documents",
    headers=headers
)
print(f"Documents: {response.json()['total_count']}")

# 5. Ask question
response = requests.post(
    f"{BASE_URL}/api/v1/query",
    headers=headers,
    json={
        "question": "What are the main findings?",
        "top_k": 3
    }
)
result = response.json()
print(f"Answer: {result['answer'][:100]}...")
print(f"Time: {result['processing_time_ms']}ms")
```

### JavaScript/Fetch Example

```javascript
const BASE_URL = 'http://localhost:8000';

// 1. Login
const login = await fetch(`${BASE_URL}/api/v1/auth/login`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    username: 'researcher',
    password: 'SecurePass123!'
  })
});
const { access_token } = await login.json();

// 2. Upload document
const formData = new FormData();
formData.append('file', fileInput.files[0]);

const upload = await fetch(`${BASE_URL}/api/v1/documents/upload`, {
  method: 'POST',
  headers: { 'Authorization': `Bearer ${access_token}` },
  body: formData
});
const uploadResult = await upload.json();
console.log('Uploaded:', uploadResult.filename);

// 3. Query documents
const query = await fetch(`${BASE_URL}/api/v1/query`, {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${access_token}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    question: 'What are the key insights?',
    top_k: 5
  })
});
const result = await query.json();
console.log('Answer:', result.answer);
```

## Integration with Streamlit UI

The API runs independently but shares the same backend:

```bash
# Terminal 1: Run API
uvicorn api.main:app --reload --port 8000

# Terminal 2: Run Streamlit UI
streamlit run app_secure.py
```

Both use:
- Same user authentication system
- Same document storage
- Same FAISS indices
- Same RAG engine

## Development

### Run API in Development Mode

```bash
# With auto-reload
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

# With debug logging
uvicorn api.main:app --reload --log-level debug
```

### Run API Tests

```bash
pytest tests/test_api.py -v
```

### Generate OpenAPI Schema

```python
from api.main import app
import json

# Get OpenAPI schema
schema = app.openapi()

# Save to file
with open('openapi.json', 'w') as f:
    json.dump(schema, f, indent=2)
```

## Production Deployment

### Environment Variables

```env
# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
DEBUG=False

# Rate Limiting
RATE_LIMIT_CALLS_PER_MINUTE=30

# Authentication (already in .env)
JWT_SECRET_KEY=<your_secret>
TOKEN_EXPIRY_HOURS=24
```

### Run with Gunicorn (Production)

```bash
# Install gunicorn
pip install gunicorn

# Run with workers
gunicorn api.main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --timeout 120
```

### Docker Deployment

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Security Best Practices

1. **Always use HTTPS in production**
2. **Rotate JWT secrets regularly**
3. **Set strong password requirements**
4. **Monitor rate limit violations**
5. **Keep dependencies updated**
6. **Use environment variables for secrets**
7. **Implement request logging**
8. **Add CORS restrictions for production**

## Support

- **Documentation**: http://localhost:8000/docs
- **Issues**: GitHub Issues
- **Email**: support@ragenius.ai

---

**Built with FastAPI 🚀 | Secured with JWT 🔐 | Powered by RAG 🤖**
