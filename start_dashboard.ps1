# Start Monitoring Dashboard
# Launches the Streamlit admin dashboard for RAGenius

Write-Host "Starting RAGenius Monitoring Dashboard..." -ForegroundColor Green

# Activate virtual environment
& .\venv\Scripts\Activate.ps1

# Run dashboard
streamlit run monitoring/dashboard.py --server.port 8502

Write-Host "Dashboard closed." -ForegroundColor Yellow
