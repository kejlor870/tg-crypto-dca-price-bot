from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from database.transaction_repository import TransactionRepository
from models.portfolio import Portfolio
from models.transaction import Transaction, TransactionType


class TransactionService:

    def __init__(self, tr_repository: TransactionRepository) -> None:
        self._repository = tr_repository
        self._portfolios: dict[int, dict[str, Portfolio]] = {}

    def add_buy(self, user_id: int, symbol: str, quantity: Decimal, price: Decimal) -> Transaction:
        if not symbol or not symbol.strip():
            raise ValueError("Symbol can not be empty.")

        normalized_symbol = symbol.strip().upper()

        new_transaction = Transaction(TransactionType.BUY, normalized_symbol, quantity, price, user_id)

        user_portfolios = self._portfolios.setdefault(user_id, {})
        current_portfolio = user_portfolios.get(normalized_symbol)

        # If portfolio for given symbol doesn't exist create new empty Portfolio and
        #   add it to dictionary
        if current_portfolio is None:
            current_portfolio = Portfolio(normalized_symbol, Decimal("0"), Decimal("0"))

        # Add buy Transaction to transaction repository
        self._repository.save(new_transaction)
        
        try:
            # Change portfolio for provided coin
            current_portfolio.buy(quantity, price)

            user_portfolios[normalized_symbol] = current_portfolio

        except Exception:
            self.rebuild_portfolios(user_id)
            raise

        return new_transaction

    def add_sell(self, user_id: int, symbol: str, quantity: Decimal, price: Decimal) -> Transaction:
        if not symbol or not symbol.strip():
            raise ValueError("Symbol can not be empty.")

        normalized_symbol = symbol.strip().upper()

        user_portfolios = self._portfolios.get(user_id, {})

        current_portfolio = user_portfolios.get(normalized_symbol)

        if current_portfolio is None:
            raise ValueError("Not found portfolio for provided symbol.")

        if quantity > current_portfolio.quantity:
            raise ValueError("Cannot sell more than the current portfolio quantity.")

        new_transaction = Transaction(TransactionType.SELL, normalized_symbol, quantity, price, user_id)

        # Add new sell transaction to transaction repository
        self._repository.save(new_transaction)

        try:
            # Update portfolio for coin - quantity and total_cost
            current_portfolio.sell(quantity, price)

        except Exception:
            self.rebuild_portfolios(user_id)
            raise

        return new_transaction

    def get_portfolio(self, user_id: int, symbol: str) -> Portfolio | None:
        if not symbol or not symbol.strip():
            raise ValueError("Symbol can not be empty.")

        normalized_symbol = symbol.strip().upper()

        return self._portfolios.get(user_id, {}).get(normalized_symbol)

    def get_all_portfolios(self, user_id: int) -> list[Portfolio]:
        return list(self._portfolios.get(user_id, {}).values())

    def get_all_transactions(self, user_id: int) -> list[Transaction]:
        return self._repository.get_all(user_id)

    def delete_transaction(self, user_id: int, transaction_id: UUID) -> bool:
        # Check whether the transaction exists.
        transaction = self._repository.get_by_id(user_id, transaction_id)

        if transaction is None:
            return False

        # Load all transactions except the one we want to delete.
        remaining_transactions = [
            tx
            for tx in self._repository.get_all(user_id)
            if tx.id != transaction_id
        ]

        # Validate the remaining history using temporary portfolios.
        test_portfolios: dict[str, Portfolio] = {}

        for tx in reversed(remaining_transactions):
            symbol = tx.symbol

            if tx.transaction_type == TransactionType.BUY:
                if symbol not in test_portfolios:
                    test_portfolios[symbol] = Portfolio(
                        symbol,
                        Decimal("0"),
                        Decimal("0")
                    )

                test_portfolios[symbol].buy(tx.quantity, tx.price)

            elif tx.transaction_type == TransactionType.SELL:
                if symbol not in test_portfolios:
                    raise ValueError(
                        f"Cannot delete this transaction: "
                        f"remaining history contains a SELL without a previous BUY for {symbol}."
                    )

                test_portfolios[symbol].sell(tx.quantity, tx.price)

            else:
                raise ValueError(f"Unsupported transaction type: {tx.transaction_type}")

        # The remaining history is valid, so delete the transaction.
        deleted = self._repository.delete_by_id(user_id, transaction_id)

        if not deleted:
            return False

        # Recalculate the real portfolios from the remaining history.
        self.rebuild_portfolios(user_id)

        return True

    def rebuild_portfolios(self, user_id: int) -> None:
        self._portfolios[user_id] = {}

        transactions = self._repository.get_all(user_id)

        for transaction in reversed(transactions):
            symbol = transaction.symbol
            user_portfolios = self._portfolios[user_id]

            # BUY
            if transaction.transaction_type == TransactionType.BUY:
                # If coin symbol not have portfolio - create it
                if symbol not in user_portfolios:
                    user_portfolios[symbol] = Portfolio(
                        symbol,
                        Decimal("0"),
                        Decimal("0")
                    )

                user_portfolios[symbol].buy(transaction.quantity, transaction.price)

            # SELL
            elif transaction.transaction_type == TransactionType.SELL:
                if symbol not in user_portfolios:
                    raise ValueError(f"Can not rebuild portfolio for {symbol}: \nSELL transaction without previous BUY.")

                user_portfolios[symbol].sell(transaction.quantity, transaction.price)

            else:
                raise ValueError(f"Unsupported transaction type: {transaction.transaction_type}")

            # service.rebuild_portfolios()

    # Delete a user transaction history and clear their portfolio
    def reset_user_data(self, user_id: int) -> int:
        deleted_count = self._repository.delete_all_for_user(user_id)

        # Clear in the memory portfolio only after successful DB deletion
        self._portfolios.pop(user_id, None)

        return deleted_count
