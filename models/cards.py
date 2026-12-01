import pandas as pd
import math
from sqlite3 import OperationalError

from models.utils import get_conn, load_table, save_table

CARD_COLUMNS = ["card_id", "customer_id", "card_type", "balance"]


def _cards() -> pd.DataFrame:
    try:
        cards = load_table("cards", CARD_COLUMNS)
    except OperationalError:
        # Older databases may not have the balance column yet.
        cards = load_table("cards", CARD_COLUMNS[:3])
    if "balance" not in cards.columns:
        cards["balance"] = 0.0
    return cards[CARD_COLUMNS]


def _matching(value: object, column: pd.Series) -> pd.Series:
    return column.astype(str).eq(str(value))


def get_card(card_id: str, customer_id: str = None, card_type: str = None):
    cards = _cards()
    matches = cards.loc[_matching(card_id, cards["card_id"])]
    return matches.iloc[0] if not matches.empty else None


def get_all_cards():
    return _cards()


def get_cards(customer_id: str):
    cards = _cards()
    matches = cards.loc[_matching(customer_id, cards["customer_id"])]
    return matches if not matches.empty else None


def setup_card(card_id: str, customer_id: str, card_type: str, balance: float = 0.0):
    cards = _cards()
    if bool(_matching(card_id, cards["card_id"]).any()):
        raise ValueError(f"Card with id {card_id} already exists.")
    if balance < 0:
        raise ValueError("Card balance cannot be negative.")
    row = pd.DataFrame([{
        "card_id": card_id,
        "customer_id": customer_id,
        "card_type": card_type,
        "balance": balance,
    }], columns=CARD_COLUMNS)
    save_table(pd.concat([cards, row], ignore_index=True), "cards")
    return get_card(card_id, customer_id, card_type)


def update_card(card_id: str, customer_id: str, card_type: str, balance: float = None):
    cards = _cards()
    mask = _matching(card_id, cards["card_id"])
    if balance is not None and balance < 0:
        raise ValueError("Card balance cannot be negative.")
    cards.loc[mask, ["customer_id", "card_type"]] = [customer_id, card_type]
    if balance is not None:
        cards.loc[mask, "balance"] = balance
    save_table(cards, "cards")
    return get_card(card_id, customer_id, card_type)


def deposit_to_card(card_id: str, amount: float):
    if amount <= 0:
        raise ValueError("Deposit amount must be greater than zero.")
    cards = _cards()
    mask = _matching(card_id, cards["card_id"])
    if not bool(mask.any()):
        return None
    cards.loc[mask, "balance"] = pd.to_numeric(cards.loc[mask, "balance"]) + amount
    save_table(cards, "cards")
    return get_card(card_id)


def withdraw_from_card(card_id: str, amount: float):
    if amount <= 0:
        raise ValueError("Withdrawal amount must be greater than zero.")
    cards = _cards()
    mask = _matching(card_id, cards["card_id"])
    if not bool(mask.any()):
        return None
    balance = pd.to_numeric(cards.loc[mask, "balance"])
    if bool((balance < amount).any()):
        raise ValueError("Insufficient balance.")
    cards.loc[mask, "balance"] = balance - amount
    save_table(cards, "cards")
    return get_card(card_id)


def transfer(from_card_id: str, to_card_id: str, amount: float, transfer_id: str):
    """Atomically transfer funds between cards and record the transfer."""
    if not math.isfinite(amount) or amount <= 0:
        raise ValueError("Transfer amount must be a positive finite number.")
    if str(from_card_id) == str(to_card_id):
        raise ValueError("Source and destination cards must differ.")

    conn = get_conn()
    try:
        # Acquire the write lock before checking balances, preventing a concurrent
        # transfer from spending the same funds based on a stale read.
        conn.execute("BEGIN IMMEDIATE")

        cards_exist = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='cards'"
        ).fetchone()
        if not cards_exist:
            raise ValueError("Cards table does not exist.")

        columns = {row[1] for row in conn.execute("PRAGMA table_info(cards)")}
        if "balance" not in columns:
            conn.execute("ALTER TABLE cards ADD COLUMN balance REAL NOT NULL DEFAULT 0")

        conn.execute(
            """CREATE TABLE IF NOT EXISTS transfers (
                   transfer_id TEXT PRIMARY KEY,
                   from_card_id TEXT NOT NULL,
                   to_card_id TEXT NOT NULL,
                   amount REAL NOT NULL CHECK (amount > 0),
                   created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
               )"""
        )

        debit = conn.execute(
            """UPDATE cards SET balance = CAST(balance AS REAL) - ?
               WHERE card_id = ? AND CAST(balance AS REAL) >= ?""",
            (amount, from_card_id, amount),
        )
        if debit.rowcount != 1:
            raise ValueError("Source card not found or has insufficient funds.")

        credit = conn.execute(
            """UPDATE cards SET balance = CAST(balance AS REAL) + ?
               WHERE card_id = ?""",
            (amount, to_card_id),
        )
        if credit.rowcount != 1:
            raise ValueError("Destination card not found.")

        conn.execute(
            """INSERT INTO transfers (transfer_id, from_card_id, to_card_id, amount)
               VALUES (?, ?, ?, ?)""",
            (transfer_id, from_card_id, to_card_id, amount),
        )
        conn.commit()
        return {
            "transfer_id": transfer_id,
            "from_card_id": from_card_id,
            "to_card_id": to_card_id,
            "amount": amount,
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def delete_card(card_id: str):
    cards = _cards()
    cards = cards.loc[~_matching(card_id, cards["card_id"])]
    save_table(cards, "cards")
    return True


def get_card_by_customer(customer_id: str):
    return get_cards(customer_id)


def get_card_by_type(card_type: str):
    cards = _cards()
    matches = cards.loc[cards["card_type"].eq(card_type)]
    return matches if not matches.empty else None


def get_card_by_customer_and_type(customer_id: str, card_type: str):
    cards = _cards()
    mask = _matching(customer_id, cards["customer_id"]) & cards["card_type"].eq(card_type)
    matches = cards.loc[mask]
    return matches if not matches.empty else None
def delete_card_by_customer(customer_id: str):
    cards = _cards()
    cards = cards.loc[~_matching(customer_id, cards["customer_id"])]
    save_table(cards, "cards")
    return True 

def delete_card_by_type(card_type: str):
    cards = _cards()
    cards = cards.loc[~cards["card_type"].eq(card_type)]
    save_table(cards, "cards")
    return True

def get_balance_by_card(card_id: str):
    cards = _cards()
    matches = cards.loc[_matching(card_id, cards["card_id"])]
    if not matches.empty:
        return matches.iloc[0]["balance"]
    return None
