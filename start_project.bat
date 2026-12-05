@echo off
setlocal enabledelayedexpansion

echo ============================================================
echo   ImmoPredict Maroc - SaaS Platform Startup
echo ============================================================

where docker >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker is not installed or not in PATH.
    echo Install Docker Desktop for Windows and ensure it is running.
    pause
    exit /b 1
)

docker info >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker daemon is not running.
    echo Please start Docker Desktop and wait until it is ready.
    pause
    exit /b 1
)

if not exist ".env" (
    echo [INFO] .env file not found. Creating .env from .env.example...
    copy ".env.example" ".env" >nul
    echo [WARN] Please review .env secrets before deploying to production!
)

echo [1/3] Building and starting PostgreSQL, FastAPI Backend, and React Frontend...
docker compose up -d --build
if errorlevel 1 (
    echo [ERROR] docker compose failed. Run "docker compose logs" for details.
    pause
    exit /b 1
)

echo [2/3] Waiting for Backend health check at http://localhost:8000/api/v1/health ...
set /a attempts=0
:wait_health
set /a attempts+=1
curl -fsS http://localhost:8000/api/v1/health >nul 2>&1
if not errorlevel 1 goto healthy
if !attempts! GEQ 30 (
    echo [ERROR] Backend did not become healthy in time.
    echo Troubleshooting:
    echo   1. Check logs: docker compose logs backend
    echo   2. Check DB:   docker compose logs postgres
    pause
    exit /b 1
)
timeout /t 2 /nobreak >nul
goto wait_health

:healthy
echo [3/3] All services are healthy!
echo.
echo   Frontend URL : http://localhost:3000
echo   Backend API  : http://localhost:8000/docs
echo   Health Check : http://localhost:8000/api/v1/health
echo.
echo To view logs:  docker compose logs -f
echo To stop:       docker compose down
echo ============================================================
endlocal
