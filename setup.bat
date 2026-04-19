@echo off
REM Quick setup script for Windows

echo ========================================
echo OCR Textract Setup - Windows
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python 3.7+ from python.org
    pause
    exit /b 1
)

echo [1/4] Python found
python --version

echo.
echo [2/4] Installing dependencies...
pip install -r requirements.txt

if errorlevel 1 (
    echo Error: Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo [3/4] Creating .env file...
if not exist .env (
    copy .env.example .env
    echo Created .env file - EDIT THIS WITH YOUR AWS CREDENTIALS!
) else (
    echo .env file already exists
)

echo.
echo [4/4] Testing setup...
python test_setup.py

echo.
echo ========================================
echo Setup complete!
echo ========================================
echo.
echo Next steps:
echo 1. Edit .env file with your AWS credentials
echo 2. Place images in: input_images/
echo 3. Run: python ocr_textract.py
echo.
pause
