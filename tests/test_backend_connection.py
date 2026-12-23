import sys
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from database import db as database
from database import queries


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "test_spendly.db"
    monkeypatch.setattr(database, "DB_PATH", db_path)
    database.init_db()
    database.seed_db()

    import app as app_module

    app_module.app.config.update(TESTING=True)
    with app_module.app.test_client() as test_client:
        yield test_client


def get_seed_user_id():
    return database.get_user_by_email("demo@spendly.com")["id"]


def create_empty_user():
    return database.create_user(
        "Empty User",
        "empty@example.com",
        "not-a-real-password-hash",
    )


def test_get_user_by_id_returns_user(client):
    user_id = get_seed_user_id()
    user = queries.get_user_by_id(user_id)
    row = database.get_user_by_email("demo@spendly.com")
    expected_member_since = datetime.strptime(
        row["created_at"][:10], "%Y-%m-%d"
    ).strftime("%B %Y")

    assert user == {
        "name": "Demo User",
        "email": "demo@spendly.com",
        "member_since": expected_member_since,
    }


def test_get_user_by_id_missing_returns_none(client):
    assert queries.get_user_by_id(999999) is None


def test_get_summary_stats_with_expenses(client):
    user_id = get_seed_user_id()
    assert queries.get_summary_stats(user_id) == {
        "total_spent": 6246.5,
        "transaction_count": 8,
        "top_category": "Bills",
    }


def test_get_summary_stats_with_no_expenses(client):
    user_id = create_empty_user()
    assert queries.get_summary_stats(user_id) == {
        "total_spent": 0,
        "transaction_count": 0,
        "top_category": "—",
    }


def test_get_recent_transactions_ordered_newest_first(client):
    user_id = get_seed_user_id()
    transactions = queries.get_recent_transactions(user_id)

    assert len(transactions) == 8
    for transaction in transactions:
        assert set(transaction.keys()) == {
            "date",
            "description",
            "category",
            "amount",
        }

    parsed_dates = [
        datetime.strptime(transaction["date"], "%d %b %Y")
        for transaction in transactions
    ]
    assert parsed_dates == sorted(parsed_dates, reverse=True)
    assert transactions[0]["description"] == "Dinner with friends"
    assert transactions[-1]["description"] == "Groceries and snacks"


def test_get_recent_transactions_respects_limit(client):
    user_id = get_seed_user_id()
    assert len(queries.get_recent_transactions(user_id, limit=3)) == 3


def test_get_recent_transactions_with_no_expenses(client):
    user_id = create_empty_user()
    assert queries.get_recent_transactions(user_id) == []


def test_get_category_breakdown_ordered_with_pct_summing_to_100(client):
    user_id = get_seed_user_id()
    breakdown = queries.get_category_breakdown(user_id)

    assert len(breakdown) == 7
    amounts = [item["amount"] for item in breakdown]
    assert amounts == sorted(amounts, reverse=True)
    assert all(isinstance(item["pct"], int) for item in breakdown)
    assert sum(item["pct"] for item in breakdown) == 100
    assert breakdown[0] == {"name": "Bills", "amount": 2400.0, "pct": 38}
    assert {item["name"] for item in breakdown} == {
        "Food",
        "Transport",
        "Bills",
        "Health",
        "Entertainment",
        "Shopping",
        "Other",
    }


def test_get_category_breakdown_adjusts_rounding_remainder(client):
    user_id = create_empty_user()
    conn = database.get_db()
    try:
        for day in (1, 2, 3):
            conn.execute(
                "INSERT INTO expenses (user_id, amount, category, date, description) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    user_id,
                    10.0,
                    f"Category {day}",
                    f"2026-12-0{day}",
                    "Test expense",
                ),
            )
        conn.commit()
    finally:
        conn.close()

    breakdown = queries.get_category_breakdown(user_id)
    assert [item["pct"] for item in breakdown] == [34, 33, 33]
    assert sum(item["pct"] for item in breakdown) == 100


def test_get_category_breakdown_with_no_expenses(client):
    user_id = create_empty_user()
    assert queries.get_category_breakdown(user_id) == []


def test_profile_unauthenticated_redirects_to_login(client):
    response = client.get("/profile")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_profile_authenticated_seed_user(client):
    user = database.get_user_by_email("demo@spendly.com")
    with client.session_transaction() as session:
        session["user_id"] = user["id"]
        session["user_name"] = user["name"]

    response = client.get("/profile")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Demo User" in html
    assert "demo@spendly.com" in html
    assert "₹" in html
    assert "6,246.50" in html
    assert "Bills" in html
    assert "Dinner with friends" in html
    assert "Groceries and snacks" in html
    assert html.index("Dinner with friends") < html.index("Groceries and snacks")
    for category in (
        "Food",
        "Transport",
        "Bills",
        "Health",
        "Entertainment",
        "Shopping",
        "Other",
    ):
        assert category in html


def test_profile_new_user_with_no_expenses(client):
    user_id = create_empty_user()
    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["user_name"] = "Empty User"

    response = client.get("/profile")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Empty User" in html
    assert "₹0.00" in html
    assert "No transactions yet." in html
    assert "No spending categories yet." in html


def test_profile_stale_session_redirects_to_login(client):
    with client.session_transaction() as session:
        session["user_id"] = 999999
        session["user_name"] = "Deleted User"

    response = client.get("/profile")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")

    with client.session_transaction() as session:
        assert "user_id" not in session
