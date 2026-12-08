
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.models import User
from app.schemas.transfer import DepositCreate, TransferOut
from app.services.account_service import get_account_for_user
from app.services.errors import (
    AccountNotFound,
    InsufficientFunds,
    InvalidTransfer,
)
from app.schemas.transfer import DepositCreate, DepositOut
from app.services.ledger_service import fund_account

router = APIRouter(
    prefix="/v1/deposits",
    tags=["deposits"],
)


@router.post("", response_model=DepositOut, status_code=201)
def create_deposit(
    body: DepositCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = get_account_for_user(
        db, user, body.account_id
    )

    if account is None:
        raise HTTPException(
            status_code=404,
            detail="Account not found",
        )

    try:
        entry = fund_account(
            db=db,
            to_account_id=body.account_id,
            amount=body.amount,
            created_by=user.id,
            description=body.description,
        )

    except AccountNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except InsufficientFunds as exc:
        raise HTTPException(status_code=409, detail=str(exc))

    except InvalidTransfer as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return DepositOut(
    entry_id=entry.id,
    type=entry.type,
    account_id=body.account_id,
    amount=body.amount,
    description=entry.description,
    created_at=entry.created_at,
)
