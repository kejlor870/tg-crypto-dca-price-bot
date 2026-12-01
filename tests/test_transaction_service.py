
import unittest
from decimal import Decimal
from uuid import uuid4

from database.database import Database
from database.transaction_repository import TransactionRepository
from models.portfolio import Portfolio
from models.transaction import Transaction, TransactionType
from services.transaction_service import TransactionService


class TestTransactionService(unittest.TestCase):

    USER_A = 1001
    USER_B = 2002

    def setUp(self) -> None:
        self.db = Database(":memory:")
        self.db.initialize()

        self.tx_repository = TransactionRepository(self.db.connection)
        self.service = TransactionService(self.tx_repository)

    def tearDown(self) -> None:
        self.db.close()

    def buy(self, symbol="BTC", quantity="0.5", price="61000",
             user_id=None):
        return self.service.add_buy(
            user_id or self.USER_A,
            symbol,
            Decimal(quantity),
            Decimal(price),
        )

    def test_add_buy_returns_buy_transaction(self):
        tx = self.buy()

        self.assertIsInstance(tx, Transaction)
        self.assertEqual(TransactionType.BUY, tx.transaction_type)
        self.assertEqual("BTC", tx.symbol)
        self.assertEqual(Decimal("0.5"), tx.quantity)
        self.assertEqual(Decimal("61000"), tx.price)
        self.assertEqual(self.USER_A, tx.user_id)

    def test_add_buy_creates_portfolio(self):
        self.buy()

        portfolios = self.service.get_all_portfolios(self.USER_A)

        self.assertEqual(1, len(portfolios))
        self.assertEqual("BTC", portfolios[0].symbol)

    def test_second_buy_updates_existing_portfolio(self):
        self.buy()
        portfolio_first = self.service.get_portfolio(
            self.USER_A, "BTC"
        )

        self.buy(quantity="1.5", price="62000")
        portfolio_second = self.service.get_portfolio(
            self.USER_A, "BTC"
        )

        self.assertIs(portfolio_first, portfolio_second)
        self.assertEqual(Decimal("2.0"), portfolio_second.quantity)

    def test_add_buy_saves_transaction_in_repository(self):
        tx = self.buy()

        saved = self.tx_repository.get_by_id(self.USER_A, tx.id)

        self.assertIsNotNone(saved)
        self.assertEqual(tx.id, saved.id)
        self.assertEqual(tx.user_id, saved.user_id)
        self.assertEqual(1, len(self.tx_repository.get_all(self.USER_A)))

    def test_invalid_quantity_or_price_does_not_save(self):
        invalid_cases = [
            ("0", "60000"),
            ("-1", "60000"),
            ("0.5", "0"),
            ("0.5", "-100"),
        ]

        for quantity, price in invalid_cases:
            with self.subTest(quantity=quantity, price=price):
                with self.assertRaises((ValueError, TypeError)):
                    self.buy(quantity=quantity, price=price)

                self.assertEqual(
                    0, len(self.tx_repository.get_all(self.USER_A))
                )

    # ---------------- SELL ----------------

    def test_add_sell_updates_portfolio_and_repository(self):
        self.buy(quantity="1.5")

        tx = self.service.add_sell(
            self.USER_A, "btc", Decimal("0.5"), Decimal("65000")
        )

        self.assertEqual(TransactionType.SELL, tx.transaction_type)
        self.assertEqual(self.USER_A, tx.user_id)

        portfolio = self.service.get_portfolio(self.USER_A, "BTC")
        self.assertEqual(Decimal("1.0"), portfolio.quantity)
        self.assertEqual(2, len(self.tx_repository.get_all(self.USER_A)))

    def test_cannot_sell_more_than_owned(self):
        self.buy(quantity="2")

        with self.assertRaises(ValueError):
            self.service.add_sell(
                self.USER_A, "BTC", Decimal("3"), Decimal("65000")
            )

        self.assertEqual(
            Decimal("2"),
            self.service.get_portfolio(self.USER_A, "BTC").quantity,
        )
        self.assertEqual(1, len(self.tx_repository.get_all(self.USER_A)))

    def test_cannot_sell_nonexistent_portfolio(self):
        with self.assertRaises(ValueError):
            self.service.add_sell(
                self.USER_A, "SOL", Decimal("1"), Decimal("150")
            )

        self.assertIsNone(self.service.get_portfolio(self.USER_A, "SOL"))

    # ---------------- PORTFOLIO ----------------

    def test_get_portfolio_is_case_insensitive(self):
        self.buy(symbol="btc")

        self.assertIsInstance(
            self.service.get_portfolio(self.USER_A, "BTC"), Portfolio
        )
        self.assertIs(
            self.service.get_portfolio(self.USER_A, "btc"),
            self.service.get_portfolio(self.USER_A, "BTC"),
        )

    def test_get_portfolio_nonexistent_symbol_returns_none(self):
        self.assertIsNone(
            self.service.get_portfolio(self.USER_A, "SOL")
        )

    def test_get_portfolio_empty_symbol_raises(self):
        for symbol in ("", "  "):
            with self.subTest(symbol=symbol):
                with self.assertRaises(ValueError):
                    self.service.get_portfolio(self.USER_A, symbol)

    def test_get_all_transactions_returns_saved_transactions(self):
        tx1 = self.buy()
        tx2 = self.buy(symbol="ETH", quantity="2", price="3000")

        transactions = self.service.get_all_transactions(self.USER_A)
        ids = [tx.id for tx in transactions]

        self.assertEqual(2, len(transactions))
        self.assertIn(tx1.id, ids)
        self.assertIn(tx2.id, ids)

    # ---------------- MULTI-USER ISOLATION ----------------

    def test_users_have_separate_portfolios(self):
        self.buy(quantity="1", price="60000", user_id=self.USER_A)
        self.buy(quantity="3", price="70000", user_id=self.USER_B)

        portfolio_a = self.service.get_portfolio(self.USER_A, "BTC")
        portfolio_b = self.service.get_portfolio(self.USER_B, "BTC")

        self.assertEqual(Decimal("1"), portfolio_a.quantity)
        self.assertEqual(Decimal("3"), portfolio_b.quantity)

    def test_users_only_see_their_own_transactions(self):
        tx_a = self.buy(user_id=self.USER_A)
        tx_b = self.buy(
            symbol="ETH", quantity="2", price="3000",
            user_id=self.USER_B,
        )

        transactions_a = self.service.get_all_transactions(self.USER_A)
        transactions_b = self.service.get_all_transactions(self.USER_B)

        self.assertEqual([tx_a.id], [tx.id for tx in transactions_a])
        self.assertEqual([tx_b.id], [tx.id for tx in transactions_b])

    def test_user_cannot_read_another_users_transaction_by_id(self):
        tx = self.buy(user_id=self.USER_A)

        result = self.tx_repository.get_by_id(self.USER_B, tx.id)

        self.assertIsNone(result)

    def test_user_cannot_delete_another_users_transaction(self):
        tx = self.buy(user_id=self.USER_A)

        deleted = self.service.delete_transaction(self.USER_B, tx.id)

        self.assertFalse(deleted)
        self.assertIsNotNone(
            self.tx_repository.get_by_id(self.USER_A, tx.id)
        )

    def test_rebuild_portfolios_preserves_user_isolation(self):
        self.buy(quantity="1", user_id=self.USER_A)
        self.buy(quantity="2", user_id=self.USER_B)

        self.service.rebuild_portfolios(self.USER_A)
        self.service.rebuild_portfolios(self.USER_B)

        self.assertEqual(
            Decimal("1"),
            self.service.get_portfolio(self.USER_A, "BTC").quantity,
        )
        self.assertEqual(
            Decimal("2"),
            self.service.get_portfolio(self.USER_B, "BTC").quantity,
        )


if __name__ == "__main__":
    unittest.main()
