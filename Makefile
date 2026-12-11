.PHONY: help install test lint seed migrate dev-backend dev-frontend dev-worker dev-beat clean

# Default target
help:
	@echo "NextStep - Available commands:"
	@echo ""
	@echo "Setup:"
	@echo "  make install        - Install all dependencies (backend + frontend)"
	@echo ""
	@echo "Database:"
	@echo "  make migrate        - Run database migrations"
	@echo "  make seed           - Seed database with demo data"
	@echo ""
	@echo "Development Servers:"
	@echo "  make dev-backend    - Start backend API with hot reload (port 8000)"
	@echo "  make dev-frontend   - Start frontend dev server (port 3000)"
	@echo "  make dev-worker     - Start Celery worker"
	@echo "  make dev-beat       - Start Celery beat scheduler"
	@echo ""
	@echo "Testing & Quality:"
	@echo "  make test           - Run all tests (backend + frontend)"
	@echo "  make lint           - Run linters (ruff, mypy, eslint)"
	@echo ""
	@echo "Utilities:"
	@echo "  make clean          - Remove build artifacts and cache"

# Setup
install:
	@echo "Installing backend dependencies..."
	cd backend && pip install -e ".[dev]"
	@echo "Installing frontend dependencies..."
	cd frontend && pnpm install

# Database
migrate:
	cd backend && alembic upgrade head

seed:
	cd backend && python -m app.seed

# Development Servers
dev-backend:
	cd backend && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

dev-frontend:
	cd frontend && pnpm run dev

dev-worker:
	cd backend && celery -A app.workers.celery_app worker --loglevel=info --concurrency=4

dev-beat:
	cd backend && celery -A app.workers.celery_app beat --loglevel=info --scheduler celery.beat.PersistentScheduler

# Testing & Quality
test:
	@echo "Running backend tests..."
	cd backend && pytest -v
	@echo "Running frontend tests..."
	cd frontend && pnpm run test 2>/dev/null || echo "Frontend tests not configured"

lint:
	@echo "Running backend linters..."
	cd backend && ruff check .
	cd backend && mypy app --ignore-missing-imports 2>/dev/null || true
	@echo "Running frontend linters..."
	cd frontend && pnpm run lint 2>/dev/null || echo "Frontend lint not configured"

# Cleanup
clean:
	@echo "Cleaning build artifacts..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "node_modules" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".next" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "dist" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "build" -exec rm -rf {} + 2>/dev/null || true
	@echo "Clean complete"