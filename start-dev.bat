@echo off
REM NextStep Local Development Startup Script for Windows

echo 🚀 Starting NextStep Development Environment
echo.

REM Check if .env exists
if not exist .env (
    echo ⚠️  .env file not found. Creating from .env.example...
    copy .env.example .env
    echo ✅ Created .env file. Please review and update as needed.
    echo.
)

REM Check Python
echo 🐍 Checking Python...
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo ❌ Python 3.12+ is required but not found.
    exit /b 1
)
python --version

REM Check Node.js
echo 📦 Checking Node.js...
where node >nul 2>nul
if %errorlevel% neq 0 (
    echo ❌ Node.js 20+ is required but not found.
    exit /b 1
)
node --version

REM Check pnpm
echo 📦 Checking pnpm...
where pnpm >nul 2>nul
if %errorlevel% neq 0 (
    echo ⚠️  pnpm not found. Installing via corepack...
    corepack enable && corepack prepare pnpm@latest --activate
)
pnpm --version

REM Check PostgreSQL
echo 🐘 Checking PostgreSQL...
where psql >nul 2>nul
if %errorlevel% neq 0 (
    echo ⚠️  PostgreSQL client (psql) not found. Make sure PostgreSQL 16+ is installed and running.
)

REM Check Redis
echo 🔴 Checking Redis...
where redis-cli >nul 2>nul
if %errorlevel% neq 0 (
    echo ⚠️  Redis CLI not found. Make sure Redis 7+ is installed and running.
)

echo.
echo ✅ Prerequisites check complete
echo.
echo 📋 To start development servers, run in separate terminals:
echo.
echo   Terminal 1 - Backend API:
echo     cd backend && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
echo.
echo   Terminal 2 - Celery Worker:
echo     cd backend && celery -A app.workers.celery_app worker --loglevel=info --concurrency=4
echo.
echo   Terminal 3 - Celery Beat:
echo     cd backend && celery -A app.workers.celery_app beat --loglevel=info --scheduler celery.beat.PersistentScheduler
echo.
echo   Terminal 4 - Frontend:
echo     cd frontend && pnpm run dev
echo.
echo 🌐 Access points:
echo   Frontend: http://localhost:3000
echo   API Docs: http://localhost:8000/docs
echo   API Health: http://localhost:8000/health
echo.
echo 🔑 Demo credentials (after seeding):
echo   Email:    demo@nextstep.local
echo   Password: DemoPass123!
echo.