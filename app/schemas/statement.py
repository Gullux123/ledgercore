
from datetime import datetime

from pydantic import BaseModel


class StatementLine(BaseModel):
    line_id: int
    entry_id: int
    entry_type: str
    direction: str
    amount: int
    signed_amount: int
    counterparty_account_id: int
    description: str | None
    created_at: datetime


class StatementPage(BaseModel):
    account_id: int
    items: list[StatementLine]
    next_before_id: int | None
