
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.services.account_service import get_or_create_system_account
from app.models import Account, AccountBalance, JournalEntry, LedgerLine
from app.services.errors import (
    AccountNotFound,
    InsufficientFunds,
    InvalidTransfer,
)


def transfer_money(
    db: Session,
    from_account_id: int,
    to_account_id: int,
    amount: int,
    created_by: int,
    description: str | None = None,
    entry_type: str = "TRANSFER",
):
    """Transfer money between two accounts using integer paise."""

    if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
        raise InvalidTransfer("Amount must be a positive integer in paise.")

    if from_account_id == to_account_id:
        raise InvalidTransfer("Cannot transfer money to the same account.")

    # Lock both account and balance rows in a consistent order.
    locked_rows = db.execute(
        select(Account, AccountBalance)
        .join(
            AccountBalance,
            AccountBalance.account_id == Account.id,
        )
        .where(
            Account.id.in_([from_account_id, to_account_id])
        )
        .order_by(Account.id)
        .with_for_update()
    ).all()

    locked_accounts = {
        account.id: (account, balance)
        for account, balance in locked_rows
    }

    if len(locked_accounts) != 2:
        raise AccountNotFound(
            "Source or destination account not found."
        )

    from_account, from_balance = locked_accounts[from_account_id]
    to_account, to_balance = locked_accounts[to_account_id]

    if from_account.currency != to_account.currency:
        raise InvalidTransfer("Cannot transfer between different currencies.")

    if from_account.status != "ACTIVE" or to_account.status != "ACTIVE":
        raise InvalidTransfer("Both accounts must be active.")

    new_from_balance = from_balance.balance - amount

    if new_from_balance < from_account.min_balance:
        raise InsufficientFunds("Insufficient funds for this transfer.")

    try:
        entry = JournalEntry(
    type=entry_type,
    description=description,
    created_by=created_by,
)

        db.add(entry)
        db.flush()

        debit_line = LedgerLine(
            entry_id=entry.id,
            account_id=from_account.id,
            direction="DEBIT",
            amount=amount,
        )

        credit_line = LedgerLine(
            entry_id=entry.id,
            account_id=to_account.id,
            direction="CREDIT",
            amount=amount,
        )

        db.add_all([debit_line, credit_line])

        from_balance.balance = new_from_balance
        to_balance.balance += amount

        from_balance.version += 1
        to_balance.version += 1

        db.commit()

        db.refresh(entry)
        db.refresh(from_balance)
        db.refresh(to_balance)

        return entry

    except Exception:
        db.rollback()
        raise


def fund_account(
    db: Session,
    to_account_id: int,
    amount: int,
    created_by: int,
    description: str | None = None,
):
    """Add simulated funds to an account from the system account."""

    destination = db.get(Account, to_account_id)

    if destination is None:
        raise AccountNotFound("Destination account not found.")

    system_account = get_or_create_system_account(
        db,
        destination.currency,
    )

    return transfer_money(
        db=db,
        from_account_id=system_account.id,
        to_account_id=destination.id,
        amount=amount,
        created_by=created_by,
        description=description or "Account funding",
        entry_type="DEPOSIT",
    )
