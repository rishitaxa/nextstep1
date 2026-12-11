#!/bin/bash
# NextStep Local Development Startup Script

set -e

echo "🚀 Starting NextStep Development Environment"
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found. Creating from .env.example..."
    cp .env.example .env
    echo "✅ Created .env file. Please review and update as needed."
    echo ""
fi

# Check Python
echo "🐍 Checking Python..."
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3.12+ is required but not found."
    exit 1
fi
python3 --version

# Check Node.js
echo "📦 Checking Node.js..."
if ! command -v node &> /dev/null; then
    echo "❌ Node.js 20+ is required but not found."
    exit 1
fi
node --version

# Check pnpm
echo "📦 Checking pnpm..."
if ! command -v pnpm &> /dev/null; then
    echo "⚠️  pnpm not found. Installing via corepack..."
    corepack enable && corepack prepare pnpm@latest --activate
fi
pnpm --version

# Check PostgreSQL
echo "🐘 Checking PostgreSQL..."
if ! command -v psql &> /dev/null; then
    echo "⚠️  PostgreSQL client (psql) not found. Make sure PostgreSQL 16+ is installed and running."
fi

# Check Redis
echo "🔴 Checking Redis..."
if ! command -v redis-cli &> /dev/null; then
    echo "⚠️  Redis CLI not found. Make sure Redis 7+ is installed and running."
fi

echo ""
echo "✅ Prerequisites check complete"
echo ""
echo "📋 To start development servers, run in separate terminals:"
echo ""
echo "  Terminal 1 - Backend API:"
echo "    cd backend && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"
echo ""
echo "  Terminal 2 - Celery Worker:"
echo "    cd backend && celery -A app.workers.celery_app worker --loglevel=info --concurrency=4"
echo ""
echo "  Terminal 3 - Celery Beat:"
echo "    cd backend && celery -A app.workers.celery_app beat --loglevel=info --scheduler celery.beat.PersistentScheduler"
echo ""
echo "  Terminal 4 - Frontend:"
echo "    cd frontend && pnpm run dev"
echo ""
echo "🌐 Access points:"
echo "  Frontend: http://localhost:3000"
echo "  API Docs: http://localhost:8000/docs"
echo "  API Health: http://localhost:8000/health"
echo ""
echo "🔑 Demo credentials (after seeding):"
echo "  Email:    demo@nextstep.local"
echo "  Password: DemoPass123!"
echo ""