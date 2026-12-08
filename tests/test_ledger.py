from app.models import AccountBalance

from app.models import Account, AccountBalance, LedgerLine, JournalEntry
from app.services.ledger_service import fund_account, transfer_money

import pytest
from app.services.errors import InsufficientFunds

from app.services.errors import InvalidTransfer

from app.services.errors import AccountNotFound

from app.services.invariants import check_ledger_invariants

from unittest.mock import patch

from sqlalchemy.exc import OperationalError



from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from sqlalchemy.orm import Session
from app.core.db import SessionLocal

def test_system_account_created(db, system):
    assert system.type == "SYSTEM"
    assert system.currency == "INR"
    assert system.min_balance < 0

    balance = db.get(AccountBalance, system.id)

    assert balance is not None
    assert balance.balance == 0
    assert balance.version == 0

def test_fund_account(db, make_user, system):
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

    entry = fund_account(
        db=db,
        to_account_id=account.id,
        amount=10000,
        created_by=user["id"],
    )

    db.refresh(balance)

    assert entry.type == "TRANSFER"
    assert balance.balance == 10000
    assert balance.version == 1

    lines = db.query(LedgerLine).filter(
        LedgerLine.entry_id == entry.id
    ).all()

    assert len(lines) == 2
    assert sum(line.amount for line in lines) == 20000


def test_transfer_between_users(db, make_user, system):
    user_a = make_user()
    user_b = make_user()

    account_a = Account(owner_id=user_a["id"], currency="INR")
    account_b = Account(owner_id=user_b["id"], currency="INR")

    db.add_all([account_a, account_b])
    db.flush()

    balance_a = AccountBalance(
        account_id=account_a.id,
        balance=0,
        version=0,
    )
    balance_b = AccountBalance(
        account_id=account_b.id,
        balance=0,
        version=0,
    )

    db.add_all([balance_a, balance_b])
    db.commit()

    # Fund Account A with ₹1,000.
    fund_account(
        db=db,
        to_account_id=account_a.id,
        amount=100000,
        created_by=user_a["id"],
    )

    # Transfer ₹300 from A to B.
    entry = transfer_money(
        db=db,
        from_account_id=account_a.id,
        to_account_id=account_b.id,
        amount=30000,
        created_by=user_a["id"],
        description="Payment to user B",
    )

    db.refresh(balance_a)
    db.refresh(balance_b)

    assert entry.type == "TRANSFER"
    assert balance_a.balance == 70000
    assert balance_b.balance == 30000
    assert balance_a.version == 2
    assert balance_b.version == 1

def test_transfer_rejects_insufficient_funds(db, make_user, system):
    user = make_user()

    account_a = Account(owner_id=user["id"], currency="INR")
    account_b = Account(owner_id=user["id"], currency="INR")

    db.add_all([account_a, account_b])
    db.flush()

    db.add_all([
        AccountBalance(
            account_id=account_a.id,
            balance=0,
            version=0,
        ),
        AccountBalance(
            account_id=account_b.id,
            balance=0,
            version=0,
        ),
    ])
    db.commit()

    # Fund Account A with ₹100.
    fund_account(
        db=db,
        to_account_id=account_a.id,
        amount=10000,
        created_by=user["id"],
    )

    # Attempt to transfer ₹200.
    with pytest.raises(InsufficientFunds):
        transfer_money(
            db=db,
            from_account_id=account_a.id,
            to_account_id=account_b.id,
            amount=20000,
            created_by=user["id"],
        )

@pytest.mark.parametrize("amount", [0, -100, 100.50, True])
def test_transfer_rejects_invalid_amounts(db, make_user, system, amount):
    user = make_user()

    account_a = Account(owner_id=user["id"], currency="INR")
    account_b = Account(owner_id=user["id"], currency="INR")

    db.add_all([account_a, account_b])
    db.flush()

    db.add_all([
        AccountBalance(account_id=account_a.id, balance=0, version=0),
        AccountBalance(account_id=account_b.id, balance=0, version=0),
    ])
    db.commit()

    with pytest.raises(InvalidTransfer):
        transfer_money(
            db=db,
            from_account_id=account_a.id,
            to_account_id=account_b.id,
            amount=amount,
            created_by=user["id"],
        )

def test_transfer_rejects_same_account(db, make_user, system):
    user = make_user()

    account = Account(owner_id=user["id"], currency="INR")

    db.add(account)
    db.flush()

    balance = AccountBalance(
        account_id=account.id,
        balance=10000,
        version=0,
    )

    db.add(balance)
    db.commit()

    with pytest.raises(InvalidTransfer):
        transfer_money(
            db=db,
            from_account_id=account.id,
            to_account_id=account.id,
            amount=1000,
            created_by=user["id"],
        )

def test_transfer_rejects_missing_account(db, make_user, system):
    user = make_user()

    account = Account(owner_id=user["id"], currency="INR")

    db.add(account)
    db.flush()

    db.add(
        AccountBalance(
            account_id=account.id,
            balance=10000,
            version=0,
        )
    )
    db.commit()

    with pytest.raises(AccountNotFound):
        transfer_money(
            db=db,
            from_account_id=account.id,
            to_account_id=999999,
            amount=1000,
            created_by=user["id"],
        )

def test_transfer_rejects_different_currencies(db, make_user, system):
    user = make_user()

    account_a = Account(owner_id=user["id"], currency="INR")
    account_b = Account(owner_id=user["id"], currency="USD")

    db.add_all([account_a, account_b])
    db.flush()

    db.add_all([
        AccountBalance(
            account_id=account_a.id,
            balance=10000,
            version=0,
        ),
        AccountBalance(
            account_id=account_b.id,
            balance=0,
            version=0,
        ),
    ])
    db.commit()

    with pytest.raises(InvalidTransfer):
        transfer_money(
            db=db,
            from_account_id=account_a.id,
            to_account_id=account_b.id,
            amount=1000,
            created_by=user["id"],
        )

def test_transfer_rejects_inactive_account(db, make_user, system):
    user = make_user()

    account_a = Account(
        owner_id=user["id"],
        currency="INR",
        status="INACTIVE",
    )
    account_b = Account(
        owner_id=user["id"],
        currency="INR",
    )

    db.add_all([account_a, account_b])
    db.flush()

    db.add_all([
        AccountBalance(
            account_id=account_a.id,
            balance=10000,
            version=0,
        ),
        AccountBalance(
            account_id=account_b.id,
            balance=0,
            version=0,
        ),
    ])
    db.commit()

    with pytest.raises(InvalidTransfer):
        transfer_money(
            db=db,
            from_account_id=account_a.id,
            to_account_id=account_b.id,
            amount=1000,
            created_by=user["id"],
        )

def test_ledger_invariants_after_funding_and_transfer(
    db, make_user, system
):
    user_a = make_user()
    user_b = make_user()

    account_a = Account(owner_id=user_a["id"], currency="INR")
    account_b = Account(owner_id=user_b["id"], currency="INR")

    db.add_all([account_a, account_b])
    db.flush()

    db.add_all([
        AccountBalance(
            account_id=account_a.id,
            balance=0,
            version=0,
        ),
        AccountBalance(
            account_id=account_b.id,
            balance=0,
            version=0,
        ),
    ])
    db.commit()

    fund_account(
        db=db,
        to_account_id=account_a.id,
        amount=100000,
        created_by=user_a["id"],
    )

    transfer_money(
        db=db,
        from_account_id=account_a.id,
        to_account_id=account_b.id,
        amount=30000,
        created_by=user_a["id"],
    )

    check_ledger_invariants(db)

def test_transfer_rolls_back_on_database_error(db, make_user, system):
    user = make_user()

    account_a = Account(owner_id=user["id"], currency="INR")
    account_b = Account(owner_id=user["id"], currency="INR")

    db.add_all([account_a, account_b])
    db.flush()

    db.add_all([
        AccountBalance(account_id=account_a.id, balance=10000, version=0),
        AccountBalance(account_id=account_b.id, balance=0, version=0),
    ])
    db.commit()

    with patch.object(
        db,
        "commit",
        side_effect=RuntimeError("Simulated database failure"),
    ):
        with pytest.raises(RuntimeError):
            transfer_money(
                db=db,
                from_account_id=account_a.id,
                to_account_id=account_b.id,
                amount=5000,
                created_by=user["id"],
            )

    db.expire_all()

    assert db.get(AccountBalance, account_a.id).balance == 10000
    assert db.get(AccountBalance, account_b.id).balance == 0

    assert db.query(JournalEntry).count() == 0
    assert db.query(LedgerLine).count() == 0

def test_invariants_detect_balance_mismatch(db, make_user, system):
    user = make_user()

    account = Account(owner_id=user["id"], currency="INR")

    db.add(account)
    db.flush()

    balance = AccountBalance(
        account_id=account.id,
        balance=10000,
        version=0,
    )

    db.add(balance)
    db.commit()

    with pytest.raises(AssertionError, match="Account balance mismatches"):
        check_ledger_invariants(db)

def test_invariants_detect_unbalanced_entry(db, make_user, system):
    user = make_user()

    account = Account(owner_id=user["id"], currency="INR")

    db.add(account)
    db.flush()

    db.add(
        AccountBalance(
            account_id=account.id,
            balance=0,
            version=0,
        )
    )

    entry = JournalEntry(
        type="TRANSFER",
        description="Invalid test entry",
        created_by=user["id"],
    )

    db.add(entry)
    db.flush()

    db.add_all([
        LedgerLine(
            entry_id=entry.id,
            account_id=account.id,
            direction="DEBIT",
            amount=10000,
        ),
        LedgerLine(
            entry_id=entry.id,
            account_id=account.id,
            direction="CREDIT",
            amount=5000,
        ),
    ])

    db.commit()

    with pytest.raises(AssertionError, match="Unbalanced journal entries"):
        check_ledger_invariants(db)


def test_database_rejects_non_positive_ledger_amount(
    db, make_user, system
):
    user = make_user()

    account = Account(owner_id=user["id"], currency="INR")

    db.add(account)
    db.flush()

    entry = JournalEntry(
        type="TRANSFER",
        created_by=user["id"],
    )

    db.add(entry)
    db.flush()

    invalid_line = LedgerLine(
        entry_id=entry.id,
        account_id=account.id,
        direction="DEBIT",
        amount=-100,
    )

    db.add(invalid_line)

    with pytest.raises(OperationalError, match="chk_line_amount_positive"):
        db.commit()
        

    db.rollback()

def test_system_user_cannot_login(client, system):
    response = client.post(
        "/v1/auth/login",
        data={
            "username": "system@ledgercore.local",
            "password": "anything",
        },
    )

    assert response.status_code == 401


def test_multiple_sequential_transfers_preserve_invariants(
    db, make_user, system
):
    user1 = make_user()
    user2 = make_user()
    user3 = make_user()

    account1 = Account(owner_id=user1["id"], currency="INR")
    account2 = Account(owner_id=user2["id"], currency="INR")
    account3 = Account(owner_id=user3["id"], currency="INR")

    db.add_all([account1, account2, account3])
    db.flush()

    for account in [account1, account2, account3]:
        db.add(
            AccountBalance(
                account_id=account.id,
                balance=0,
                version=0,
            )
        )

    db.commit()

    fund_account(
        db=db,
        to_account_id=account1.id,
        amount=10000,
        created_by=user1["id"],
    )

    transfer_money(
        db=db,
        from_account_id=account1.id,
        to_account_id=account2.id,
        amount=3000,
        created_by=user1["id"],
    )

    transfer_money(
        db=db,
        from_account_id=account2.id,
        to_account_id=account3.id,
        amount=1000,
        created_by=user2["id"],
    )

    transfer_money(
        db=db,
        from_account_id=account1.id,
        to_account_id=account3.id,
        amount=2000,
        created_by=user1["id"],
    )

    check_ledger_invariants(db)

    db.refresh(account1)
    db.refresh(account2)
    db.refresh(account3)

    balance1 = db.get(AccountBalance, account1.id)
    balance2 = db.get(AccountBalance, account2.id)
    balance3 = db.get(AccountBalance, account3.id)

    assert balance1.balance == 5000
    assert balance2.balance == 2000
    assert balance3.balance == 3000




def test_concurrent_transfers_do_not_overdraw(db, make_user, system):
    user1 = make_user()
    user2 = make_user()
    user3 = make_user()

    source = Account(owner_id=user1["id"], currency="INR")
    destination1 = Account(owner_id=user2["id"], currency="INR")
    destination2 = Account(owner_id=user3["id"], currency="INR")

    db.add_all([source, destination1, destination2])
    db.flush()

    for account in [source, destination1, destination2]:
        db.add(
            AccountBalance(
                account_id=account.id,
                balance=0,
                version=0,
            )
        )

    db.commit()

    fund_account(
        db=db,
        to_account_id=source.id,
        amount=10000,
        created_by=user1["id"],
    )

    source_id = source.id
    destination1_id = destination1.id
    destination2_id = destination2.id
    user1_id = user1["id"]

    barrier = Barrier(2)

    def perform_transfer(destination_id):
        with SessionLocal() as session:
            barrier.wait()

            try:
                transfer_money(
                    db=session,
                    from_account_id=source_id,
                    to_account_id=destination_id,
                    amount=8000,
                    created_by=user1_id,
                )
                return "success"

            except InsufficientFunds:
                return "insufficient_funds"

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(
            executor.map(
                perform_transfer,
                [destination1_id, destination2_id],
            )
        )

    assert results.count("success") == 1
    assert results.count("insufficient_funds") == 1

    db.rollback()
    db.expire_all()

    source_balance = db.get(AccountBalance, source_id)

    assert source_balance.balance == 2000

    check_ledger_invariants(db)