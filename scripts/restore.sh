#!/bin/bash
# Restore NextStep database from backup
# Usage: ./scripts/restore.sh <backup-file>

set -euo pipefail

if [ $# -ne 1 ]; then
    echo "Usage: $0 <backup-file>"
    echo "Example: $0 /opt/nextstep/backups/nextstep_20241210_020000.sql.gz"
    exit 1
fi

BACKUP_FILE="$1"
PROJECT_DIR="/opt/nextstep"

if [ ! -f "$BACKUP_FILE" ]; then
    echo "❌ Backup file not found: $BACKUP_FILE"
    exit 1
fi

cd "$PROJECT_DIR"

# Load environment
if [ -f ".env.production" ]; then
    set -a
    source .env.production
    set +a
fi

echo "⚠️  This will REPLACE the current database with the backup!"
echo "Backup file: $BACKUP_FILE"
echo ""
read -p "Are you sure you want to continue? (yes/no): " confirm

if [ "$confirm" != "yes" ]; then
    echo "Aborted."
    exit 1
fi

echo "🛑 Stopping services..."
docker compose -f docker-compose.prod.yml stop api worker beat web

echo "🗑️  Dropping and recreating database..."
docker compose -f docker-compose.prod.yml exec -T db psql -U nextstep -c "DROP DATABASE IF EXISTS nextstep; CREATE DATABASE nextstep;"

echo "📥 Restoring from backup..."
gunzip -c "$BACKUP_FILE" | docker compose -f docker-compose.prod.yml exec -T db psql -U nextstep -d nextstep

if [ $? -eq 0 ]; then
    echo "✅ Database restored successfully"
    
    echo "🔄 Running migrations..."
    docker compose -f docker-compose.prod.yml run --rm api alembic upgrade head
    
    echo "🚀 Starting services..."
    docker compose -f docker-compose.prod.yml start api worker beat web
    
    echo "✅ Restore complete!"
else
    echo "❌ Restore failed!"
    exit 1
fi