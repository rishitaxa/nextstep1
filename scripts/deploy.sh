#!/bin/bash
# Deploy NextStep to production server
# Run from the project root on the server

set -euo pipefail

PROJECT_DIR="/opt/nextstep"
COMPOSE_FILE="docker-compose.prod.yml"
ENV_FILE=".env.production"

cd "$PROJECT_DIR"

echo "🚀 Starting NextStep deployment..."

# Check required files
if [ ! -f "$ENV_FILE" ]; then
    echo "❌ $ENV_FILE not found! Copy from .env.production.example and fill in values."
    exit 1
fi

if [ ! -f "$COMPOSE_FILE" ]; then
    echo "❌ $COMPOSE_FILE not found!"
    exit 1
fi

# Load environment
set -a
source "$ENV_FILE"
set +a

# Validate required secrets
required_vars=("JWT_SECRET" "JWT_REFRESH_SECRET" "POSTGRES_PASSWORD" "REDIS_PASSWORD")
for var in "${required_vars[@]}"; do
    if [ -z "${!var:-}" ] || [[ "${!var}" == "CHANGE_ME"* ]]; then
        echo "❌ $var is not set or uses default value in $ENV_FILE"
        exit 1
    fi
done

# Pull latest images
echo "📥 Pulling latest images..."
docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" pull

# Build images locally (fallback if not using registry)
# docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" build

# Run database migrations
echo "🔄 Running database migrations..."
docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" run --rm api alembic upgrade head

# Start services with zero-downtime
echo "🔄 Starting services..."
docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" up -d --remove-orphans

# Wait for health checks
echo "⏳ Waiting for services to be healthy..."
sleep 10

# Health check
max_attempts=30
attempt=0
while [ $attempt -lt $max_attempts ]; do
    if curl -sf http://localhost/health > /dev/null 2>&1; then
        echo "✅ Health check passed"
        break
    fi
    attempt=$((attempt + 1))
    echo "Waiting for health check... ($attempt/$max_attempts)"
    sleep 5
done

if [ $attempt -eq $max_attempts ]; then
    echo "❌ Health check failed after $max_attempts attempts"
    echo "Rolling back..."
    docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" down
    exit 1
fi

# Check API readiness
if curl -sf http://localhost/api/v1/ready > /dev/null 2>&1; then
    echo "✅ API ready check passed"
else
    echo "⚠️ API not ready, but health check passed"
fi

# Clean up old images
echo "🧹 Cleaning up old images..."
docker image prune -f

echo "✅ Deployment complete!"
echo ""
echo "Services running:"
docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" ps