from datetime import datetime

from database.db import get_db


def get_user_by_id(user_id):
    """Return profile fields for the user, or None if the user does not exist."""
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT name, email, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if row is None:
            return None

        created_at = row["created_at"] or ""
        try:
            member_since = datetime.strptime(
                created_at[:10], "%Y-%m-%d"
            ).strftime("%B %Y")
        except ValueError:
            member_since = created_at

        return {
            "name": row["name"],
            "email": row["email"],
            "member_since": member_since,
        }
    finally:
        conn.close()


def get_summary_stats(user_id):
    """Return total spent, transaction count, and top category for a user."""
    conn = get_db()
    try:
        totals = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) AS total_spent, "
            "COUNT(*) AS transaction_count "
            "FROM expenses WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        transaction_count = int(totals["transaction_count"])
        if transaction_count == 0:
            return {
                "total_spent": 0,
                "transaction_count": 0,
                "top_category": "—",
            }

        top_row = conn.execute(
            "SELECT category FROM expenses WHERE user_id = ? "
            "GROUP BY category "
            "ORDER BY SUM(amount) DESC, category ASC LIMIT 1",
            (user_id,),
        ).fetchone()
        return {
            "total_spent": round(float(totals["total_spent"]), 2),
            "transaction_count": transaction_count,
            "top_category": top_row["category"] if top_row else "—",
        }
    finally:
        conn.close()


def get_recent_transactions(user_id, limit=10):
    """Return the user's most recent expenses, newest first."""
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT date, description, category, amount FROM expenses "
            "WHERE user_id = ? "
            "ORDER BY date DESC, id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
        transactions = []
        for row in rows:
            raw_date = row["date"] or ""
            try:
                formatted_date = datetime.strptime(
                    raw_date, "%Y-%m-%d"
                ).strftime("%d %b %Y")
            except ValueError:
                formatted_date = raw_date
            transactions.append(
                {
                    "date": formatted_date,
                    "description": row["description"],
                    "category": row["category"],
                    "amount": row["amount"],
                }
            )
        return transactions
    finally:
        conn.close()


def get_category_breakdown(user_id):
    """Return per-category totals and integer shares summing to 100."""
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT category, SUM(amount) AS amount FROM expenses "
            "WHERE user_id = ? "
            "GROUP BY category "
            "ORDER BY amount DESC, category ASC",
            (user_id,),
        ).fetchall()
        if not rows:
            return []

        total = sum(float(row["amount"]) for row in rows)
        breakdown = []
        for row in rows:
            amount = float(row["amount"])
            pct = int(round((amount / total) * 100)) if total else 0
            breakdown.append(
                {
                    "name": row["category"],
                    "amount": round(amount, 2),
                    "pct": pct,
                }
            )

        remainder = 100 - sum(item["pct"] for item in breakdown)
        if remainder:
            breakdown[0]["pct"] += remainder
        return breakdown
    finally:
        conn.close()
