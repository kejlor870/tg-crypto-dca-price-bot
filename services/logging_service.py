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
        import re

        log_file = self._log_dir / "bot.log"

        if not log_file.exists():
            return []

        entry_pattern = re.compile(
            r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3} "
            r"\| (DEBUG|INFO|WARNING|ERROR|CRITICAL) \|"
        )

        lifecycle_messages = (
            "Starting Telegram bot",
            "Database initialized successfully",
            "Database connection closed",
            "Bot process is shutting down",
            "Loaded users:",
            "Loaded all saved portfolios:",
        )

        entries: list[str] = []
        current_entry: list[str] = []
        is_relevant = False

        with log_file.open("r", encoding="utf-8") as file:
            for line in file:
                if entry_pattern.match(line):
                    if current_entry and is_relevant:
                        entries.append("".join(current_entry))

                    parts = line.split(" | ", 3)

                    if len(parts) < 4:
                        current_entry = []
                        is_relevant = False
                        continue

                    level = parts[1]
                    logger_name = parts[2]
                    message = parts[3]

                    is_error = level in ("ERROR", "CRITICAL")

                    is_lifecycle = (
                        level == "INFO"
                        and any(
                            marker in message
                            for marker in lifecycle_messages
                        )
                    )

                    # Ignore HTTP request logs from httpx.
                    is_relevant = (
                            logger_name != "httpx"
                            and (is_error or is_lifecycle)
                    )

                    current_entry = [line] if is_relevant else []

                elif is_relevant:
                    # Keep traceback lines belonging to relevant entries.
                    current_entry.append(line)

        if current_entry and is_relevant:
            entries.append("".join(current_entry))

        return entries[::-1]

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
        end = start + page_size

        return errors[start:end], total_pages
