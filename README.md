# AWS Textract OCR - Handwritten Text Recognition

A Python script for processing cropped images using AWS Textract to extract text with high accuracy.

## Features

✓ Batch process multiple images from a folder  
✓ Extracts text, line-level details, and confidence scores  
✓ Saves results in structured JSON format (one file per image)  
✓ Robust error handling and logging  
✓ Graceful handling of invalid images  
✓ Easy AWS credential configuration  

## Project Structure

```
project/
├── ocr_textract.py          # Main OCR script
├── config.py                # Configuration settings
├── requirements.txt         # Python dependencies
├── .env.example             # Environment variables template
├── input_images/            # Place your images here
├── output_json/             # JSON results saved here
└── README.md                # This file
```

## Prerequisites

- Python 3.7+
- AWS Account with Textract access
- AWS credentials configured

## Installation

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure AWS Credentials

Option A: Use environment variables (Recommended)
```bash
# Windows PowerShell
$env:AWS_ACCESS_KEY_ID = "your-access-key"
$env:AWS_SECRET_ACCESS_KEY = "your-secret-key"
$env:AWS_REGION = "us-east-1"
```

Option B: Create `.env` file
```bash
# Copy .env.example to .env and fill in your credentials
cp .env.example .env
```

Then load it in Python:
```python
from dotenv import load_dotenv
load_dotenv()
```

Option C: AWS CLI
```bash
aws configure
```

## Usage

### 1. Prepare Input Images

Place all images in the `input_images/` folder:
- Supported formats: JPG, PNG, GIF, PDF
- Images should contain small text regions (already cropped)

### 2. Run the Script

```bash
python ocr_textract.py
```

### 3. Check Results

Results are saved in `output_json/` as JSON files:

```json
{
  "image_name": "document1.png",
  "text": "Total: 500\nDate: 2024-01-15",
  "confidence": 98.5,
  "lines": [
    {
      "text": "Total: 500",
      "confidence": 98.7
    },
    {
      "text": "Date: 2024-01-15",
      "confidence": 98.3
    }
  ],
  "num_lines": 2
}
```

## Configuration

Edit `config.py` to customize:

- **INPUT_FOLDER**: Source images directory
- **OUTPUT_FOLDER**: Destination for JSON results
- **AWS_REGION**: AWS region for Textract
- **LOG_LEVEL**: Logging verbosity (DEBUG, INFO, WARNING, ERROR)

## API Response Details

The script extracts:

- **text**: Full extracted text
- **confidence**: Average confidence score (0-100)
- **lines**: Array of line-level results
  - `text`: Text of the line
  - `confidence`: Line confidence score
- **num_lines**: Total number of lines extracted

## Error Handling

The script:
- ✓ Skips invalid/corrupted images
- ✓ Handles AWS service errors gracefully
- ✓ Continues processing remaining files
- ✓ Logs detailed error messages for debugging
- ✓ Saves partial results even if some images fail

## Logging

View detailed logs during processing:

```
2024-01-15 10:30:45 - INFO - Starting AWS Textract OCR Processing
2024-01-15 10:30:46 - INFO - Found 5 images in ./input_images
2024-01-15 10:30:47 - INFO - Processing: document1.png
2024-01-15 10:30:48 - INFO - Results saved: document1.json
```

## Cost Optimization

- Uses `detect_document_text` (cheapest option)
- No grid merging or analysis - focused on text extraction
- Processes images individually

Typical AWS Textract costs:
- 1,000 images = ~$1.50 USD

## AWS Textract Documentation

- [AWS Textract Overview](https://aws.amazon.com/textract/)
- [Boto3 Textract Reference](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/textract.html)

## Troubleshooting

### "No credentials found" error
Ensure AWS credentials are set in environment variables or configured with `aws configure`.

### "Access Denied" error
Check that your AWS IAM user has `textract:DetectDocumentText` permission.

### Images not found
Ensure images are in the `input_images/` folder with correct extensions (.jpg, .png, etc).

### Large memory usage
If processing many images, consider processing in batches or using multi-threading.

## Support

For issues or questions:
1. Check the logs for error messages
2. Verify AWS credentials are correct
3. Ensure input images are valid
4. Check AWS Textract documentation

---

**Version**: 1.0  
**Last Updated**: 2024
