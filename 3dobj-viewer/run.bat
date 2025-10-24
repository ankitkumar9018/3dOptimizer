@echo off
REM Quick start script for 3D Object Viewer (Windows)

echo ===================================
echo 3D Object Viewer - Quick Start
echo ===================================
echo.

REM Check if uv is installed
where uv >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo X uv is not installed!
    echo Install it from: https://github.com/astral-sh/uv
    exit /b 1
)

echo + uv found

REM Check if virtual environment exists
if not exist ".venv" (
    echo.
    echo Creating virtual environment...
    uv venv
    echo + Virtual environment created
)

REM Activate virtual environment
echo.
echo Activating virtual environment...
call .venv\Scripts\activate.bat
echo + Virtual environment activated

REM Install dependencies
echo.
echo Installing dependencies...
uv pip install -e .
echo + Dependencies installed

REM Start the server
echo.
echo ===================================
echo Starting server...
echo ===================================
echo.
echo Open your browser to: http://localhost:8000
echo.
echo Press Ctrl+C to stop the server
echo.

python -m viewer.main
