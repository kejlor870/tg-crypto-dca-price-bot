import csv
from io import StringIO

from services.transaction_service import TransactionService


def export_transactions_csv(service: TransactionService, user_id: int) -> bytes:
    transactions = service.get_all_transactions(user_id)

    output = StringIO(newline="")
    writer = csv.writer(output, delimiter=";")

    writer.writerow([
        "Date",
        "Type",
        "Symbol",
        "Quantity",
        "Price",
        "Transaction Value",
        "Transaction ID",
    ])

    # From oldest to newest tx
    for tx in reversed(transactions):
        writer.writerow([
            tx.created_at.isoformat(),
            tx.transaction_type.value,
            tx.symbol,
            str(tx.quantity),
            str(tx.price),
            str(tx.value),
            str(tx.id),
        ])

    # UTF-8 BOM for better handling polish chars
    return output.getvalue().encode("utf-8-sig")
