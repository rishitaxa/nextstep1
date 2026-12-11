#!/bin/bash
# Backup NextStep database
# Run via cron: 0 2 * * * /opt/nextstep/scripts/backup.sh

set -euo pipefail

PROJECT_DIR="/opt/nextstep"
BACKUP_DIR="/opt/nextstep/backups"
RETENTION_DAYS=14
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="${BACKUP_DIR}/nextstep_${DATE}.sql.gz"

cd "$PROJECT_DIR"

# Load environment
if [ -f ".env.production" ]; then
    set -a
    source .env.production
    set +a
fi

# Create backup directory
mkdir -p "$BACKUP_DIR"

echo "📦 Starting database backup..."

# Perform backup
docker compose -f docker-compose.prod.yml exec -T db pg_dump -U nextstep -d nextstep | gzip > "$BACKUP_FILE"

if [ $? -eq 0 ]; then
    echo "✅ Backup saved to $BACKUP_FILE"
    
    # Get backup size
    size=$(du -h "$BACKUP_FILE" | cut -f1)
    echo "📊 Backup size: $size"
    
    # Clean old backups
    find "$BACKUP_DIR" -name "nextstep_*.sql.gz" -mtime +$RETENTION_DAYS -delete
    echo "🧹 Cleaned backups older than $RETENTION_DAYS days"
    
    # Optional: Upload to S3
    if [ -n "${S3_BUCKET:-}" ] && [ -n "${AWS_ACCESS_KEY_ID:-}" ] && [ -n "${AWS_SECRET_ACCESS_KEY:-}" ]; then
        echo "☁️ Uploading to S3..."
        aws s3 cp "$BACKUP_FILE" "s3://${S3_BUCKET}/nextstep/$(basename "$BACKUP_FILE")" --storage-class STANDARD_IA
        echo "✅ Uploaded to S3"
    fi
else
    echo "❌ Backup failed!"
    exit 1
fi

# List current backups
echo ""
echo "Current backups:"
ls -lh "$BACKUP_DIR"/nextstep_*.sql.gz 2>/dev/null | tail -10