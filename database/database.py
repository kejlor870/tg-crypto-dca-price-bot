from __future__ import annotations

import logging
import sqlite3
from datetime import datetime, timezone, timedelta
from pathlib import Path

logger = logging.getLogger(__name__)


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
            logger.exception("Failed to initialize database")
            raise

    def get_language(self, user_id: int) -> str:
        if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0:
            raise ValueError("User ID must be a positive integer.")

        try:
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
        except sqlite3.Error:
            logger.exception("Failed to retrieve user language")
            raise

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
            logger.exception("Failed to save user language")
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
            logger.exception("Failed to register user activity")
            raise

    # Users statistics for admin panel
    def get_user_statistics(self, admin_ids: tuple[int, ...] = ()) -> dict[str, int]:
        try:
            today = datetime.now(timezone.utc).date().isoformat()

            # Exclude admins from statistics
            user_filter = ""
            activity_filter = ""
            admin_params: tuple[int, ...] = ()

            if admin_ids:
                # Create placeholders for every admin_id: "?, ?, ?, ?"
                placeholders = ", ".join("?" for _ in admin_ids)
                user_filter = f"WHERE user_id NOT IN ({placeholders})"
                activity_filter = f"AND user_id NOT IN ({placeholders})"
                admin_params = admin_ids

            cursor = self._connection.cursor()

            # Total users and users who used a feature
            cursor.execute(
                f"""
                    SELECT
                        COUNT(*) AS total_users,
                        COALESCE(SUM(used_feature), 0) AS users_used_feature
                    FROM users
                    {user_filter}
                    """,
                admin_params,
            )
            users_row = cursor.fetchone()

            # Fetch total number of active users today
            cursor.execute(
                f"""
                    SELECT COUNT(*)
                    FROM user_activity_daily
                    WHERE activity_date = ?
                        AND (started = 1 OR used_feature = 1)
                        {activity_filter}
                    """,
                (today, *admin_params),
            )
            active_today = cursor.fetchone()[0]

            # Fetch today new users
            cursor.execute(
                f"""
                    SELECT COUNT(*)
                    FROM users
                    WHERE substr(first_seen_at, 1, 10) = ?
                        {"AND user_id NOT IN (" + placeholders + ")" if admin_ids else ""}
                    """,
                (today, *admin_params),
            )
            new_today = cursor.fetchone()[0]

            return {
                "total_users": users_row[0],
                "users_used_feature": users_row[1],
                "active_today": active_today,
                "new_today": new_today,
            }
        except sqlite3.Error:
            logger.exception("Failed to retrieve user statistics")
            raise

    def get_daily_activity(self, days: int = 7, admin_ids: tuple[int, ...] = ()) -> list[dict[str, int | str]]:
        if isinstance(days, bool) or not isinstance(days, int) or days < 1:
            raise ValueError("days must be a positive integer")

        try:
            today = datetime.now(timezone.utc).date()
            start_date = today - timedelta(days=days - 1)

            start_date_str = start_date.isoformat()
            today_str = today.isoformat()

            # Exclude admins from statistics
            placeholders = ", ".join("?" for _ in admin_ids)
            admin_filter = (
                f"AND user_id NOT IN ({placeholders})"
                if admin_ids
                else ""
            )

            cursor = self._connection.cursor()
            cursor.execute(
                f"""
                SELECT
                    activity_date,
                    SUM(used_feature) AS feature_users,
                    SUM(
                        CASE
                            WHEN started = 1 AND used_feature = 0 THEN 1
                            ELSE 0
                        END
                    ) AS start_only_users
                FROM user_activity_daily
                WHERE activity_date BETWEEN ? AND ?
                    {admin_filter}
                GROUP BY activity_date
                """,
                (start_date_str, today_str, *admin_ids),
            )

            activity_by_date = {
                row[0]: {
                    "feature_users": row[1] or 0,
                    "start_only_users": row[2] or 0,
                }
                for row in cursor.fetchall()
            }

            cursor.execute(
                f"""
                SELECT
                    substr(started_at, 1, 10) AS activity_date,
                    COUNT(*) AS new_users
                FROM users
                WHERE started_at IS NOT NULL
                    AND substr(started_at, 1, 10) BETWEEN ? AND ?
                    {admin_filter}
                GROUP BY substr(started_at, 1, 10)
                """,
                (start_date_str, today_str, *admin_ids),
            )

            new_users_by_date = {
                row[0]: row[1]
                for row in cursor.fetchall()
            }

            result = []
            for offset in range(days):
                date = start_date + timedelta(days=offset)
                date_str = date.isoformat()

                activity = activity_by_date.get(
                    date_str,
                    {
                        "feature_users": 0,
                        "start_only_users": 0,
                    },
                )

                result.append(
                    {
                        "date": date_str,
                        "new_users": new_users_by_date.get(date_str, 0),
                        "feature_users": activity["feature_users"],
                        "start_only_users": activity["start_only_users"],
                    }
                )

            return result
        except sqlite3.Error:
            logger.exception("Failed to retrieve daily activity")
            raise

    def run_integrity_check(self) -> dict[str, str]:
        try:
            cursor = self._connection.execute("PRAGMA quick_check")
            rows = cursor.fetchall()

            if rows == [("ok",)]:
                return {
                    "status": "ok",
                    "message": "Database integrity check passed.",
                }

            details = "; ".join(str(row[0]) for row in rows)

            return {
                "status": "error",
                "message": details or "Database integrity check failed.",
            }

        except sqlite3.Error as exc:
            logger.exception("Database integrity check failed")
            return {
                "status": "error",
                "message": str(exc),
            }

    def get_database_diagnostics(self) -> dict[str, int | str]:
        try:
            cursor = self._connection.cursor()

            cursor.execute("SELECT COUNT(*) FROM users")
            total_users = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM transactions")
            total_transactions = cursor.fetchone()[0]

            cursor.execute("SELECT MAX(last_seen_at) FROM users")
            last_activity = cursor.fetchone()[0] or "No activity recorded"

            database_path = Path(
                self._connection.execute(
                    "PRAGMA database_list"
                ).fetchone()[2]
            )

            database_size = (
                database_path.stat().st_size
                if database_path.is_file()
                else 0
            )

            return {
                "total_users": total_users,
                "total_transactions": total_transactions,
                "database_size_bytes": database_size,
                "last_activity": last_activity,
            }

        except (sqlite3.Error, OSError):
            logger.exception("Failed to retrieve database diagnostics")
            raise

    @property
    def connection(self) -> sqlite3.Connection:
        return self._connection
