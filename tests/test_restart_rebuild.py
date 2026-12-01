
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from database.database import Database
from database.transaction_repository import TransactionRepository
from services.transaction_service import TransactionService


USER_ID = 1001


class TestRestartRebuild(unittest.TestCase):

    def test_rebuild_portfolios_after_restart(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = str(Path(tmp_dir) / "test.db")

            db_first = Database(db_path)

            try:
                # 1. Pierwsze uruchomienie - zapis transakcji
                db_first.initialize()

                repo_first = TransactionRepository(db_first.connection)
                service_first = TransactionService(repo_first)

                service_first.add_buy(
                    USER_ID,
                    "BTC",
                    Decimal("0.5"),
                    Decimal("60000"),
                )
            finally:
                db_first.close()

            db_restarted = Database(db_path)

            try:
                # 2. Symulacja ponownego uruchomienia
                db_restarted.initialize()

                repo_restarted = TransactionRepository(
                    db_restarted.connection
                )
                service_restarted = TransactionService(repo_restarted)

                service_restarted.rebuild_portfolios(USER_ID)

                portfolio = service_restarted.get_portfolio(
                    USER_ID, "BTC"
                )

                self.assertIsNotNone(portfolio)
                self.assertEqual(Decimal("0.5"), portfolio.quantity)
                self.assertEqual(
                    Decimal("60000"),
                    portfolio.average_buy_price,
                )
            finally:
                db_restarted.close()


if __name__ == "__main__":
    unittest.main()
