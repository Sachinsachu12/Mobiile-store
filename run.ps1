# Raja Mobile Store - Bootstrap and Run Script
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host "Raja Mobile Store Platform Bootstrap" -ForegroundColor Cyan
Write-Host "=============================================" -ForegroundColor Cyan

# Check if venv exists, if not create and install
if (-not (Test-Path "venv")) {
    Write-Host "Python virtual environment not found. Creating..." -ForegroundColor Yellow
    python -m venv venv
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Error creating virtual environment!" -ForegroundColor Red
        exit $LASTEXITCODE
    }
    
    Write-Host "Installing dependencies from requirements.txt..." -ForegroundColor Yellow
    venv\Scripts\pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Error installing requirements!" -ForegroundColor Red
        exit $LASTEXITCODE
    }
}

# Run Database Seeder
Write-Host "Seeding database with mock catalog, sales history, and review sentiments..." -ForegroundColor Yellow
venv\Scripts\python -c "import sys; sys.path.insert(0, '.'); import backend.seed"
if ($LASTEXITCODE -ne 0) {
    Write-Host "Database seeding failed!" -ForegroundColor Red
    exit $LASTEXITCODE
}

# Run Web Server
Write-Host "Launching web server at http://127.0.0.1:5000..." -ForegroundColor Green
$env:PYTHONPATH="."
venv\Scripts\python backend/app.py
