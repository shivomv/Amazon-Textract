"""
Best Practices and Advanced Usage Guide for AWS Textract OCR

This file contains tips and examples for optimizing text extraction quality.
"""

# ============================================================================
# 1. IMAGE PREPARATION BEST PRACTICES
# ============================================================================

"""
For best OCR results with Textract:

Quality Requirements:
- Resolution: Minimum 150 DPI (300 DPI recommended)
- Size: At least 40x40 pixels of text
- Format: JPG, PNG, GIF, PDF (-  JPG best for handwritten)
- Color: Good contrast between text and background
- Angle: Properly oriented (0 degrees)

Tips for Handwritten Documents:
✓ Use high-quality camera or scanner
✓ Ensure good lighting (avoid shadows/glare)
✓ Keep document flat and straight
✓ Crop tightly around text regions
✓ Remove background elements if possible
✓ Avoid extreme perspective angles

Example: If processing receipt images
- Crop just the receipt area (remove table, background)
- Ensure text is readable to human eye
- Use actual size or larger (don't shrink small receipts)
- Check for shadows from document folding
"""


# ============================================================================
# 2. IMPROVING CONFIDENCE SCORES
# ============================================================================

"""
Low confidence scores typically mean:
- Image quality issues (blur, noise, low contrast)
- Font too small or unusual
- Handwriting is illegible
- Document is angled or wrinkled

Solutions:
1. Improve image quality before sending to Textract
2. Pre-process with OpenCV: sharpening, contrast adjustment
3. Split complex documents into smaller regions
4. Use Document Analysis API for complex layouts (costs more)
"""

# Example: Pre-process image for better results
def preprocess_image_example(image_path):
    """
    Example: Enhance image before OCR for better results.
    Requires: pip install opencv-python numpy
    """
    import cv2
    import numpy as np
    
    # Read image
    img = cv2.imread(image_path)
    
    # Convert to grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # Increase contrast
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    
    # Sharpen
    kernel = np.array([[-1, -1, -1],
                       [-1,  9, -1],
                       [-1, -1, -1]])
    sharpened = cv2.filter2D(enhanced, -1, kernel)
    
    # Save or return
    return sharpened


# ============================================================================
# 3. BATCH PROCESSING OPTIMIZATION
# ============================================================================

"""
Current Implementation:
- Sequential processing (one image at a time)
- Simple and reliable

For Higher Throughput:
- Use Asynchronous Job API (start_document_text_detection)
- Allows checking job status later
- Better for 1000+ page documents

Implementation:
from botocore.s3 import S3Transfer

def process_async(document_path):
    # Upload to S3
    # Call start_document_text_detection
    # Check job status later
    # Retrieve results when ready
"""


# ============================================================================
# 4. COST OPTIMIZATION STRATEGIES
# ============================================================================

"""
Textract Pricing (as of 2024):
- detect_document_text: $0.0015 per page (what we use)
- analyze_document (with tables/forms): $0.0050 per page
- Synchronous limits: ~20 pages per document

Current Script Cost:
- 1,000 small images = $1.50
- 10,000 small images = $15.00
- 1,000,000 small images = $1,500

Optimization Ideas:
1. Combine multiple small images in one document
2. Pre-filter out blank/invalid images (no AWS cost)
3. Cache results to avoid re-processing
4. Use detect_document_text instead of analyze_document
5. Consider local OCR (Tesseract) for non-critical text
"""


# ============================================================================
# 5. ERROR RECOVERY AND RETRIES
# ============================================================================

"""
Common Errors and Solutions:

1. ThrottlingException
   - Cause: Too many requests per second
   - Solution: Add retry logic with exponential backoff
   - Or: Use Asynchronous API for batch processing

2. InvalidParameterException
   - Cause: Image format issue or corrupted file
   - Solution: Validate image format and integrity first

3. AccessDeniedException
   - Cause: Invalid AWS credentials or insufficient permissions
   - Solution: Verify IAM permissions include textract:*

4. ValidationException
   - Cause: File size > 5MB or other format issues
   - Solution: Validate file size and format before sending
"""

import time
from typing import Optional

def extract_with_retry(
    textract_client,
    image_bytes: bytes,
    max_retries: int = 3
) -> Optional[dict]:
    """
    Example: Retry logic with exponential backoff for rate limiting.
    """
    for attempt in range(max_retries):
        try:
            response = textract_client.detect_document_text(
                Document={'Bytes': image_bytes}
            )
            return response
        except Exception as e:
            if 'ThrottlingException' in str(e) and attempt < max_retries - 1:
                # Exponential backoff: 1s, 2s, 4s
                wait_time = 2 ** attempt
                print(f"Rate limited. Waiting {wait_time}s before retry...")
                time.sleep(wait_time)
            else:
                raise
    
    return None


# ============================================================================
# 6. ADVANCED: CONFIDENCE FILTERING
# ============================================================================

"""
Filter low-confidence results after extraction.
"""

def filter_low_confidence_lines(
    extraction_result: dict,
    min_confidence: float = 85.0
) -> dict:
    """
    Filter out lines below minimum confidence threshold.
    
    Args:
        extraction_result: Output from extract_text_from_response()
        min_confidence: Minimum confidence percentage (0-100)
    
    Returns:
        Filtered extraction result
    """
    high_confidence_lines = [
        line for line in extraction_result.get('lines', [])
        if line.get('confidence', 0) >= min_confidence
    ]
    
    filtered_text = '\n'.join([line['text'] for line in high_confidence_lines])
    
    confidences = [line['confidence'] for line in high_confidence_lines]
    avg_confidence = sum(confidences) / len(confidences) if confidences else 0
    
    return {
        'text': filtered_text,
        'confidence': round(avg_confidence, 2),
        'lines': high_confidence_lines,
        'num_lines': len(high_confidence_lines),
        'filtered_out': len(extraction_result.get('lines', [])) - len(high_confidence_lines)
    }


# ============================================================================
# 7. RESULTS VALIDATION
# ============================================================================

"""
Validate Textract results before using them.
"""

def validate_extraction_result(result: dict) -> dict:
    """
    Add validation metadata to extraction result.
    """
    validation = {
        'is_valid': True,
        'warnings': []
    }
    
    # Check for empty results
    if not result.get('text', '').strip():
        validation['warnings'].append('Empty text extracted')
    
    # Check low confidence
    if result.get('confidence', 0) < 75:
        validation['warnings'].append('Low confidence score')
    
    # Check single line (might be incomplete)
    if result.get('num_lines', 0) < 2:
        validation['warnings'].append('Only one line extracted - may be incomplete')
    
    # Mark as invalid if multiple warnings
    if len(validation['warnings']) > 1:
        validation['is_valid'] = False
    
    result['validation'] = validation
    return result


# ============================================================================
# 8. USAGE EXAMPLES
# ============================================================================

"""
Example: Process images with advanced options

from pathlib import Path
from ocr_textract import (
    process_image_with_textract,
    extract_text_from_response,
    initialize_textract_client
)

# Initialize
client = initialize_textract_client()

# Process image
image_path = Path('input_images/receipt.jpg')
image_bytes = image_path.read_bytes()

# Get raw response
response = client.detect_document_text(Document={'Bytes': image_bytes})

# Extract with our parser
result = extract_text_from_response(response)

# Filter low confidence
result = filter_low_confidence_lines(result, min_confidence=80)

# Validate
result = validate_extraction_result(result)

# Check quality
if result['validation']['is_valid']:
    print(f"✓ High quality extraction")
else:
    print(f"⚠ Low quality - review manually")
"""


# ============================================================================
# 9. INTEGRATION WITH EXTERNAL SYSTEMS
# ============================================================================

"""
Integrate OCR results into your workflow:

1. Database Storage
   INSERT INTO document_text (image_id, text, confidence)
   VALUES (123, result['text'], result['confidence'])

2. Search Indexing
   Index text in Elasticsearch or similar for full-text search

3. Data Pipeline
   Pass results to data cleaning/parsing pipeline
   Example: Extract fields from structured documents

4. Export Formats
   JSON (default)
   CSV for spreadsheet import
   XML for document management systems
   Plain text for simple consumption

5. Human Review
   Flag low-confidence results for manual review
   Build quality control workflow
"""


# ============================================================================
# 10. MONITORING AND METRICS
# ============================================================================

"""
Track OCR performance metrics:

Metrics to Monitor:
- Average confidence score per image
- Distribution of confidence scores
- Error rate (failed to process)
- Processing time per image
- Cost per image (Textract charges)

Example Metrics Collection:
"""

from datetime import datetime

def collect_metrics(result: dict) -> dict:
    """Collect metrics from processing result."""
    return {
        'timestamp': datetime.now().isoformat(),
        'success': 'error' not in result,
        'confidence': result.get('confidence', 0),
        'num_lines': result.get('num_lines', 0),
        'text_length': len(result.get('text', '')),
        'processing_time': None  # Add timing in actual implementation
    }


# ============================================================================
# SUMMARY
# ============================================================================

"""
Quick Reference:

1. Input Quality
   - High resolution (300 DPI)
   - Good contrast
   - Properly oriented
   - Appropriate size

2. Processing
   - Validate before sending to Textract
   - Handle errors gracefully
   - Implement retry logic if needed

3. Output Quality
   - Check confidence scores
   - Filter low-confidence results
   - Validate extraction completeness

4. Cost Management
   - Use detect_document_text (cheapest)
   - Validate images before processing
   - Monitor usage patterns

5. Reliability
   - Error handling for all AWS calls
   - Retry logic for transient failures
   - Logging for debugging

For more info:
- AWS Documentation: https://docs.aws.amazon.com/textract/latest/dg/
- This project: Check README.md and inline code comments
"""
