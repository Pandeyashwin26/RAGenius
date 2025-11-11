# RAGenius Setup Script for Windows PowerShell
# This script helps you set up RAGenius quickly

Write-Host "================================" -ForegroundColor Cyan
Write-Host "   RAGenius Setup Assistant    " -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan
Write-Host ""

# Check Python installation
Write-Host "Checking Python installation..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✓ Found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Python not found. Please install Python 3.8 or higher." -ForegroundColor Red
    exit 1
}

# Create virtual environment
Write-Host "`nCreating virtual environment..." -ForegroundColor Yellow
if (Test-Path "venv") {
    Write-Host "✓ Virtual environment already exists" -ForegroundColor Green
} else {
    python -m venv venv
    Write-Host "✓ Virtual environment created" -ForegroundColor Green
}

# Activate virtual environment
Write-Host "`nActivating virtual environment..." -ForegroundColor Yellow
& ".\venv\Scripts\Activate.ps1"

# Install dependencies
Write-Host "`nInstalling dependencies..." -ForegroundColor Yellow
Write-Host "This may take a few minutes..." -ForegroundColor Gray
pip install -r requirements.txt --quiet
Write-Host "✓ Dependencies installed" -ForegroundColor Green

# Create .env file
Write-Host "`nSetting up configuration..." -ForegroundColor Yellow
if (Test-Path ".env") {
    Write-Host "✓ .env file already exists" -ForegroundColor Green
} else {
    Copy-Item ".env.example" ".env"
    Write-Host "✓ Created .env file from template" -ForegroundColor Green
    Write-Host "`n⚠ IMPORTANT: You need to add your OpenAI API key to .env file" -ForegroundColor Magenta
}

# Create necessary directories
Write-Host "`nCreating directories..." -ForegroundColor Yellow
@("data", "uploads", "credentials", "logs") | ForEach-Object {
    if (-not (Test-Path $_)) {
        New-Item -ItemType Directory -Path $_ | Out-Null
        Write-Host "✓ Created $_ directory" -ForegroundColor Green
    }
}

# Summary
Write-Host "`n================================" -ForegroundColor Cyan
Write-Host "   Setup Complete!              " -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Open .env file and add your OpenAI API key" -ForegroundColor White
Write-Host "2. Run: streamlit run app.py" -ForegroundColor White
Write-Host "3. Upload documents and start asking questions!" -ForegroundColor White
Write-Host ""
Write-Host "For help, see README.md or QUICKSTART.md" -ForegroundColor Gray
Write-Host ""
