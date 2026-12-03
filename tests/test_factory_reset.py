
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from database.database import Database
from database.transaction_repository import TransactionRepository
from services.transaction_service import TransactionService


USER_A = 1001
USER_B = 1002


class TestFactoryReset(unittest.TestCase):

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        db_path = str(Path(self.tmp_dir.name) / "test.db")

        self.db = Database(db_path)
        self.db.initialize()

        self.repo = TransactionRepository(self.db.connection)
        self.service = TransactionService(self.repo)

    def tearDown(self):
        self.db.close()
        self.tmp_dir.cleanup()

    def test_reset_deletes_only_current_user_transactions(self):
        self.service.add_buy(
            USER_A, "BTC", Decimal("0.5"), Decimal("60000")
        )
        self.service.add_buy(
            USER_B, "ETH", Decimal("2"), Decimal("3000")
        )

        deleted_count = self.service.reset_user_data(USER_A)

        self.assertEqual(1, deleted_count)
        self.assertEqual([], self.service.get_all_transactions(USER_A))
        self.assertEqual(1, len(self.service.get_all_transactions(USER_B)))

    def test_reset_clears_user_portfolio(self):
        self.service.add_buy(
            USER_A, "BTC", Decimal("0.5"), Decimal("60000")
        )

        self.assertIsNotNone(self.service.get_portfolio(USER_A, "BTC"))

        self.service.reset_user_data(USER_A)

        self.assertEqual([], self.service.get_all_portfolios(USER_A))
        self.assertIsNone(self.service.get_portfolio(USER_A, "BTC"))

    def test_reset_with_empty_history(self):
        deleted_count = self.service.reset_user_data(USER_A)

        self.assertEqual(0, deleted_count)
        self.assertEqual([], self.service.get_all_transactions(USER_A))


if __name__ == "__main__":
    unittest.main()
