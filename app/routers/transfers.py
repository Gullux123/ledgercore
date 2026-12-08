
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.models import User
from app.schemas.transfer import TransferCreate, TransferOut
from app.services.account_service import get_account_for_user
from app.services.errors import (
    AccountNotFound,
    InsufficientFunds,
    InvalidTransfer,
)
from app.services.ledger_service import transfer_money


router = APIRouter(
    prefix="/v1/transfers",
    tags=["transfers"],
)


@router.post("", response_model=TransferOut, status_code=201)
def create_transfer(
    body: TransferCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    source = get_account_for_user(
        db, user, body.from_account_id
    )
    destination = get_account_for_user(
        db, user, body.to_account_id
    )

    if source is None or destination is None:
        raise HTTPException(
            status_code=404,
            detail="Source or destination account not found",
        )

    try:
        entry = transfer_money(
            db=db,
            from_account_id=body.from_account_id,
            to_account_id=body.to_account_id,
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

    return TransferOut(
        entry_id=entry.id,
        type=entry.type,
        from_account_id=body.from_account_id,
        to_account_id=body.to_account_id,
        amount=body.amount,
        description=entry.description,
        created_at=entry.created_at,
    )
