
import unittest
from decimal import Decimal
from uuid import uuid4

from database.database import Database
from database.transaction_repository import TransactionRepository
from models.transaction import Transaction, TransactionType


USER_A = 1001
USER_B = 2002


class TestTransactionRepository(unittest.TestCase):

    def setUp(self) -> None:
        self.db = Database(":memory:")
        self.db.initialize()
        self.trepo = TransactionRepository(self.db.connection)

        self.tx1 = Transaction(
            TransactionType.BUY,
            "BTC",
            Decimal("0.5"),
            Decimal("60000"),
            USER_A,
        )
        self.tx2 = Transaction(
            TransactionType.SELL,
            "ETH",
            Decimal("2.0"),
            Decimal("3000"),
            USER_A,
        )

    def tearDown(self) -> None:
        self.db.close()

    def test_save_transaction(self) -> None:
        self.trepo.save(self.tx1)

        self.assertEqual(1, len(self.trepo.get_all(USER_A)))

        saved = self.trepo.get_by_id(USER_A, self.tx1.id)

        self.assertIsNotNone(saved)
        self.assertEqual(self.tx1.id, saved.id)
        self.assertEqual(self.tx1.user_id, saved.user_id)
        self.assertEqual(self.tx1.symbol, saved.symbol)
        self.assertEqual(self.tx1.quantity, saved.quantity)
        self.assertEqual(self.tx1.price, saved.price)

    def test_get_all_returns_saved_transactions(self) -> None:
        self.trepo.save(self.tx1)
        self.trepo.save(self.tx2)

        all_txs = self.trepo.get_all(USER_A)

        self.assertEqual(2, len(all_txs))

        saved_ids = [tx.id for tx in all_txs]

        self.assertIn(self.tx1.id, saved_ids)
        self.assertIn(self.tx2.id, saved_ids)

    def test_get_by_id_returns_matching_transaction(self) -> None:
        self.trepo.save(self.tx1)
        self.trepo.save(self.tx2)

        found = self.trepo.get_by_id(USER_A, self.tx2.id)

        self.assertIsNotNone(found)
        self.assertEqual(self.tx2.id, found.id)
        self.assertEqual(self.tx2.user_id, found.user_id)
        self.assertEqual(self.tx2.symbol, found.symbol)
        self.assertEqual(self.tx2.quantity, found.quantity)
        self.assertEqual(self.tx2.price, found.price)

    def test_get_by_id_returns_none_for_missing_id(self) -> None:
        result = self.trepo.get_by_id(USER_A, uuid4())

        self.assertIsNone(result)

    def test_save_raises_type_error_for_invalid_object(self) -> None:
        with self.assertRaises(TypeError):
            self.trepo.save("niepoprawny obiekt")  # type: ignore[arg-type]

    def test_users_only_get_their_own_transactions(self) -> None:
        self.trepo.save(self.tx1)

        tx_user_b = Transaction(
            TransactionType.BUY,
            "ETH",
            Decimal("1"),
            Decimal("3000"),
            USER_B,
        )
        self.trepo.save(tx_user_b)

        user_a_transactions = self.trepo.get_all(USER_A)
        user_b_transactions = self.trepo.get_all(USER_B)

        self.assertEqual([self.tx1.id], [tx.id for tx in user_a_transactions])
        self.assertEqual([tx_user_b.id], [tx.id for tx in user_b_transactions])

    def test_user_cannot_get_another_users_transaction(self) -> None:
        self.trepo.save(self.tx1)

        result = self.trepo.get_by_id(USER_B, self.tx1.id)

        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
