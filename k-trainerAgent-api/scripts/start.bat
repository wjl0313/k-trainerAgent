@echo off
echo ========================================
echo K-Trainer Agent System Startup Script
echo ========================================
echo.

REM Check if virtual environment exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
    echo Virtual environment created.
    echo.
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install/Update dependencies
echo Installing/Updating dependencies...
pip install -q --upgrade pip
pip install -q -r requirements.txt
echo Dependencies installed.
echo.

REM Check for .env file
if not exist ".env" (
    echo Creating .env file from template...
    copy .env.example .env
    echo Please edit .env file with your configuration!
    pause
)

REM Create necessary directories
echo Creating necessary directories...
if not exist "data\k-trainer" mkdir "data\k-trainer"
if not exist "logs" mkdir "logs"
if not exist "temp" mkdir "temp"
echo Directories created.
echo.

REM Start Redis using Docker (if available)
docker --version >nul 2>&1
if %errorlevel% == 0 (
    echo Starting Redis with Docker...
    docker run -d -p 6379:6379 --name k-trainer-redis redis:alpine >nul 2>&1
    if %errorlevel% == 0 (
        echo Redis started successfully.
    ) else (
        echo Redis might already be running.
    )
) else (
    echo Docker not found. Please ensure Redis is running manually.
)
echo.

REM Start Celery worker in background
echo Starting Celery worker...
start /B celery -A app.core.celery worker --loglevel=info --logfile=logs/celery.log
echo Celery worker started in background.
echo.

REM Start FastAPI application
echo Starting FastAPI application...
echo ========================================
echo Application running at http://localhost:8000
echo API docs available at http://localhost:8000/docs
echo Press Ctrl+C to stop
echo ========================================
echo.

python main.py
