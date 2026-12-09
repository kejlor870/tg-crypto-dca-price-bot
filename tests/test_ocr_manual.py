
from pathlib import Path

from services.ocr_service import OCRService


image_path = Path("test_image.webp")

if not image_path.is_file():
    raise FileNotFoundError(
        f"Place a test image at: {image_path.resolve()}"
    )

ocr = OCRService()

image_data = image_path.read_bytes()
text = ocr.extract_text(image_data)

print("=== OCR RESULT ===")
print(text)
