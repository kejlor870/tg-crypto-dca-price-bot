import unittest
from decimal import Decimal

from database.database import Database
from database.transaction_repository import TransactionRepository
from services.transaction_service import TransactionService


USER_A = 1001
USER_B = 2002


class TestUserIsolation(unittest.TestCase):

    def setUp(self) -> None:
        self.db = Database(":memory:")
        self.db.initialize()

        self.repository = TransactionRepository(self.db.connection)
        self.service = TransactionService(self.repository)

    def tearDown(self) -> None:
        self.db.close()

    def test_users_have_separate_portfolios(self) -> None:
        self.service.add_buy(
            USER_A, "BTC", Decimal("1"), Decimal("50000")
        )
        self.service.add_buy(
            USER_B, "BTC", Decimal("2"), Decimal("60000")
        )

        portfolio_a = self.service.get_portfolio(USER_A, "BTC")
        portfolio_b = self.service.get_portfolio(USER_B, "BTC")

        self.assertIsNotNone(portfolio_a)
        self.assertIsNotNone(portfolio_b)

        self.assertEqual(Decimal("1"), portfolio_a.quantity)
        self.assertEqual(Decimal("2"), portfolio_b.quantity)

    def test_users_only_get_their_own_transactions(self) -> None:
        tx_a = self.service.add_buy(
            USER_A, "BTC", Decimal("1"), Decimal("50000")
        )
        tx_b = self.service.add_buy(
            USER_B, "ETH", Decimal("2"), Decimal("3000")
        )

        self.assertEqual(
            [tx_a.id],
            [tx.id for tx in self.service.get_all_transactions(USER_A)],
        )
        self.assertEqual(
            [tx_b.id],
            [tx.id for tx in self.service.get_all_transactions(USER_B)],
        )

    def test_user_cannot_delete_another_users_transaction(self) -> None:
        tx_a = self.service.add_buy(
            USER_A, "BTC", Decimal("1"), Decimal("50000")
        )

        result = self.service.delete_transaction(USER_B, tx_a.id)

        self.assertFalse(result)
        self.assertEqual(1, len(self.service.get_all_transactions(USER_A)))
        self.assertEqual([], self.service.get_all_transactions(USER_B))

    def test_reset_only_deletes_current_users_data(self) -> None:
        self.service.add_buy(
            USER_A, "BTC", Decimal("1"), Decimal("50000")
        )
        self.service.add_buy(
            USER_B, "ETH", Decimal("2"), Decimal("3000")
        )

        deleted_count = self.service.reset_user_data(USER_A)

        self.assertEqual(1, deleted_count)
        self.assertEqual([], self.service.get_all_transactions(USER_A))
        self.assertEqual(1, len(self.service.get_all_transactions(USER_B)))
        self.assertEqual([], self.service.get_all_portfolios(USER_A))

        portfolio_b = self.service.get_portfolio(USER_B, "ETH")
        self.assertIsNotNone(portfolio_b)
        self.assertEqual(Decimal("2"), portfolio_b.quantity)


if __name__ == "__main__":
    unittest.main()