import logging
import shutil
from io import BytesIO
from pathlib import Path
from typing import Optional

import pytesseract.pytesseract
from PIL import Image, UnidentifiedImageError


class OCRService:
    def __init__(self, tesseract_cmd: Optional[str] = None) -> None:
        # Path provided in tesseract_cmd
        if tesseract_cmd:
            executable = Path(tesseract_cmd)

            if not executable.is_file():
                raise FileNotFoundError(f"Tesseract executable not found: {executable}")

            # If file exists save its path as string
            pytesseract.pytesseract.tesseract_cmd = str(executable)

        # Path not provided in tesseract_cmd - auto find by itself in PATH
        else:
            executable = shutil.which("tesseract")

            if executable:
                pytesseract.pytesseract.tesseract_cmd = executable

            # PATH doesn't contain tesseract - search in default Windows path
            else:
                windows_path = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")

                if windows_path.is_file():
                    pytesseract.pytesseract.tesseract_cmd = str(windows_path)

                # If file not found anywhere - raise error
                else:
                    raise FileNotFoundError(
                        "Tesseract was not found. Install it or provide its executable path."
                    )

    def extract_text(self, image_data: bytes) -> str:
        if not isinstance(image_data, bytes) or not image_data:
            raise ValueError("Image data must be non-empty bytes.")

        try:
            with Image.open(BytesIO(image_data)) as image:
                # Standardize image to grey scale
                image = image.convert("L")

                text = pytesseract.image_to_string(
                    image,
                    lang="eng+pol",
                    config="--psm 6",
                )

        except UnidentifiedImageError as exc:
            raise ValueError(
                "The provided data is not a supported image."
            ) from exc

        return text.strip()
