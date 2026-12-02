from app.core.db import SessionLocal
from app.models import Account

import pytest
from sqlalchemy import func, select

from app.services import account_service
from app.models import User

def open_account(client, user):
    response = client.post(
        "/v1/accounts",
        json={},
        headers=user["headers"],
    )
    assert response.status_code == 201
    return response.json()


def test_open_account_starts_with_zero_balance(client, make_user):
    user = make_user()

    account = open_account(client, user)

    assert account["owner_id"] == user["id"]
    assert account["balance"] == 0
    assert account["currency"] == "INR"
    assert account["status"] == "ACTIVE"


def test_open_account_requires_auth(client):
    response = client.post(
        "/v1/accounts",
        json={},
    )

    assert response.status_code == 401


def test_unsupported_currency_returns_422(client, make_user):
    user = make_user()

    response = client.post(
        "/v1/accounts",
        json={"currency": "XYZ"},
        headers=user["headers"],
    )

    assert response.status_code == 422


def test_client_cannot_set_min_balance(client, make_user):
    user = make_user()

    response = client.post(
        "/v1/accounts",
        json={"min_balance": -1000000},
        headers=user["headers"],
    )

    assert response.status_code == 201

    with SessionLocal() as db:
        account = db.get(Account, response.json()["id"])
        assert account.min_balance == 0


def test_list_returns_only_my_accounts(client, make_user):
    user_a = make_user()
    user_b = make_user()

    for _ in range(3):
        open_account(client, user_a)

    open_account(client, user_b)

    response = client.get(
        "/v1/accounts",
        headers=user_a["headers"],
    )

    assert response.status_code == 200

    body = response.json()

    assert body["total"] == 3
    assert len(body["items"]) == 3
    assert all(
        account["owner_id"] == user_a["id"]
        for account in body["items"]
    )


def test_pagination(client, make_user):
    user = make_user()

    account_ids = [
        open_account(client, user)["id"]
        for _ in range(5)
    ]

    response = client.get(
        "/v1/accounts?limit=2&offset=2",
        headers=user["headers"],
    )

    assert response.status_code == 200

    body = response.json()

    assert body["total"] == 5
    assert len(body["items"]) == 2
    assert [account["id"] for account in body["items"]] == account_ids[2:4]


import pytest


@pytest.mark.parametrize(
    "query",
    ["limit=0", "limit=101", "offset=-1"],
)
def test_pagination_validation(client, make_user, query):
    user = make_user()

    response = client.get(
        f"/v1/accounts?{query}",
        headers=user["headers"],
    )

    assert response.status_code == 422


def test_owner_can_get_account(client, make_user):
    user = make_user()

    account = open_account(client, user)

    response = client.get(
        f"/v1/accounts/{account['id']}",
        headers=user["headers"],
    )

    assert response.status_code == 200
    assert response.json()["id"] == account["id"]
    assert response.json()["owner_id"] == user["id"]


def test_other_user_gets_404(client, make_user):
    user_a = make_user()
    user_b = make_user()

    account = open_account(client, user_a)

    response = client.get(
        f"/v1/accounts/{account['id']}",
        headers=user_b["headers"],
    )

    assert response.status_code == 404


def test_admin_can_get_any_account(client, make_user):
    user = make_user()
    admin = make_user(role="admin")

    account = open_account(client, user)

    response = client.get(
        f"/v1/accounts/{account['id']}",
        headers=admin["headers"],
    )

    assert response.status_code == 200
    assert response.json()["id"] == account["id"]


def test_missing_account_returns_404(client, make_user):
    user = make_user()

    response = client.get(
        "/v1/accounts/999999",
        headers=user["headers"],
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Account not found"


def test_get_account_requires_auth(client):
    response = client.get("/v1/accounts/1")

    assert response.status_code == 401


def test_open_account_is_atomic(monkeypatch, make_user):
    user_data = make_user()

    class Boom:
        def __init__(self, *args, **kwargs):
            raise RuntimeError("Simulated balance creation failure")

    monkeypatch.setattr(account_service, "AccountBalance", Boom)

    with SessionLocal() as db:
        user = db.get(User, user_data["id"])

        with pytest.raises(RuntimeError):
            account_service.open_account(db, user, "INR")

    with SessionLocal() as db:
        account_count = db.scalar(
            select(func.count()).select_from(Account)
        )

        assert account_count == 0