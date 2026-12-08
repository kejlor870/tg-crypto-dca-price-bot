from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional


class LoggingService:
    def __init__(self, log_dir: Optional[Path] = None) -> None:
        self._log_dir = (
            log_dir
            if log_dir is not None
            else Path(__file__).resolve().parent.parent / "logs"
        )

    def configure(self) -> None:
        self._log_dir.mkdir(parents=True, exist_ok=True)

        log_file = self._log_dir / "bot.log"

        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=1_000_000,
            backupCount=3,
            encoding="utf-8",
        )
        file_handler.setLevel(logging.INFO)

        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)

        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )

        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)

        logging.basicConfig(
            level=logging.INFO,
            handlers=[file_handler, console_handler],
            force=True,
        )

    def get_errors(self) -> list[str]:
        log_file = self._log_dir / "bot.log"

        if not log_file.exists():
            return []

        errors: list[str] = []
        current_entry: list[str] = []
        is_error = False

        with log_file.open("r", encoding="utf-8") as file:
            for line in file:
                is_new_entry = (
                    " | DEBUG | " in line
                    or " | INFO | " in line
                    or " | WARNING | " in line
                    or " | ERROR | " in line
                    or " | CRITICAL | " in line
                )

                if is_new_entry:
                    if current_entry and is_error:
                        errors.append("".join(current_entry))

                    is_error = (
                        " | ERROR | " in line
                        or " | CRITICAL | " in line
                    )
                    current_entry = [line] if is_error else []
                elif is_error:
                    # Trackbacks adding
                    current_entry.append(line)

        if current_entry and is_error:
            errors.append("".join(current_entry))

        return errors

    def get_errors_page(self, page: int = 0, page_size: int = 5) -> tuple[list[str], int]:
        if isinstance(page, bool) or not isinstance(page, int) or page < 0:
            raise ValueError("Page must be a non-negative integer")

        if (
            isinstance(page_size, bool)
            or not isinstance(page_size, int)
            or page_size < 1
        ):
            raise ValueError("page_size must be a positive integer")

        errors = self.get_errors()
        total_pages = (len(errors) + page_size - 1) // page_size

        if total_pages == 0:
            return [], 0

        # Go to last page if needed page is more than total pages
        if page >= total_pages:
            page = total_pages - 1

        # Start point to cut out error to display
        start = page * page_size
        # End point to cut out error to display
        end = start * page_size

        return errors[start:end], total_pages
