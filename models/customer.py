from pathlib import Path

import pandas as pd

from .utils import (
    DB_PATH,
    assign_row_values,
    load_table,
    match_id,
    next_id,
    save_table,
)

TABLE_NAME = "customers"
ID_COL = "customer_id"
COLUMNS = ["customer_id", "user_id", "name", "surname", "city", "email", "phone", "password"]


def load_customers(path: Path | str = DB_PATH) -> pd.DataFrame:
    """Load the customers table into a DataFrame."""
    return load_table(TABLE_NAME, COLUMNS, path=path)


def save_customers(df: pd.DataFrame, path: Path | str = DB_PATH) -> bool:
    """Save the customers DataFrame to the database."""
    return save_table(df, TABLE_NAME, path=path)


def get_customer_by_id(df: pd.DataFrame, customer_id: int) -> pd.DataFrame:
    """Return rows from df matching customer_id."""
    return df[match_id(df, ID_COL, customer_id)].reset_index(drop=True)


def add_customer(
    df: pd.DataFrame,
    name: str,
    surname: str,
    city: str,
    email: str,
    phone: str,
    password: str,
    customer_id: int | None = None,
    user_id: int | None = None,
) -> pd.DataFrame:
    """Return a new DataFrame with a customer row appended."""
    if customer_id is None:
        customer_id = next_id(df, ID_COL)
    elif bool(match_id(df, ID_COL, customer_id).any()):
        raise ValueError(f"Customer with id {customer_id} already exists.")

    new_row = pd.DataFrame(
        data=[[customer_id, user_id, name, surname, city, email, phone, password]],
        columns=COLUMNS,
    )
    if df.empty:
        return new_row
    return pd.concat([df, new_row], ignore_index=True)


def update_customer_by_id(
    df: pd.DataFrame,
    customer_id: int,
    name: str | None = None,
    surname: str | None = None,
    city: str | None = None,
    email: str | None = None,
    phone: str | None = None,
    password: str | None = None,
    user_id: int | None = None,
) -> pd.DataFrame:
    """Return a copy of df with non-None fields updated for customer_id."""
    mask = match_id(df, ID_COL, customer_id)
    if not bool(mask.any()):
        return df.copy()

    updates = {
        col: val
        for col, val in {
            "user_id": user_id,
            "name": name,
            "surname": surname,
            "city": city,
            "email": email,
            "phone": phone,
            "password": password,
        }.items()
        if val is not None
    }
    if not updates:
        return df.copy()

    return assign_row_values(df, mask, updates)


def delete_customer(df: pd.DataFrame, customer_id: int) -> pd.DataFrame:
    """Return a copy of df with rows matching customer_id removed."""
    return df[~match_id(df, ID_COL, customer_id)].reset_index(drop=True)


if __name__ == "__main__":
    customers = load_customers()
    print(customers)
    save_customers(pd.DataFrame(data=[], columns=COLUMNS))
    print(load_customers())
