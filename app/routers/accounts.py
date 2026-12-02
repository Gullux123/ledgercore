
from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.models import User
from app.schemas.account import AccountCreate, AccountOut, AccountPage
from app.services import account_service


router = APIRouter(
    prefix="/v1/accounts",
    tags=["accounts"],
)


def _out(account, balance) -> AccountOut:
    return AccountOut(
        id=account.id,
        owner_id=account.owner_id,
        currency=account.currency,
        status=account.status,
        balance=balance.balance,
        created_at=account.created_at,
    )


@router.post("", response_model=AccountOut, status_code=201)
def create_account(
    body: AccountCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account, balance = account_service.open_account(
        db,
        user,
        body.currency,
    )

    return _out(account, balance)



@router.get("", response_model=AccountPage)
def list_my_accounts(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows, total = account_service.list_accounts(
        db,
        user,
        limit,
        offset,
    )

    return AccountPage(
        items=[_out(account, balance) for account, balance in rows],
        total=total,
        limit=limit,
        offset=offset,
    )



@router.get("/{account_id}", response_model=AccountOut)
def get_account(
    account_id: int = Path(ge=1),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = account_service.get_account_for_user(
        db,
        user,
        account_id,
    )

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Account not found",
        )

    account, balance = row

    return _out(account, balance)
