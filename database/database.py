
import sqlite3


class Database:
    def __init__(self, db_path: str) -> None:
        self._connection: sqlite3.Connection = sqlite3.connect(db_path)

    def close(self) -> None:
        self._connection.close()

    def initialize(self) -> None:
        try:
            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS transactions (
                    id TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL,
                    transaction_type TEXT NOT NULL
                        CHECK (transaction_type IN ('BUY', 'SELL')),
                    symbol TEXT NOT NULL,
                    quantity TEXT NOT NULL,
                    price TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

            self._connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_transactions_user_created
                ON transactions (user_id, created_at)
                """
            )

            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS user_settings (
                    user_id INTEGER PRIMARY KEY,
                    language TEXT NOT NULL DEFAULT 'en'
                        CHECK (language IN ('pl', 'en'))
                )
                """
            )
            self._connection.commit()

        except sqlite3.Error:
            self._connection.rollback()
            raise

    def get_language(self, user_id: int) -> str:
        if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0:
            raise ValueError("User ID must be a positive integer.")

        cursor = self._connection.execute(
            """
            SELECT language
            FROM user_settings
            WHERE user_id = ?
            """,
            (user_id,),
        )

        row = cursor.fetchone()

        if row is None:
            return "en"

        return row[0]

    def set_language(self, user_id: int, language: str) -> None:
        if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0:
            raise ValueError("User ID must be a positive integer.")

        if language not in ("pl", "en"):
            raise ValueError("Unsupported language.")

        try:
            self._connection.execute(
                """
                INSERT INTO user_settings (user_id, language)
                VALUES (?, ?)
                ON CONFLICT(user_id)
                DO UPDATE SET language = excluded.language
                """,
                (user_id, language),
            )
            self._connection.commit()

        except sqlite3.Error:
            self._connection.rollback()
            raise

    @property
    def connection(self) -> sqlite3.Connection:
        return self._connection
