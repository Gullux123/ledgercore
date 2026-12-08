
from app.models import Account, AccountBalance
from app.services.ledger_service import fund_account, transfer_money
from app.services.statement_service import get_account_statement



def test_statement_shows_deposit(db, make_user):
    user = make_user()

    account = Account(
        owner_id=user["id"],
        currency="INR",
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

    fund_account(
        db=db,
        to_account_id=account.id,
        amount=10000,
        created_by=user["id"],
    )

    statement = get_account_statement(
        db=db,
        account_id=account.id,
    )

    assert statement["account_id"] == account.id
    assert len(statement["items"]) == 1

    item = statement["items"][0]

    assert item["entry_type"] == "DEPOSIT"
    assert item["direction"] == "CREDIT"
    assert item["amount"] == 10000
    assert item["signed_amount"] == 10000
    assert item["counterparty_account_id"] != account.id



def test_statement_shows_transfer_debit(db, make_user):
    user = make_user()

    source = Account(owner_id=user["id"], currency="INR")
    destination = Account(owner_id=user["id"], currency="INR")

    db.add_all([source, destination])
    db.flush()

    db.add_all([
        AccountBalance(
            account_id=source.id,
            balance=0,
            version=0,
        ),
        AccountBalance(
            account_id=destination.id,
            balance=0,
            version=0,
        ),
    ])
    db.commit()

    fund_account(
        db=db,
        to_account_id=source.id,
        amount=10000,
        created_by=user["id"],
    )

    transfer_money(
        db=db,
        from_account_id=source.id,
        to_account_id=destination.id,
        amount=5000,
        created_by=user["id"],
    )

    statement = get_account_statement(
        db=db,
        account_id=source.id,
    )

    transfer_item = next(
        item for item in statement["items"]
        if item["entry_type"] == "TRANSFER"
    )

    assert transfer_item["direction"] == "DEBIT"
    assert transfer_item["amount"] == 5000
    assert transfer_item["signed_amount"] == -5000
    assert transfer_item["counterparty_account_id"] == destination.id



def test_statement_shows_transfer_credit(db, make_user):
    user = make_user()

    source = Account(owner_id=user["id"], currency="INR")
    destination = Account(owner_id=user["id"], currency="INR")

    db.add_all([source, destination])
    db.flush()

    db.add_all([
        AccountBalance(
            account_id=source.id,
            balance=0,
            version=0,
        ),
        AccountBalance(
            account_id=destination.id,
            balance=0,
            version=0,
        ),
    ])
    db.commit()

    fund_account(
        db=db,
        to_account_id=source.id,
        amount=10000,
        created_by=user["id"],
    )

    transfer_money(
        db=db,
        from_account_id=source.id,
        to_account_id=destination.id,
        amount=5000,
        created_by=user["id"],
    )

    statement = get_account_statement(
        db=db,
        account_id=destination.id,
    )

    transfer_item = next(
        item for item in statement["items"]
        if item["entry_type"] == "TRANSFER"
    )

    assert transfer_item["direction"] == "CREDIT"
    assert transfer_item["amount"] == 5000
    assert transfer_item["signed_amount"] == 5000
    assert transfer_item["counterparty_account_id"] == source.id



def test_statement_pagination(db, make_user):
    user = make_user()

    account = Account(
        owner_id=user["id"],
        currency="INR",
    )
    db.add(account)
    db.flush()

    db.add(
        AccountBalance(
            account_id=account.id,
            balance=0,
            version=0,
        )
    )
    db.commit()

    for _ in range(3):
        fund_account(
            db=db,
            to_account_id=account.id,
            amount=1000,
            created_by=user["id"],
        )

    first_page = get_account_statement(
        db=db,
        account_id=account.id,
        limit=2,
    )

    assert len(first_page["items"]) == 2
    assert first_page["next_before_id"] is not None

    second_page = get_account_statement(
        db=db,
        account_id=account.id,
        limit=2,
        before_id=first_page["next_before_id"],
    )

    assert len(second_page["items"]) == 1
    assert second_page["next_before_id"] is None

    first_ids = {
        item["line_id"] for item in first_page["items"]
    }
    second_ids = {
        item["line_id"] for item in second_page["items"]
    }

    assert first_ids.isdisjoint(second_ids)

