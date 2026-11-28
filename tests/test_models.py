import pytest
import uuid
from sqlalchemy.exc import IntegrityError

from app.models import User, Account


def test_user_email_must_be_unique(db_session):
    email = f"duplicate-{uuid.uuid4().hex}@example.com"

    user1 = User(
        email=email,
        password_hash="hash1"
    )

    user2 = User(
        email=email,
        password_hash="hash2"
    )

    db_session.add(user1)
    db_session.flush()

    db_session.add(user2)

    with pytest.raises(IntegrityError):
        db_session.flush()

    db_session.rollback()


def test_account_must_reference_existing_user(db_session):
    account = Account(owner_id=999999)

    db_session.add(account)

    with pytest.raises(IntegrityError):
        db_session.flush()

    db_session.rollback()