
from sqlalchemy import case, select
from sqlalchemy.orm import Session, aliased

from app.models import JournalEntry, LedgerLine


def get_account_statement(
    db: Session,
    account_id: int,
    limit: int = 20,
    before_id: int | None = None,
):
    """Return a paginated transaction statement for an account."""

    counterparty_line = aliased(LedgerLine)

    stmt = (
        select(
            LedgerLine.id.label("line_id"),
            JournalEntry.id.label("entry_id"),
            JournalEntry.type.label("entry_type"),
            LedgerLine.direction,
            LedgerLine.amount,
            case(
                (LedgerLine.direction == "DEBIT", -LedgerLine.amount),
                else_=LedgerLine.amount,
            ).label("signed_amount"),
            counterparty_line.account_id.label(
                "counterparty_account_id"
            ),
            JournalEntry.description,
            JournalEntry.created_at,
        )
        .join(
            JournalEntry,
            JournalEntry.id == LedgerLine.entry_id,
        )
        .join(
            counterparty_line,
            (counterparty_line.entry_id == LedgerLine.entry_id)
            & (counterparty_line.id != LedgerLine.id),
        )
        .where(LedgerLine.account_id == account_id)
        .order_by(LedgerLine.id.desc())
        .limit(limit + 1)
    )

    if before_id is not None:
        stmt = stmt.where(LedgerLine.id < before_id)

    rows = db.execute(stmt).mappings().all()

    has_more = len(rows) > limit
    rows = rows[:limit]

    items = [
        dict(row)
        for row in rows
    ]

    next_before_id = (
        items[-1]["line_id"]
        if has_more and items
        else None
    )

    return {
        "account_id": account_id,
        "items": items,
        "next_before_id": next_before_id,
    }
