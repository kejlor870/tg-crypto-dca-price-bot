
import csv
import tempfile
import unittest
from decimal import Decimal
from io import StringIO
from pathlib import Path

from database.database import Database
from database.transaction_repository import TransactionRepository
from services.transaction_service import TransactionService
from services.export_service import export_transactions_csv


USER_A = 1001
USER_B = 1002


class TestExportService(unittest.TestCase):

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

    def parse_csv(self, csv_bytes):
        # Remove UTF-8 BOM and parse the CSV
        text = csv_bytes.decode("utf-8-sig")
        return list(csv.reader(StringIO(text), delimiter=";"))

    def test_export_contains_correct_header(self):
        result = export_transactions_csv(self.service, USER_A)

        rows = self.parse_csv(result)

        self.assertEqual(
            [
                "Date",
                "Type",
                "Symbol",
                "Quantity",
                "Price",
                "Transaction Value",
                "Transaction ID",
            ],
            rows[0],
        )

    def test_export_contains_user_transactions(self):
        self.service.add_buy(
            USER_A, "BTC", Decimal("0.5"), Decimal("60000")
        )
        self.service.add_buy(
            USER_A, "ETH", Decimal("2"), Decimal("3000")
        )

        result = export_transactions_csv(self.service, USER_A)
        rows = self.parse_csv(result)

        self.assertEqual(3, len(rows))  # Header + 2 transactions
        self.assertEqual({"BTC", "ETH"}, {row[2] for row in rows[1:]})

    def test_export_isolated_between_users(self):
        self.service.add_buy(
            USER_A, "BTC", Decimal("0.5"), Decimal("60000")
        )
        self.service.add_buy(
            USER_B, "ETH", Decimal("2"), Decimal("3000")
        )

        result = export_transactions_csv(self.service, USER_A)
        rows = self.parse_csv(result)

        symbols = {row[2] for row in rows[1:]}

        self.assertEqual({"BTC"}, symbols)

    def test_export_empty_history(self):
        result = export_transactions_csv(self.service, USER_A)

        rows = self.parse_csv(result)

        self.assertEqual(1, len(rows))
        self.assertEqual("Date", rows[0][0])

    def test_export_contains_correct_transaction_values(self):
        self.service.add_buy(
            USER_A, "BTC", Decimal("0.5"), Decimal("60000")
        )

        result = export_transactions_csv(self.service, USER_A)
        rows = self.parse_csv(result)

        transaction_row = rows[1]

        self.assertEqual("BUY", transaction_row[1])
        self.assertEqual("BTC", transaction_row[2])
        self.assertEqual("0.5", transaction_row[3])
        self.assertEqual("60000", transaction_row[4])
        self.assertEqual("30000.0", transaction_row[5])


if __name__ == "__main__":
    unittest.main()
