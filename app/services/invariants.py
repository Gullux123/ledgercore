
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import Account, AccountBalance, LedgerLine


def check_ledger_invariants(db: Session):
    """Verify ledger entries, cached balances, and total balance."""

    signed_amount = case(
        (LedgerLine.direction == "CREDIT", LedgerLine.amount),
        else_=-LedgerLine.amount,
    )

    unbalanced_entries = db.execute(
        select(LedgerLine.entry_id)
        .group_by(LedgerLine.entry_id)
        .having(func.sum(signed_amount) != 0)
    ).all()

    assert not unbalanced_entries, (
        f"Unbalanced journal entries found: {unbalanced_entries}"
    )

    ledger_balances = db.execute(
        select(
            LedgerLine.account_id,
            func.sum(signed_amount).label("balance"),
        )
        .group_by(LedgerLine.account_id)
    ).all()

    calculated = {
        account_id: balance
        for account_id, balance in ledger_balances
    }

    cached_balances = db.execute(
        select(AccountBalance.account_id, AccountBalance.balance)
    ).all()

    cached = {
        account_id: balance
        for account_id, balance in cached_balances
    }

    all_account_ids = set(calculated) | set(cached)

    mismatches = {
        account_id: {
            "ledger": calculated.get(account_id, 0),
            "cached": cached.get(account_id, 0),
        }
        for account_id in all_account_ids
        if calculated.get(account_id, 0) != cached.get(account_id, 0)
    }

    assert not mismatches, f"Account balance mismatches found: {mismatches}"

    below_minimum = db.execute(
        select(Account.id, AccountBalance.balance, Account.min_balance)
        .join(
            AccountBalance,
            AccountBalance.account_id == Account.id,
        )
        .where(AccountBalance.balance < Account.min_balance)
    ).all()

    assert not below_minimum, (
        f"Accounts below minimum balance found: {below_minimum}"
    )

    total_balance = db.scalar(
        select(func.coalesce(func.sum(AccountBalance.balance), 0))
    )

    assert total_balance == 0, (
        f"Total account balance is not zero: {total_balance}"
    )
