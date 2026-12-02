
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class AccountCreate(BaseModel):
    currency: Literal["INR"] = "INR"


class AccountOut(BaseModel):
    id: int
    owner_id: int
    currency: str
    status: str
    balance: int
    created_at: datetime


class AccountPage(BaseModel):
    items: list[AccountOut]
    total: int
    limit: int
    offset: int
