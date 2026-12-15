@echo off
REM Setup script for KB Optimizer (Windows)

echo Setting up KB Optimizer...
echo.

REM Check Python
py --version
if %ERRORLEVEL% NEQ 0 (
    echo Python not found! Install Python 3.11+ from python.org
    exit /b 1
)

REM Create virtual environment
echo Creating virtual environment...
py -m venv venv

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip

REM Install dependencies
echo Installing dependencies...
pip install -r requirements-dev.txt

echo.
echo Setup complete!
echo.
echo To run the demo:
echo   venv\Scripts\activate
echo   python demo.py
echo.
echo To run the full pipeline (requires API data):
echo   python src\main.py --tag python --limit 50
echo.
echo To run tests:
echo   python -m pytest tests\ -v
