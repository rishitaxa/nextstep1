#!/bin/bash
set -e

echo "🚀 Starting NextStep API..."

# Wait for database
echo "⏳ Waiting for database..."
until pg_isready -h "${DATABASE_HOST:-db}" -p "${DATABASE_PORT:-5432}" -U "${POSTGRES_USER:-nextstep}" -d "${POSTGRES_DB:-nextstep}"; do
    sleep 2
done
echo "✅ Database ready"

# Wait for Redis
echo "⏳ Waiting for Redis..."
until redis-cli -h "${REDIS_HOST:-redis}" -p "${REDIS_PORT:-6379}" -a "${REDIS_PASSWORD:-}" ping 2>/dev/null | grep -q PONG; do
    sleep 2
done
echo "✅ Redis ready"

# Run migrations
echo "🔄 Running database migrations..."
alembic upgrade head

# Seed database (idempotent)
echo "🌱 Seeding database..."
python -m app.seed

# Start application
echo "🎯 Starting application..."
exec "$@"