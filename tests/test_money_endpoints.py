def open_account(client, user):
    response = client.post(
        "/v1/accounts",
        json={},
        headers=user["headers"],
    )
    assert response.status_code == 201
    return response.json()


def create_deposit(client, user, account_id, amount):
    return client.post(
        "/v1/deposits",
        json={
            "account_id": account_id,
            "amount": amount,
        },
        headers=user["headers"],
    )

def test_deposit_endpoint(client, make_user):
    user = make_user()
    account = open_account(client, user)

    response = create_deposit(
        client,
        user,
        account["id"],
        10000,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["type"] == "DEPOSIT"
    assert data["account_id"] == account["id"]
    assert data["amount"] == 10000

def create_transfer(client, user, from_id, to_id, amount):
    return client.post(
        "/v1/transfers",
        json={
            "from_account_id": from_id,
            "to_account_id": to_id,
            "amount": amount,
        },
        headers=user["headers"],
    )


def test_transfer_endpoint(client, make_user):
    user = make_user()

    source = open_account(client, user)
    destination = open_account(client, user)

    deposit = create_deposit(
        client, user, source["id"], 20000
    )
    assert deposit.status_code == 201

    response = create_transfer(
        client,
        user,
        source["id"],
        destination["id"],
        5000,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["type"] == "TRANSFER"
    assert data["from_account_id"] == source["id"]
    assert data["to_account_id"] == destination["id"]
    assert data["amount"] == 5000

def test_statement_endpoint(client, make_user):
    user = make_user()
    account = open_account(client, user)

    deposit = create_deposit(
        client, user, account["id"], 10000
    )
    assert deposit.status_code == 201

    response = client.get(
        f"/v1/accounts/{account['id']}/statement",
        headers=user["headers"],
    )

    assert response.status_code == 200

    data = response.json()

    assert data["account_id"] == account["id"]
    assert len(data["items"]) == 1
    assert data["items"][0]["entry_type"] == "DEPOSIT"
    assert data["items"][0]["direction"] == "CREDIT"
    assert data["items"][0]["amount"] == 10000
    assert data["items"][0]["signed_amount"] == 10000

def test_user_cannot_view_another_users_statement(client, make_user):
    user1 = make_user()
    user2 = make_user()

    account = open_account(client, user1)

    response = client.get(
        f"/v1/accounts/{account['id']}/statement",
        headers=user2["headers"],
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Account not found"


def test_user_cannot_deposit_into_another_users_account(client, make_user):
    user1 = make_user()
    user2 = make_user()

    account = open_account(client, user1)

    response = create_deposit(
        client,
        user2,
        account["id"],
        10000,
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Account not found"

def test_user_cannot_transfer_from_another_users_account(client, make_user):
    user1 = make_user()
    user2 = make_user()

    source = open_account(client, user1)
    destination = open_account(client, user2)

    response = create_transfer(
        client,
        user2,
        source["id"],
        destination["id"],
        1000,
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Source or destination account not found"


def test_deposit_rejects_zero_amount(client, make_user):
    user = make_user()
    account = open_account(client, user)

    response = create_deposit(
        client,
        user,
        account["id"],
        0,
    )

    assert response.status_code == 422


def test_deposit_rejects_negative_amount(client, make_user):
    user = make_user()
    account = open_account(client, user)

    response = create_deposit(
        client,
        user,
        account["id"],
        -100,
    )

    assert response.status_code == 422


def test_transfer_rejects_zero_amount(client, make_user):
    user = make_user()

    source = open_account(client, user)
    destination = open_account(client, user)

    response = create_transfer(
        client,
        user,
        source["id"],
        destination["id"],
        0,
    )

    assert response.status_code == 422


def test_statement_endpoint_pagination(client, make_user):
    user = make_user()
    account = open_account(client, user)

    for _ in range(3):
        response = create_deposit(
            client, user, account["id"], 10000
        )
        assert response.status_code == 201

    first_page = client.get(
        f"/v1/accounts/{account['id']}/statement?limit=2",
        headers=user["headers"],
    )

    assert first_page.status_code == 200

    first_data = first_page.json()

    assert len(first_data["items"]) == 2
    assert first_data["next_before_id"] is not None

    before_id = first_data["next_before_id"]

    second_page = client.get(
        f"/v1/accounts/{account['id']}/statement"
        f"?limit=2&before_id={before_id}",
        headers=user["headers"],
    )

    assert second_page.status_code == 200

    second_data = second_page.json()

    assert len(second_data["items"]) == 1
    assert second_data["next_before_id"] is None

    first_ids = {
        item["line_id"] for item in first_data["items"]
    }
    second_ids = {
        item["line_id"] for item in second_data["items"]
    }

    assert first_ids.isdisjoint(second_ids)