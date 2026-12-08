
import os
import uuid
from pathlib import Path

from app.services import account_service

import pytest
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

# Read and validate the test database URL.
TEST_URL = os.getenv("TEST_DATABASE_URL")

if not TEST_URL:
    raise RuntimeError("TEST_DATABASE_URL is not set in .env")

database_name = TEST_URL.rsplit("/", 1)[-1].split("?")[0]

if not database_name.endswith("_test"):
    raise RuntimeError("Refusing to run: test database name must end with _test")

# Set the test URL BEFORE importing the application database module.
os.environ["DATABASE_URL"] = TEST_URL

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

import app.models  # noqa: E402, F401
from app.core.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def migrated_db():
    """Build the test schema using real Alembic migrations."""
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "alembic"))

    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")

    yield


@pytest.fixture(autouse=True)
def clean_tables():
    """Empty every table after each test."""
    yield

    with engine.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))

        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(text(f"TRUNCATE TABLE `{table.name}`"))

        conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def make_user(client):
    """Register a user, optionally set a role, and return auth headers."""

    def _make(email=None, password="Passw0rd!x", role="user"):
        email = email or f"user_{uuid.uuid4().hex[:10]}@test.com"

        response = client.post(
            "/v1/auth/register",
            json={"email": email, "password": password},
        )
        assert response.status_code == 201

        user_id = response.json()["id"]

        if role != "user":
            with SessionLocal() as db:
                db.get(User, user_id).role = role
                db.commit()

        token_response = client.post(
            "/v1/auth/login",
            data={"username": email, "password": password},
        )

        token = token_response.json()["access_token"]

        return {
            "id": user_id,
            "email": email,
            "headers": {"Authorization": f"Bearer {token}"},
        }

    return _make

@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session

@pytest.fixture
def system(db):
    return account_service.get_or_create_system_account(
        db,
        "INR",
    )
