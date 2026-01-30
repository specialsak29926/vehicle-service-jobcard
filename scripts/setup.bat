@echo off
REM Vehicle Service JobCard - Setup Script for Windows
REM Run this script to start all services and run migrations

echo ===================================
echo Vehicle Service JobCard Setup
echo ===================================

cd /d "%~dp0\.."

REM Check if Docker is running
docker info > nul 2>&1
if errorlevel 1 (
    echo Error: Docker is not running. Please start Docker first.
    exit /b 1
)

echo.
echo Step 1: Starting Docker containers...
docker-compose up -d

echo.
echo Waiting for services to be ready...
timeout /t 10 /nobreak > nul

echo.
echo Step 2: Running database migrations...
docker-compose exec -T backend alembic upgrade head

echo.
echo ===================================
echo Setup Complete!
echo ===================================
echo.
echo Services running at:
echo   - Backend API:    http://localhost:8000
echo   - API Docs:       http://localhost:8000/docs
echo   - MinIO Console:  http://localhost:9001
echo     (Username: minioadmin, Password: minioadmin123)
echo.
echo To view logs:
echo   docker-compose logs -f
echo.
echo To stop all services:
echo   docker-compose down
echo.

pause
