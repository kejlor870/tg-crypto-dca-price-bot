
import sqlite3
from datetime import datetime, timezone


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

            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    first_seen_at TEXT NOT NULL,
                    last_seen_at TEXT NOT NULL,
                    started_at TEXT,
                    used_feature INTEGER NOT NULL DEFAULT 0
                        CHECK (used_feature IN (0, 1))
                )
                """
            )

            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS user_activity_daily (
                    user_id INTEGER NOT NULL,
                    activity_date TEXT NOT NULL,
                    started INTEGER NOT NULL DEFAULT 0
                        CHECK (started IN (0, 1)),
                    used_feature INTEGER NOT NULL DEFAULT 0
                        CHECK (used_feature IN (0, 1)),
                    PRIMARY KEY (user_id, activity_date)
                )
                """
            )

            self._connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_user_activity_date
                ON user_activity_daily (activity_date)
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

    def register_user_activity(self, user_id: int, *, is_start: bool = False) -> None:
        if (
            isinstance(user_id, bool)
            or not isinstance(user_id, int)
            or user_id <= 0
        ):
            raise ValueError("User ID must be a positive integer.")

        now = datetime.now(timezone.utc)
        timestamp = now.isoformat()
        activity_date = now.date().isoformat()
        used_feature = not is_start

        try:
            self._connection.execute(
                """
                INSERT INTO users (
                    user_id,
                    first_seen_at,
                    last_seen_at,
                    started_at,
                    used_feature
                )
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    last_seen_at = excluded.last_seen_at,
                    started_at = CASE
                        WHEN excluded.started_at IS NOT NULL
                        THEN COALESCE(users.started_at, excluded.started_at)
                        ELSE users.started_at
                    END,
                    used_feature = MAX(
                        users.used_feature,
                        excluded.used_feature
                    )
                """,
                (
                    user_id,
                    timestamp,
                    timestamp,
                    timestamp if is_start else None,
                    int(used_feature),
                ),
            )

            self._connection.execute(
                """
                INSERT INTO user_activity_daily (
                    user_id,
                    activity_date,
                    started,
                    used_feature
                )
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id, activity_date) DO UPDATE SET
                    started = MAX(
                        user_activity_daily.started,
                        excluded.started
                    ),
                    used_feature = MAX(
                        user_activity_daily.used_feature,
                        excluded.used_feature
                    )
                """,
                (
                    user_id,
                    activity_date,
                    int(is_start),
                    int(used_feature),
                ),
            )

            self._connection.commit()

        except sqlite3.Error:
            self._connection.rollback()
            raise

    # Users statistics for admin panel
    def get_user_statistics(self) -> dict[str, int]:
        today = datetime.now(timezone.utc).date().isoformat()

        cursor = self._connection.cursor()

        # Fetch number of total users
        cursor.execute(
            """
            SELECT 
                COUNT(*) AS total_users,
                COALESCE(SUM(used_feature), 0) AS users_used_feature
            FROM users
            """
        )
        users_row = cursor.fetchone()

        # Fetch total number of active users today
        cursor.execute(
            """
            SELECT COUNT(*)
            FROM user_activity_daily
            WHERE activity_date = ?
                AND (started = 1 OR used_feature = 1)
            """,
            (today,)
        )
        active_today = cursor.fetchone()[0]

        # Fetch today new users
        cursor.execute(
            """
            SELECT COUNT(*)
            FROM users
            WHERE substr(first_seen_at, 1, 10) = ?
            """,
            (today,)
        )
        new_today = cursor.fetchone()[0]

        return {
            "total_users": users_row[0],
            "users_used_feature": users_row[1],
            "active_today": active_today,
            "new_today": new_today,
        }

    @property
    def connection(self) -> sqlite3.Connection:
        return self._connection
