# Makefile for K-Trainer Agent System

.PHONY: help install dev test clean run docker-up docker-down format lint

help:
	@echo "Available commands:"
	@echo "  install    - Install production dependencies"
	@echo "  dev        - Install development dependencies"
	@echo "  test       - Run tests with coverage"
	@echo "  clean      - Clean up temporary files"
	@echo "  run        - Run the application locally"
	@echo "  docker-up  - Start services with Docker Compose"
	@echo "  docker-down - Stop Docker Compose services"
	@echo "  format     - Format code with black"
	@echo "  lint       - Run linting checks"

install:
	pip install --upgrade pip
	pip install -r requirements.txt

dev: install
	pip install pytest pytest-asyncio pytest-cov black flake8 mypy

test:
	pytest tests/ -v --cov=app --cov-report=html --cov-report=term

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name "*.tmp" -delete
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -rf .coverage
	rm -rf logs/*.log

run:
	python main.py

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-build:
	docker-compose build

format:
	black app/ tests/ --line-length 100

lint:
	flake8 app/ tests/ --max-line-length 100
	mypy app/ --ignore-missing-imports

celery-worker:
	celery -A app.core.celery worker --loglevel=info

celery-beat:
	celery -A app.core.celery beat --loglevel=info

redis-start:
	docker run -d -p 6379:6379 --name k-trainer-redis redis:alpine

redis-stop:
	docker stop k-trainer-redis && docker rm k-trainer-redis

setup-env:
	cp .env.example .env
	@echo "Please edit .env file with your configuration"

create-dirs:
	mkdir -p data/k-trainer logs temp

init: setup-env create-dirs install
	@echo "Project initialized. Edit .env file and run 'make run' to start."
