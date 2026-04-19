"""
Quick test script to verify AWS Textract credentials and connectivity.
Run this before processing images to ensure everything is configured correctly.

Usage:
    python test_setup.py
"""

import logging
import boto3
from botocore.exceptions import BotoCoreError, ClientError
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_credentials():
    """Test if AWS credentials are configured."""
    try:
        sts = boto3.client('sts')
        identity = sts.get_caller_identity()
        logger.info("✓ AWS credentials found!")
        logger.info(f"  Account: {identity['Account']}")
        logger.info(f"  User: {identity['Arn']}")
        return True
    except Exception as e:
        logger.error(f"✗ AWS credentials not found: {str(e)}")
        return False

def test_textract_access():
    """Test if Textract service is accessible."""
    try:
        client = boto3.client('textract', region_name='us-east-1')
        # This simple call tests connectivity
        client.get_document_analysis(JobId='test')
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == 'InvalidJobId':
            # This error is expected (invalid job ID), but it means the service is accessible
            logger.info("✓ Textract service is accessible!")
            return True
        else:
            logger.error(f"✗ Textract access error: {error_code}")
            return False
    except Exception as e:
        logger.error(f"✗ Cannot access Textract: {str(e)}")
        return False

def test_folders():
    """Test if required folders exist."""
    from pathlib import Path
    
    input_folder = Path('./input_images')
    output_folder = Path('./output_json')
    
    if input_folder.exists():
        logger.info(f"✓ Input folder exists: {input_folder}")
    else:
        logger.warning(f"⊘ Input folder missing: {input_folder}")
    
    if output_folder.exists():
        logger.info(f"✓ Output folder exists: {output_folder}")
    else:
        logger.warning(f"⊘ Output folder missing: {output_folder}")

def main():
    logger.info("=" * 50)
    logger.info("Testing AWS Textract Setup")
    logger.info("=" * 50)
    
    creds_ok = test_credentials()
    textract_ok = test_textract_access()
    test_folders()
    
    logger.info("=" * 50)
    if creds_ok and textract_ok:
        logger.info("✓ All tests passed! Ready to process images.")
    else:
        logger.warning("⚠ Some tests failed. Check configuration.")
    logger.info("=" * 50)

if __name__ == '__main__':
    main()
