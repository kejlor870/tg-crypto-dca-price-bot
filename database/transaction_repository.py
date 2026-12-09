from __future__ import annotations

import logging
import sqlite3
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from models.transaction import Transaction, TransactionType

logger = logging.getLogger(__name__)


class TransactionRepository:

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    # Method to save new transaction in database
    def save(self, transaction: Transaction) -> None:
        if not isinstance(transaction, Transaction):
            raise TypeError("Provided transaction must be instance of Transaction class.")

        try:
            self._connection.execute(
                """
                INSERT INTO transactions (id, user_id, transaction_type, symbol, quantity, price, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(transaction.id),
                    transaction.user_id,
                    transaction.transaction_type.value,
                    transaction.symbol,
                    str(transaction.quantity),
                    str(transaction.price),
                    transaction.created_at.isoformat()
                )
            )
            self._connection.commit()

        except sqlite3.Error:
            self._connection.rollback()
            logger.exception("Database error in TransactionRepository - Method to save new transaction in database")
            raise

    # Method returns list of transactions (Transaction class) without keys
    def get_all(self, user_id: int) -> list[Transaction]:
        rows = self._connection.execute(
            """
            SELECT id, user_id, transaction_type, symbol, quantity, price, created_at
            FROM transactions
            WHERE user_id = ?
            ORDER BY created_at DESC
            """,
            (user_id,),
        ).fetchall()

        return [
            Transaction.from_db(
                UUID(row[0]),
                datetime.fromisoformat(row[6]),
                TransactionType(row[2]),
                row[3],
                Decimal(row[4]),
                Decimal(row[5]),
                row[1],
            )
            for row in rows
        ]

    # Method to search the transaction using id, returns Transaction or None if not found
    def get_by_id(self, user_id: int, transaction_id: UUID) -> Transaction | None:
        row = self._connection.execute(
            """
            SELECT id, user_id, transaction_type, symbol, quantity, price, created_at
            FROM transactions
            WHERE user_id = ? AND id = ?
            """,
            (
                user_id,
                str(transaction_id)
            )
        ).fetchone()

        if row is None:
            return None

        tx_id = UUID(row[0])
        tx_user_id = row[1]
        transaction_type = TransactionType(row[2])
        symbol = row[3]
        quantity = Decimal(row[4])
        price = Decimal(row[5])
        created_at = datetime.fromisoformat(row[6])

        searched_tx = Transaction.from_db(tx_id, created_at, transaction_type, symbol, quantity, price, tx_user_id)

        return searched_tx

    # Method to delete transaction via its ID
    def delete_by_id(self, user_id: int, transaction_id: UUID) -> bool:
        try:
            cursor = self._connection.execute(
                """
                DELETE FROM transactions
                WHERE user_id = ? AND id = ?
                """,
                (user_id, str(transaction_id))
            )

            self._connection.commit()
            return cursor.rowcount > 0

        except sqlite3.Error:
            self._connection.rollback()
            logger.exception("Database error in TransactionRepository - Method to delete transaction via its ID")
            raise

    # Method returns a list of unique user IDs from the transactions table without NULL values
    def get_user_ids(self) -> list[int]:
        rows = self._connection.execute(
            """
            SELECT DISTINCT user_id
            FROM transactions
            WHERE user_id IS NOT NULL
            """
        ).fetchall()

        return [row[0] for row in rows]

    # Method to delete all transactions belong to user
    def delete_all_for_user(self, user_id: int) -> int:
        try:
            cursor = self._connection.execute(
                """
                DELETE FROM transactions
                WHERE user_id = ?
                """,
                (user_id,),
            )
            self._connection.commit()

            return cursor.rowcount
        except sqlite3.Error:
            self._connection.rollback()
            logger.exception("Database error in TransactionRepository - Method to delete all transactions belong to user")
            raise
