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


