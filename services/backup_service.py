
import sqlite3
from pathlib import Path
from tempfile import NamedTemporaryFile


class BackupService:
    def __init__(self, database_path: Path) -> None:
        self._database_path = Path(database_path)

    def create_backup(self) -> Path:
        if not self._database_path.is_file():
            raise FileNotFoundError("Database file does not exist.")

        temporary_file = NamedTemporaryFile(
            prefix="crypto_tg_bot_backup_",
            suffix=".db",
            delete=False,
        )
        backup_path = Path(temporary_file.name)
        temporary_file.close()

        try:
            with sqlite3.connect(backup_path) as backup_connection:
                with sqlite3.connect(
                    self._database_path,
                    timeout=10.0,
                ) as source_connection:
                    source_connection.backup(backup_connection)

            return backup_path

        except Exception:
            backup_path.unlink(missing_ok=True)
            raise
