from src.models import Transaction


def detect_duplicates(transactions: list[Transaction]) -> list[Transaction]:
    """Flag duplicate transactions based on (date, amount, description, account_name).

    Only the second and subsequent occurrences are flagged as duplicates.
    The first occurrence is kept as non-duplicate.
    """
    seen: dict[tuple, int] = {}

    for i, txn in enumerate(transactions):
        key = (
            txn.date,
            txn.amount,
            txn.description.strip().lower(),
            txn.account_name,
        )
        if key in seen:
            transactions[i].is_duplicate = True
        else:
            seen[key] = i

    return transactions
