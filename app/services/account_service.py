
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Account, AccountBalance, User

SYSTEM_EMAIL = "system@ledgercore.local"
SYSTEM_MIN_BALANCE = -(2 ** 62)

def open_account(db: Session, user: User, currency: str):
    """Create an account and its zero-balance row in one transaction."""

    try:
        account = Account(
            owner_id=user.id,
            currency=currency,
        )

        db.add(account)
        db.flush()

        balance = AccountBalance(
            account_id=account.id,
            balance=0,
            version=0,
        )

        db.add(balance)

        db.commit()
        db.refresh(account)

        return account, balance

    except Exception:
        db.rollback()
        raise


def list_accounts(db: Session, user: User, limit: int, offset: int):
    stmt = (
        select(Account, AccountBalance)
        .join(
            AccountBalance,
            AccountBalance.account_id == Account.id,
        )
        .where(Account.owner_id == user.id)
        .order_by(Account.id)
        .limit(limit)
        .offset(offset)
    )

    rows = db.execute(stmt).all()

    total = db.scalar(
        select(func.count())
        .select_from(Account)
        .where(Account.owner_id == user.id)
    )

    return rows, total


def get_account_for_user(db: Session, user: User, account_id: int):
    """Return (account, balance) or None if not found or not accessible."""

    row = db.execute(
        select(Account, AccountBalance)
        .join(
            AccountBalance,
            AccountBalance.account_id == Account.id,
        )
        .where(Account.id == account_id)
    ).first()

    if row is None:
        return None

    account, balance = row

    if account.owner_id != user.id and user.role != "admin":
        return None

    return account, balance


def get_or_create_system_account(db: Session, currency: str):
    """Return the system account for a currency, creating it if necessary."""

    user = db.scalar(
        select(User).where(User.email == SYSTEM_EMAIL)
    )

    if user is None:
        user = User(
            email=SYSTEM_EMAIL,
            password_hash="!",
            role="system",
        )
        db.add(user)
        db.flush()

    account = db.scalar(
        select(Account).where(
            Account.type == "SYSTEM",
            Account.currency == currency,
        )
    )

    if account is None:
        account = Account(
            owner_id=user.id,
            currency=currency,
            type="SYSTEM",
            min_balance=SYSTEM_MIN_BALANCE,
        )
        db.add(account)
        db.flush()

        balance = AccountBalance(
            account_id=account.id,
            balance=0,
            version=0,
        )
        db.add(balance)

    db.commit()
    db.refresh(account)

    return account
