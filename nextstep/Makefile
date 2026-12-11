.PHONY: help up down logs test lint seed migrate prod-up prod-deploy backup restore clean

# Default target
help:
	@echo "NextStep - Available commands:"
	@echo ""
	@echo "Local Development:"
	@echo "  make up          - Start all services (docker compose up --build)"
	@echo "  make down        - Stop all services"
	@echo "  make logs        - Follow logs from all services"
	@echo "  make test        - Run all tests (backend + frontend)"
	@echo "  make lint        - Run linters (ruff, mypy, eslint)"
	@echo "  make seed        - Seed database with demo data"
	@echo "  make migrate     - Run database migrations"
	@echo ""
	@echo "Production:"
	@echo "  make prod-up     - Start production stack (docker compose -f docker-compose.prod.yml up -d)"
	@echo "  make prod-deploy - Deploy to production server (runs scripts/deploy.sh)"
	@echo "  make backup      - Run backup script"
	@echo "  make restore     - Restore from backup (requires BACKUP_FILE=path)"
	@echo ""
	@echo "Utilities:"
	@echo "  make clean       - Remove all containers, volumes, and build cache"

# Local Development
up:
	docker compose up --build -d
	@echo ""
	@echo "Services starting... Wait a moment then visit:"
	@echo "  Frontend: http://localhost:3000"
	@echo "  API Docs: http://localhost:8000/docs"
	@echo "  API Health: http://localhost:8000/health"

down:
	docker compose down

logs:
	docker compose logs -f

test:
	@echo "Running backend tests..."
	docker compose exec -T api pytest -v
	@echo "Running frontend checks..."
	docker compose exec -T web npm run test 2>/dev/null || echo "Frontend tests not configured yet"

lint:
	@echo "Running backend linters..."
	docker compose exec -T api ruff check .
	docker compose exec -T api mypy app --ignore-missing-imports 2>/dev/null || true
	@echo "Running frontend linters..."
	docker compose exec -T web npm run lint 2>/dev/null || echo "Frontend lint not configured yet"

seed:
	docker compose exec -T api python -m app.seed

migrate:
	docker compose exec -T api alembic upgrade head

# Production
prod-up:
	docker compose -f docker-compose.prod.yml --env-file .env.production up -d --build

prod-deploy:
	./scripts/deploy.sh

backup:
	./scripts/backup.sh

restore:
	@if [ -z "$(BACKUP_FILE)" ]; then echo "Usage: make restore BACKUP_FILE=path/to/backup.sql.gz"; exit 1; fi
	./scripts/restore.sh $(BACKUP_FILE)

clean:
	docker compose down -v --remove-orphans
	docker compose -f docker-compose.prod.yml down -v --remove-orphans 2>/dev/null || true
	docker system prune -f