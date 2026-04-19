"""
AWS Textract OCR Script for Processing Cropped Images

This script:
1. Reads all images from the input folder
2. Sends each image to AWS Textract for text extraction
3. Extracts text, line-level details, and confidence scores
4. Saves results as JSON (one file per image)

Requirements:
- boto3 (AWS SDK)
- Pillow (image validation)
- AWS credentials configured (environment variables)

Usage:
    python ocr_textract.py
"""

import json
import logging
import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
import boto3
from botocore.exceptions import BotoCoreError, ClientError
from PIL import Image

# Load environment variables from .env file if it exists
load_dotenv()

from config import (
    INPUT_FOLDER,
    OUTPUT_FOLDER,
    AWS_REGION,
    SUPPORTED_FORMATS,
    LOG_LEVEL,
)

# Configure logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def initialize_textract_client():
    """
    Initialize AWS Textract client.
    
    Returns:
        boto3.client: Textract client instance
        
    Raises:
        Exception: If credentials are not configured
    """
    try:
        client = boto3.client('textract', region_name=AWS_REGION)
        logger.info(f"Textract client initialized for region: {AWS_REGION}")
        return client
    except Exception as e:
        logger.error(f"Failed to initialize Textract client: {str(e)}")
        raise


def validate_image(image_path: Path) -> bool:
    """
    Validate that the file is a valid image.
    
    Args:
        image_path (Path): Path to the image file
        
    Returns:
        bool: True if valid, False otherwise
    """
    try:
        # Check file extension
        if image_path.suffix.lower() not in SUPPORTED_FORMATS:
            logger.warning(f"Unsupported format: {image_path.name}")
            return False
        
        # Check if file exists and is readable
        if not image_path.exists():
            logger.warning(f"File not found: {image_path.name}")
            return False
        
        # For image files, try to open with PIL
        if image_path.suffix.lower() in {'.jpg', '.jpeg', '.png', '.gif'}:
            try:
                img = Image.open(image_path)
                img.verify()
                return True
            except Exception as e:
                logger.warning(f"Invalid image file {image_path.name}: {str(e)}")
                return False
        
        return True
    except Exception as e:
        logger.warning(f"Error validating {image_path.name}: {str(e)}")
        return False


def read_image_as_bytes(image_path: Path) -> Optional[bytes]:
    """
    Read image file as bytes.
    
    Args:
        image_path (Path): Path to the image file
        
    Returns:
        Optional[bytes]: Image bytes, or None if error
    """
    try:
        with open(image_path, 'rb') as f:
            return f.read()
    except Exception as e:
        logger.error(f"Failed to read image {image_path.name}: {str(e)}")
        return None


def extract_text_from_response(response: dict) -> dict:
    """
    Extract text, lines, and confidence scores from Textract response.
    
    Args:
        response (dict): AWS Textract detect_document_text response
        
    Returns:
        dict: Extracted data with full text, lines, and confidence
    """
    full_text = ""
    lines = []
    confidences = []
    
    try:
        blocks = response.get('Blocks', [])
        
        for block in blocks:
            block_type = block.get('BlockType')
            
            # Extract line-level text
            if block_type == 'LINE':
                line_text = block.get('Text', '')
                confidence = block.get('Confidence', 0)
                
                full_text += line_text + '\n'
                lines.append({
                    'text': line_text,
                    'confidence': round(confidence, 2)
                })
                confidences.append(confidence)
        
        # Calculate average confidence
        avg_confidence = round(sum(confidences) / len(confidences), 2) if confidences else 0
        
        return {
            'text': full_text.strip(),
            'confidence': avg_confidence,
            'lines': lines,
            'num_lines': len(lines)
        }
    except Exception as e:
        logger.error(f"Error extracting text from response: {str(e)}")
        return {
            'text': '',
            'confidence': 0,
            'lines': [],
            'num_lines': 0,
            'error': str(e)
        }


def process_image_with_textract(
    textract_client,
    image_path: Path,
    image_bytes: bytes
) -> Optional[dict]:
    """
    Send image to AWS Textract for text extraction.
    
    Args:
        textract_client: Boto3 Textract client
        image_path (Path): Path to the image
        image_bytes (bytes): Image file bytes
        
    Returns:
        Optional[dict]: Extracted data, or None if error
    """
    try:
        logger.info(f"Processing: {image_path.name}")
        
        # Call Textract detect_document_text (cheapest option)
        response = textract_client.detect_document_text(
            Document={'Bytes': image_bytes}
        )
        
        logger.debug(f"Textract response received for {image_path.name}")
        
        # Extract text and confidence
        extracted_data = extract_text_from_response(response)
        
        return extracted_data
    except ClientError as e:
        error_code = e.response['Error']['Code']
        logger.error(f"AWS Textract error for {image_path.name}: {error_code}")
        return None
    except BotoCoreError as e:
        logger.error(f"AWS connection error for {image_path.name}: {str(e)}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error processing {image_path.name}: {str(e)}")
        return None


def save_results_to_json(
    image_name: str,
    extracted_data: dict,
    output_path: Path
) -> bool:
    """
    Save extracted data to JSON file.
    
    Args:
        image_name (str): Original image filename
        extracted_data (dict): Extracted text and metadata
        output_path (Path): Output JSON file path
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        # Create output structure
        result = {
            'image_name': image_name,
            'text': extracted_data.get('text', ''),
            'confidence': extracted_data.get('confidence', 0),
            'lines': extracted_data.get('lines', []),
            'num_lines': extracted_data.get('num_lines', 0)
        }
        
        # Add error if present
        if 'error' in extracted_data:
            result['error'] = extracted_data['error']
        
        # Write to JSON file
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Results saved: {output_path.name}")
        return True
    except Exception as e:
        logger.error(f"Failed to save JSON for {image_name}: {str(e)}")
        return False


def create_output_directory(output_folder: str) -> bool:
    """
    Create output directory if it doesn't exist.
    
    Args:
        output_folder (str): Path to output folder
        
    Returns:
        bool: True if successful
    """
    try:
        Path(output_folder).mkdir(parents=True, exist_ok=True)
        logger.info(f"Output folder ready: {output_folder}")
        return True
    except Exception as e:
        logger.error(f"Failed to create output folder: {str(e)}")
        return False


def get_image_files(input_folder: str) -> list:
    """
    Get all supported image files from input folder.
    
    Args:
        input_folder (str): Path to input folder
        
    Returns:
        list: List of Path objects for valid images
    """
    try:
        input_path = Path(input_folder)
        
        if not input_path.exists():
            logger.error(f"Input folder not found: {input_folder}")
            return []
        
        # Find all supported image files
        image_files = []
        for suffix in SUPPORTED_FORMATS:
            image_files.extend(input_path.glob(f'*{suffix}'))
            image_files.extend(input_path.glob(f'*{suffix.upper()}'))
        
        # Remove duplicates and sort
        image_files = sorted(set(image_files))
        
        logger.info(f"Found {len(image_files)} images in {input_folder}")
        return image_files
    except Exception as e:
        logger.error(f"Error scanning input folder: {str(e)}")
        return []


def main():
    """
    Main function: Process all images with Textract.
    """
    logger.info("=" * 60)
    logger.info("Starting AWS Textract OCR Processing")
    logger.info("=" * 60)
    
    # Validate folders exist
    if not create_output_directory(OUTPUT_FOLDER):
        logger.error("Cannot proceed without output folder")
        return
    
    # Initialize Textract client
    try:
        textract_client = initialize_textract_client()
    except Exception:
        logger.error("Cannot initialize Textract client. Check AWS credentials.")
        return
    
    # Get image files
    image_files = get_image_files(INPUT_FOLDER)
    
    if not image_files:
        logger.warning(f"No images found in {INPUT_FOLDER}")
        return
    
    # Process each image
    success_count = 0
    skip_count = 0
    error_count = 0
    
    for image_path in image_files:
        # Validate image
        if not validate_image(image_path):
            skip_count += 1
            continue
        
        # Read image bytes
        image_bytes = read_image_as_bytes(image_path)
        if not image_bytes:
            error_count += 1
            continue
        
        # Process with Textract
        extracted_data = process_image_with_textract(
            textract_client,
            image_path,
            image_bytes
        )
        
        if extracted_data is None:
            error_count += 1
            continue
        
        # Save results to JSON
        output_filename = image_path.stem + '.json'
        output_filepath = Path(OUTPUT_FOLDER) / output_filename
        
        if save_results_to_json(image_path.name, extracted_data, output_filepath):
            success_count += 1
        else:
            error_count += 1
    
    # Summary
    logger.info("=" * 60)
    logger.info("Processing Complete!")
    logger.info(f"  ✓ Success: {success_count}")
    logger.info(f"  ⊘ Skipped: {skip_count}")
    logger.info(f"  ✗ Errors: {error_count}")
    logger.info(f"  → Results saved to: {OUTPUT_FOLDER}")
    logger.info("=" * 60)


if __name__ == '__main__':
    main()
