@echo off
echo =====================================================================
echo  DevUpdate AI - Developer Release Digest Launcher
echo =====================================================================

:: Check Python installation
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not added to your PATH.
    echo Please install Python 3.10 or higher from https://www.python.org/
    pause
    exit /b 1
)

:: Create data directory if not present
if not exist "data" mkdir data

:: Check if .env exists, if not copy from .env.example
if not exist ".env" (
    echo [INFO] Creating .env file from .env.example...
    copy .env.example .env >nul
)

:: Install dependencies
echo [INFO] Installing / verifying dependencies from requirements.txt...
pip install -r requirements.txt

:: Launch backend server
echo [INFO] Starting DevUpdate AI FastAPI Server on http://localhost:8000 ...
echo [INFO] Press Ctrl+C to terminate the server.
echo =====================================================================

start http://localhost:8000
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

pause
