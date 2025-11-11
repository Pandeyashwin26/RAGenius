# Analytics Dashboard Launcher
# Start the RAGenius analytics dashboard

Write-Host "Starting RAGenius Analytics Dashboard..." -ForegroundColor Green

# Activate virtual environment
& .\venv\Scripts\Activate.ps1

# Run analytics dashboard
streamlit run analytics/dashboard.py --server.port 8502

Write-Host "`nDashboard stopped." -ForegroundColor Yellow
