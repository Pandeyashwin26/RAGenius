# Start RAGenius API Server
# This script starts the FastAPI server

Write-Host "🚀 Starting RAGenius API Server..." -ForegroundColor Green

# Activate virtual environment
& ".\venv\Scripts\Activate.ps1"

# Check if FastAPI is installed
try {
    python -c "import fastapi" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "⚠️  FastAPI not found. Installing dependencies..." -ForegroundColor Yellow
        pip install fastapi uvicorn[standard] python-multipart httpx aiofiles
    }
} catch {
    Write-Host "⚠️  Installing FastAPI dependencies..." -ForegroundColor Yellow
    pip install fastapi uvicorn[standard] python-multipart httpx aiofiles
}

Write-Host ""
Write-Host "✅ API Server starting..." -ForegroundColor Green
Write-Host ""
Write-Host "📍 API Documentation:" -ForegroundColor Cyan
Write-Host "   - Swagger UI: http://localhost:8000/docs" -ForegroundColor White
Write-Host "   - ReDoc:      http://localhost:8000/redoc" -ForegroundColor White
Write-Host "   - Health:     http://localhost:8000/api/v1/health" -ForegroundColor White
Write-Host ""
Write-Host "🔐 Authentication:" -ForegroundColor Cyan
Write-Host "   - Register:   POST /api/v1/auth/register" -ForegroundColor White
Write-Host "   - Login:      POST /api/v1/auth/login" -ForegroundColor White
Write-Host ""
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow
Write-Host ""

# Start uvicorn server
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
