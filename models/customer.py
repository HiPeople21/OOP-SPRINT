from pathlib import Path

import pandas as pd

from .utils import (
    DB_PATH,
    append_row,
    delete_row_by_id,
    load_table,
    match_id,
    next_id,
    save_table,
    update_row_by_id,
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

    return append_row(
        df,
        COLUMNS,
        [customer_id, user_id, name, surname, city, email, phone, password],
    )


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
    updated_df, _ = update_row_by_id(
        df,
        ID_COL,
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
    return updated_df


def delete_customer(df: pd.DataFrame, customer_id: int) -> pd.DataFrame:
    """Return a copy of df with rows matching customer_id removed."""
    remaining_df, _ = delete_row_by_id(df, ID_COL, customer_id)
    return remaining_df


if __name__ == "__main__":
    customers = load_customers()
    print(customers)
    save_customers(pd.DataFrame(data=[], columns=COLUMNS))
    print(load_customers())
