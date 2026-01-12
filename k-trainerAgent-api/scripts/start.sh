#!/bin/bash

echo "========================================"
echo "K-Trainer Agent System Startup Script"
echo "========================================"
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    echo "Virtual environment created."
    echo ""
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install/Update dependencies
echo "Installing/Updating dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements.txt
echo "Dependencies installed."
echo ""

# Check for .env file
if [ ! -f ".env" ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo "Please edit .env file with your configuration!"
    read -p "Press enter to continue..."
fi

# Create necessary directories
echo "Creating necessary directories..."
mkdir -p data/k-trainer logs temp
echo "Directories created."
echo ""

# Check if Redis is running
if command -v docker &> /dev/null; then
    echo "Starting Redis with Docker..."
    docker run -d -p 6379:6379 --name k-trainer-redis redis:alpine &> /dev/null
    if [ $? -eq 0 ]; then
        echo "Redis started successfully."
    else
        echo "Redis might already be running."
    fi
else
    echo "Docker not found. Please ensure Redis is running manually."
fi
echo ""

# Start Celery worker in background
echo "Starting Celery worker..."
celery -A app.core.celery worker --loglevel=info --logfile=logs/celery.log &
CELERY_PID=$!
echo "Celery worker started with PID: $CELERY_PID"
echo ""

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "Shutting down services..."
    kill $CELERY_PID 2>/dev/null
    docker stop k-trainer-redis 2>/dev/null
    docker rm k-trainer-redis 2>/dev/null
    echo "Cleanup complete."
}

# Set trap for cleanup on script exit
trap cleanup EXIT

# Start FastAPI application
echo "Starting FastAPI application..."
echo "========================================"
echo "Application running at http://localhost:8000"
echo "API docs available at http://localhost:8000/docs"
echo "Press Ctrl+C to stop"
echo "========================================"
echo ""

python main.py
