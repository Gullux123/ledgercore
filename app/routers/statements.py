from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.models import User
from app.schemas.statement import StatementPage
from app.services.account_service import get_account_for_user
from app.services.statement_service import get_account_statement

router = APIRouter(
    prefix="/v1/accounts",
    tags=["statements"],
)


@router.get("/{account_id}/statement", response_model=StatementPage)
def read_account_statement(
    account_id: int,
    limit: int = Query(default=20, ge=1, le=100),
    before_id: int | None = Query(default=None, ge=1),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = get_account_for_user(db, user, account_id)

    if account is None:
        raise HTTPException(
        status_code=404,
        detail="Account not found",
    )

    return get_account_statement(
    db=db,
    account_id=account_id,
    limit=limit,
    before_id=before_id,
)