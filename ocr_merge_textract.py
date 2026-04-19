"""
AWS Textract OCR - Image Merge and Process

This script:
1. Reads all images from a folder
2. Merges them vertically into one large image using OpenCV
3. Sends the merged image to AWS Textract
4. Saves the results to a JSON file

Usage:
    python ocr_merge_textract.py
"""

import json
import logging
import os
from pathlib import Path
from typing import Optional, List

from dotenv import load_dotenv
import numpy as np
import boto3
from botocore.exceptions import BotoCoreError, ClientError
from PIL import Image

# Load environment variables from .env file
load_dotenv()

from config import (
    OUTPUT_FOLDER,
    AWS_REGION,
    SUPPORTED_FORMATS,
    LOG_LEVEL,
)

# Use handwritten images folder for merging
INPUT_FOLDER = './images/handwritten'

# Configure logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def initialize_textract_client():
    """Initialize AWS Textract client."""
    try:
        client = boto3.client('textract', region_name=AWS_REGION)
        logger.info(f"Textract client initialized for region: {AWS_REGION}")
        return client
    except Exception as e:
        logger.error(f"Failed to initialize Textract client: {str(e)}")
        raise


def get_image_files(input_folder: str) -> List[Path]:
    """Get all supported image files from input folder, sorted."""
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


def merge_images_vertically(image_paths: List[Path], output_path: str = 'merged_image.jpg') -> Optional[str]:
    """
    Merge multiple images vertically without resizing.
    Keeps original size and resolution of each image.
    Pads with white space to align them horizontally if needed.
    
    Args:
        image_paths: List of Path objects to images
        output_path: Path to save merged image
        
    Returns:
        Path to merged image if successful, None otherwise
    """
    if not image_paths:
        logger.error("No images to merge")
        return None
    
    try:
        images = []
        max_width = 0
        total_height = 0
        
        logger.info(f"Reading {len(image_paths)} images for vertical merging (no resizing)...")
        
        # Read all images and calculate dimensions
        for image_path in image_paths:
            try:
                img = Image.open(image_path)
                images.append(img)
                width, height = img.size
                max_width = max(max_width, width)
                total_height += height
                
                logger.info(f"  ✓ Loaded: {image_path.name} ({width}x{height}) - Original size")
            except Exception as e:
                logger.warning(f"Error reading {image_path.name}: {str(e)}")
                continue
        
        if not images:
            logger.error("No images could be read")
            return None
        
        logger.info(f"Merging {len(images)} images vertically...")
        logger.info(f"  Max width: {max_width}px")
        logger.info(f"  Total height: {total_height}px")
        
        # Create merged image with max width and total height
        merged = Image.new('RGB', (max_width, total_height), color='white')
        y_offset = 0
        
        for idx, img in enumerate(images):
            # Convert to RGB if needed
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            width, height = img.size
            
            # Paste image at (0, y_offset) - keep original size, no resizing
            merged.paste(img, (0, y_offset))
            logger.debug(f"  Image {idx+1}: Placed at Y={y_offset} (size: {width}x{height})")
            y_offset += height
        
        # Save merged image
        merged.save(output_path, 'JPEG', quality=95)
        logger.info(f"✓ Merged image saved: {output_path}")
        logger.info(f"  Final size: {max_width}x{y_offset}px")
        
        return output_path
    except Exception as e:
        logger.error(f"Error merging images: {str(e)}")
        return None


def read_image_as_bytes(image_path: str) -> Optional[bytes]:
    """Read image file as bytes."""
    try:
        with open(image_path, 'rb') as f:
            return f.read()
    except Exception as e:
        logger.error(f"Failed to read image {image_path}: {str(e)}")
        return None


def extract_text_from_response(response: dict) -> dict:
    """Extract text, lines, and confidence scores from Textract response."""
    full_text = ""
    lines = []
    confidences = []
    
    try:
        blocks = response.get('Blocks', [])
        
        for block in blocks:
            block_type = block.get('BlockType')
            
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
    image_path: str,
    image_bytes: bytes,
    image_name: str
) -> Optional[dict]:
    """Send image to AWS Textract for text extraction."""
    try:
        logger.info(f"Sending to Textract: {image_name}")
        
        response = textract_client.detect_document_text(
            Document={'Bytes': image_bytes}
        )
        
        logger.debug(f"Textract response received")
        
        extracted_data = extract_text_from_response(response)
        return extracted_data
    except ClientError as e:
        error_code = e.response['Error']['Code']
        logger.error(f"AWS Textract error: {error_code}")
        return None
    except BotoCoreError as e:
        logger.error(f"AWS connection error: {str(e)}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        return None


def save_results_to_json(
    image_name: str,
    extracted_data: dict,
    output_path: Path,
    merged_image_path: str
) -> bool:
    """Save extracted data to JSON file."""
    try:
        result = {
            'merged_image': merged_image_path,
            'image_name': image_name,
            'text': extracted_data.get('text', ''),
            'confidence': extracted_data.get('confidence', 0),
            'lines': extracted_data.get('lines', []),
            'num_lines': extracted_data.get('num_lines', 0)
        }
        
        if 'error' in extracted_data:
            result['error'] = extracted_data['error']
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Results saved: {output_path.name}")
        return True
    except Exception as e:
        logger.error(f"Failed to save JSON: {str(e)}")
        return False


def create_output_directory(output_folder: str) -> bool:
    """Create output directory if it doesn't exist."""
    try:
        Path(output_folder).mkdir(parents=True, exist_ok=True)
        logger.info(f"Output folder ready: {output_folder}")
        return True
    except Exception as e:
        logger.error(f"Failed to create output folder: {str(e)}")
        return False


def main():
    """Main function: Merge all images and process with Textract."""
    logger.info("=" * 70)
    logger.info("Starting AWS Textract OCR - Image Merge & Processing")
    logger.info("=" * 70)
    
    # Validate output folder exists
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
    
    logger.info(f"\n{'=' * 70}")
    logger.info(f"STEP 1: Merging {len(image_files)} images...")
    logger.info(f"{'=' * 70}")
    
    # Merge images
    merged_image_path = Path(OUTPUT_FOLDER) / 'merged_image.jpg'
    merged_path = merge_images_vertically(image_files, str(merged_image_path))
    
    if not merged_path:
        logger.error("Failed to merge images")
        return
    
    logger.info(f"\n{'=' * 70}")
    logger.info("STEP 2: Processing merged image with Textract...")
    logger.info(f"{'=' * 70}")
    
    # Read merged image
    image_bytes = read_image_as_bytes(merged_path)
    if not image_bytes:
        logger.error("Failed to read merged image")
        return
    
    # Process with Textract
    extracted_data = process_image_with_textract(
        textract_client,
        merged_path,
        image_bytes,
        'merged_image.jpg'
    )
    
    if extracted_data is None:
        logger.error("Failed to extract text from merged image")
        return
    
    # Save results
    output_filename = 'merged_results.json'
    output_filepath = Path(OUTPUT_FOLDER) / output_filename
    
    logger.info(f"\n{'=' * 70}")
    logger.info("STEP 3: Saving results...")
    logger.info(f"{'=' * 70}")
    
    if save_results_to_json('merged_image.jpg', extracted_data, output_filepath, str(merged_image_path)):
        logger.info("✓ Success!")
    else:
        logger.error("✗ Failed to save results")
        return
    
    # Summary
    logger.info(f"\n{'=' * 70}")
    logger.info("Processing Complete!")
    logger.info(f"{'=' * 70}")
    logger.info(f"✓ Merged {len(image_files)} images")
    logger.info(f"✓ Extracted {extracted_data.get('num_lines', 0)} lines of text")
    logger.info(f"✓ Average confidence: {extracted_data.get('confidence', 0)}%")
    logger.info(f"✓ Results saved to: {output_filepath}")
    logger.info(f"✓ Merged image saved to: {merged_image_path}")
    logger.info(f"{'=' * 70}")


if __name__ == '__main__':
    main()
