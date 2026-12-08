
from datetime import datetime

from pydantic import BaseModel, Field, StrictInt


MAX_AMOUNT = 10**12  # Maximum amount in paise


class TransferCreate(BaseModel):
    from_account_id: StrictInt = Field(ge=1)
    to_account_id: StrictInt = Field(ge=1)
    amount: StrictInt = Field(gt=0, le=MAX_AMOUNT)
    description: str | None = Field(default=None, max_length=255)


class DepositCreate(BaseModel):
    account_id: StrictInt = Field(ge=1)
    amount: StrictInt = Field(gt=0, le=MAX_AMOUNT)
    description: str | None = Field(default=None, max_length=255)


class TransferOut(BaseModel):
    entry_id: int
    type: str
    from_account_id: int
    to_account_id: int
    amount: int
    description: str | None
    created_at: datetime


class DepositOut(BaseModel):
    entry_id: int
    type: str
    account_id: int
    amount: int
    description: str | None
    created_at: datetime