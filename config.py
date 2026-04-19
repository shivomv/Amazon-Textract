"""
Configuration module for AWS Textract OCR script
Loads settings from environment variables with fallback defaults
"""

import os
from pathlib import Path

# Get the project root directory
PROJECT_ROOT = Path(__file__).parent

# Input and Output folders
INPUT_FOLDER = os.getenv('OCR_INPUT_FOLDER', str(PROJECT_ROOT / 'input_images'))
OUTPUT_FOLDER = os.getenv('OCR_OUTPUT_FOLDER', str(PROJECT_ROOT / 'output_json'))

# AWS Textract settings
AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')

# Supported image formats
SUPPORTED_FORMATS = {'.jpg', '.jpeg', '.png', '.gif', '.pdf'}

# AWS credentials (should be set via environment variables)
# AWS_ACCESS_KEY_ID
# AWS_SECRET_ACCESS_KEY
# AWS_REGION

# Logging
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')

print(f"Input folder: {INPUT_FOLDER}")
print(f"Output folder: {OUTPUT_FOLDER}")
print(f"AWS Region: {AWS_REGION}")
