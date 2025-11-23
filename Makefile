.PHONY: help install dev build up down logs clean test

help:
	@echo "Congressional Stock Trading Tracker - Available Commands:"
	@echo ""
	@echo "  make install     - Install dependencies for backend and frontend"
	@echo "  make dev         - Start development servers"
	@echo "  make build       - Build Docker images"
	@echo "  make up          - Start Docker containers"
	@echo "  make down        - Stop Docker containers"
	@echo "  make logs        - View Docker logs"
	@echo "  make clean       - Clean up generated files"
	@echo "  make test        - Run tests"
	@echo "  make import      - Import data from all sources"
	@echo "  make analyze     - Run analytics (clusters, sectors)"
	@echo ""

install:
	@echo "Installing backend dependencies..."
	cd backend && pip install -r requirements.txt
	@echo "Installing frontend dependencies..."
	cd frontend && npm install

dev-backend:
	cd backend && uvicorn main:app --reload

dev-frontend:
	cd frontend && npm run dev

build:
	docker-compose build

up:
	docker-compose up -d
	@echo "Application started!"
	@echo "Frontend: http://localhost:3000"
	@echo "Backend API: http://localhost:8000"
	@echo "API Docs: http://localhost:8000/docs"

down:
	docker-compose down

logs:
	docker-compose logs -f

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	cd frontend && rm -rf .next node_modules

test:
	cd backend && pytest

import:
	cd backend && python scripts/import_data.py all

analyze:
	curl -X POST "http://localhost:8000/api/clusters/detect?lookback_days=7&min_politicians=3"
	curl -X POST "http://localhost:8000/api/sectors/analyze?period_days=30"

db-init:
	cd backend && python scripts/init_db.py

db-migrate:
	cd backend && alembic upgrade head
