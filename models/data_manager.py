from pathlib import Path
from sqlite3 import OperationalError

import pandas as pd

from .customer import (
    COLUMNS as CUSTOMERS_COLUMNS,
    ID_COL as CUSTOMER_ID_COL,
    add_customer as add_customer_row,
    get_customer_by_id as filter_customer_by_id,
    load_customers,
    save_customers,
)
from .utils import (
    DB_PATH,
    append_row,
    delete_row_by_id,
    filter_rows,
    load_table,
    match_id,
    next_id,
    save_table,
    update_row_by_id,
)

CARDS_TABLE = "cards"
CARD_ID_COL = "card_id"
CARDS_COLUMNS = ["card_id", "customer_id", "card_type", "balance"]

INVOICES_TABLE = "invoices"
INVOICE_ID_COL = "transaction_id"
INVOICES_COLUMNS = [
    "transaction_id",
    "card_id",
    "amount",
    "amount_paid",
    "transaction_type",
    "fraud_flag",
]

USERS_TABLE = "users"
USER_ID_COL = "username"
USERS_COLUMNS = ["username", "password", "role"]


def _resolve_new_id(
    df: pd.DataFrame,
    id_col: str,
    record_id: int | str | None,
    label: str,
) -> int | str:
    if record_id is None:
        return next_id(df, id_col)
    if bool(match_id(df, id_col, record_id).any()):
        raise ValueError(f"{label} with {id_col}={record_id!r} already exists.")
    return record_id


class DataManager:
    """Central DataFrame-backed model layer for querying, updating, and saving all tables."""

    def __init__(self, db_path: Path | str = DB_PATH, auto_save: bool = False) -> None:
        self.db_path = db_path
        self.auto_save = auto_save
        self.customers: pd.DataFrame = pd.DataFrame(columns=CUSTOMERS_COLUMNS)
        self.cards: pd.DataFrame = pd.DataFrame(columns=CARDS_COLUMNS)
        self.invoices: pd.DataFrame = pd.DataFrame(columns=INVOICES_COLUMNS)
        self.users: pd.DataFrame = pd.DataFrame(columns=USERS_COLUMNS)
        self.load()

    def load(self) -> None:
        """Load all model tables from SQLite into in-memory DataFrames."""
        self.customers = load_customers(path=self.db_path)
        try:
            self.cards = load_table(CARDS_TABLE, CARDS_COLUMNS, path=self.db_path)
        except OperationalError:
            self.cards = load_table(CARDS_TABLE, CARDS_COLUMNS[:3], path=self.db_path)
        if "balance" not in self.cards.columns:
            self.cards["balance"] = 0.0
        self.cards = self.cards[CARDS_COLUMNS]
        self.invoices = load_table(INVOICES_TABLE, INVOICES_COLUMNS, path=self.db_path)
        self.users = load_table(USERS_TABLE, USERS_COLUMNS, path=self.db_path)

    def save(self) -> bool:
        """Persist all in-memory DataFrames back to SQLite."""
        save_customers(self.customers, path=self.db_path)
        save_table(self.cards, CARDS_TABLE, path=self.db_path)
        save_table(self.invoices, INVOICES_TABLE, path=self.db_path)
        save_table(self.users, USERS_TABLE, path=self.db_path)
        return True

    def _maybe_save(self) -> None:
        if self.auto_save:
            self.save()

    # ------------------------------------------------------------------
    # Customers (customer_id cannot be changed once set)
    # ------------------------------------------------------------------

    def get_customers(
        self,
        city: str | None = None,
        user_id: int | str | None = None,
        email: str | None = None,
    ) -> pd.DataFrame:
        """Return customers matching optional filter criteria."""
        return filter_rows(self.customers, city=city, user_id=user_id, email=email)

    def get_customer_by_id(self, customer_id: int | str) -> pd.DataFrame:
        """Return the customer row(s) matching customer_id."""
        return filter_customer_by_id(self.customers, customer_id)  # type: ignore[arg-type]

    def get_customer_by_card(self, card_id: int | str) -> pd.DataFrame:
        """Return the customer owning card_id."""
        cards = self.get_card_by_id(card_id)
        if cards.empty:
            return pd.DataFrame(columns=CUSTOMERS_COLUMNS)
        return self.get_customer_by_id(cards.iloc[0]["customer_id"])

    def add_customer(
        self,
        name: str,
        surname: str,
        city: str,
        email: str,
        phone: str,
        password: str,
        customer_id: int | None = None,
        user_id: int | None = None,
    ) -> pd.Series:
        """Add a customer row and return the created row."""
        self.customers = add_customer_row(
            self.customers,
            name=name,
            surname=surname,
            city=city,
            email=email,
            phone=phone,
            password=password,
            customer_id=customer_id,
            user_id=user_id,
        )
        self._maybe_save()
        return self.customers.iloc[-1]

    def update_customer(
        self,
        customer_id: int | str,
        name: str | None = None,
        surname: str | None = None,
        city: str | None = None,
        email: str | None = None,
        phone: str | None = None,
        password: str | None = None,
        user_id: int | None = None,
    ) -> bool:
        """Update mutable fields for customer_id (customer_id itself cannot change)."""
        self.customers, found = update_row_by_id(
            self.customers,
            CUSTOMER_ID_COL,
            customer_id,
            {
                "user_id": user_id,
                "name": name,
                "surname": surname,
                "city": city,
                "email": email,
                "phone": phone,
                "password": password,
            },
        )
        if found:
            self._maybe_save()
        return found

    def delete_customer(self, customer_id: int | str) -> bool:
        """Delete customer rows matching customer_id."""
        self.customers, deleted = delete_row_by_id(self.customers, CUSTOMER_ID_COL, customer_id)
        if deleted:
            self._maybe_save()
        return deleted

    # ------------------------------------------------------------------
    # Cards (card_id and customer_id cannot be changed once set)
    # ------------------------------------------------------------------

    def get_cards(
        self,
        customer_id: int | str | None = None,
        card_type: str | None = None,
    ) -> pd.DataFrame:
        """Return cards matching optional customer_id and/or card_type."""
        return filter_rows(self.cards, customer_id=customer_id, card_type=card_type)

    def get_card_by_id(self, card_id: int | str) -> pd.DataFrame:
        """Return the card row(s) matching card_id."""
        return self.cards[match_id(self.cards, CARD_ID_COL, card_id)].reset_index(drop=True)

    def add_card(
        self,
        customer_id: int | str,
        card_type: str,
        card_id: int | str | None = None,
        balance: float = 0.0,
    ) -> pd.Series:
        """Add a card row and return the created row."""
        resolved_id = _resolve_new_id(self.cards, CARD_ID_COL, card_id, "Card")
        self.cards = append_row(
            self.cards,
            CARDS_COLUMNS,
            [resolved_id, customer_id, card_type, float(round(balance, 2))],
        )
        self._maybe_save()
        return self.cards.iloc[-1]

    def update_card(
        self,
        card_id: int | str,
        card_type: str | None = None,
    ) -> bool:
        """Update card_type for card_id (card_id and customer_id cannot change)."""
        self.cards, found = update_row_by_id(
            self.cards,
            CARD_ID_COL,
            card_id,
            {"card_type": card_type},
        )
        if found:
            self._maybe_save()
        return found

    def delete_card(self, card_id: int | str) -> bool:
        """Delete card rows matching card_id."""
        self.cards, deleted = delete_row_by_id(self.cards, CARD_ID_COL, card_id)
        if deleted:
            self._maybe_save()
        return deleted

    # ------------------------------------------------------------------
    # Invoices (transaction_id cannot be changed once set)
    # ------------------------------------------------------------------

    def get_invoices(
        self,
        card_id: int | str | None = None,
        transaction_type: str | None = None,
        fraud_flag: bool | None = None,
    ) -> pd.DataFrame:
        """Return invoices matching optional card_id, transaction_type, and/or fraud_flag."""
        return filter_rows(
            self.invoices,
            card_id=card_id,
            transaction_type=transaction_type,
            fraud_flag=fraud_flag,
        )

    def get_invoice_by_id(self, transaction_id: int | str) -> pd.DataFrame:
        """Return the invoice row(s) matching transaction_id."""
        return self.invoices[match_id(self.invoices, INVOICE_ID_COL, transaction_id)].reset_index(drop=True)

    def get_invoices_by_customer(self, customer_id: int | str) -> pd.DataFrame:
        """Return all invoices for cards owned by customer_id."""
        customer_cards = self.get_cards(customer_id=customer_id)
        if customer_cards.empty:
            return pd.DataFrame(columns=INVOICES_COLUMNS)
        card_ids = customer_cards["card_id"].tolist()
        candidates: set[object] = set(card_ids) | {str(cid) for cid in card_ids}
        candidates |= {int(cid) for cid in card_ids if isinstance(cid, str) and cid.isdigit()}
        return self.invoices[self.invoices["card_id"].isin(candidates)].reset_index(drop=True)

    def add_invoice(
        self,
        card_id: int | str,
        amount: float,
        amount_paid: float,
        transaction_type: str,
        fraud_flag: bool = False,
        transaction_id: int | str | None = None,
    ) -> pd.Series:
        """Add an invoice row and return the created row."""
        resolved_id = _resolve_new_id(self.invoices, INVOICE_ID_COL, transaction_id, "Invoice")
        self.invoices = append_row(
            self.invoices,
            INVOICES_COLUMNS,
            [resolved_id, card_id, amount, amount_paid, transaction_type, fraud_flag],
        )
        self._maybe_save()
        return self.invoices.iloc[-1]

    def update_invoice(
        self,
        transaction_id: int | str,
        card_id: int | str | None = None,
        amount: float | None = None,
        amount_paid: float | None = None,
        transaction_type: str | None = None,
        fraud_flag: bool | None = None,
    ) -> bool:
        """Update mutable fields for transaction_id (transaction_id cannot change)."""
        self.invoices, found = update_row_by_id(
            self.invoices,
            INVOICE_ID_COL,
            transaction_id,
            {
                "card_id": card_id,
                "amount": amount,
                "amount_paid": amount_paid,
                "transaction_type": transaction_type,
                "fraud_flag": fraud_flag,
            },
        )
        if found:
            self._maybe_save()
        return found

    def delete_invoice(self, transaction_id: int | str) -> bool:
        """Delete invoice rows matching transaction_id."""
        self.invoices, deleted = delete_row_by_id(self.invoices, INVOICE_ID_COL, transaction_id)
        if deleted:
            self._maybe_save()
        return deleted

    # ------------------------------------------------------------------
    # Users (username cannot be changed once set)
    # ------------------------------------------------------------------

    def get_users(self, role: str | None = None) -> pd.DataFrame:
        """Return users, optionally filtered by role."""
        return filter_rows(self.users, role=role)

    def get_user(self, username: str) -> pd.DataFrame:
        """Return the user row(s) matching username."""
        return self.users[match_id(self.users, USER_ID_COL, username)].reset_index(drop=True)

    def authenticate_user(self, username: str, password: str) -> pd.DataFrame:
        """Return the matching user row if username and password match."""
        return filter_rows(self.users, username=username, password=password)

    def add_user(self, username: str, password: str, role: str) -> pd.Series:
        """Add a user row and return the created row."""
        _resolve_new_id(self.users, USER_ID_COL, username, "User")
        self.users = append_row(self.users, USERS_COLUMNS, [username, password, role])
        self._maybe_save()
        return self.users.iloc[-1]

    def update_user(
        self,
        username: str,
        password: str | None = None,
        role: str | None = None,
    ) -> bool:
        """Update password and/or role for username (username cannot change)."""
        self.users, found = update_row_by_id(
            self.users,
            USER_ID_COL,
            username,
            {"password": password, "role": role},
        )
        if found:
            self._maybe_save()
        return found

    def delete_user(self, username: str) -> bool:
        """Delete user rows matching username."""
        self.users, deleted = delete_row_by_id(self.users, USER_ID_COL, username)
        if deleted:
            self._maybe_save()
        return deleted
