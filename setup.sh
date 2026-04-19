#!/bin/bash
# Quick setup script for Linux/macOS

echo "========================================"
echo "OCR Textract Setup - Linux/macOS"
echo "========================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed"
    echo "Please install Python 3.7+ from python.org"
    exit 1
fi

echo "[1/4] Python found"
python3 --version

echo ""
echo "[2/4] Installing dependencies..."
pip3 install -r requirements.txt

if [ $? -ne 0 ]; then
    echo "Error: Failed to install dependencies"
    exit 1
fi

echo ""
echo "[3/4] Creating .env file..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "Created .env file - EDIT THIS WITH YOUR AWS CREDENTIALS!"
else
    echo ".env file already exists"
fi

echo ""
echo "[4/4] Testing setup..."
python3 test_setup.py

echo ""
echo "========================================"
echo "Setup complete!"
echo "========================================"
echo ""
echo "Next steps:"
echo "1. Edit .env file with your AWS credentials"
echo "2. Place images in: input_images/"
echo "3. Run: python3 ocr_textract.py"
echo ""
