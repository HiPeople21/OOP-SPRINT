from pathlib import Path
from sqlite3 import Connection, connect

import pandas as pd

DB_NAME = "database.db"

DB_PATH = Path(__file__).parent / DB_NAME


def get_conn(path: Path | str = DB_PATH) -> Connection:
    """Open a SQLite connection to the given database path."""
    return connect(path)


def load_table(table_name: str, columns: list[str], path: Path | str = DB_PATH) -> pd.DataFrame:
    """Load all rows for the given columns from a SQLite table into a DataFrame."""
    conn = get_conn(path)
    try:
        exists = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
            (table_name,),
        ).fetchone()
        if not exists:
            return pd.DataFrame(columns=columns)
        return pd.read_sql(f"SELECT {', '.join(columns)} FROM {table_name}", con=conn)
    finally:
        conn.close()


def save_table(df: pd.DataFrame, table_name: str, path: Path | str = DB_PATH) -> bool:
    """Persist a DataFrame to a SQLite table, replacing its contents."""
    conn = get_conn(path)
    try:
        df.to_sql(name=table_name, con=conn, if_exists="replace", index=False)
    finally:
        conn.close()
    return True


def match_id(df: pd.DataFrame, id_col: str, record_id: int) -> pd.Series:
    """Return a boolean mask matching record_id whether stored as int or str."""
    return df[id_col].isin([record_id, str(record_id)])


def next_id(df: pd.DataFrame, id_col: str) -> int:
    """Return the next integer ID (1 if empty or non-numeric)."""
    if df.empty:
        return 1
    numeric_ids = pd.to_numeric(df[id_col], errors="coerce").dropna()
    if numeric_ids.empty:
        return 1
    return int(numeric_ids.max()) + 1


def assign_row_values(df: pd.DataFrame, mask: pd.Series, updates: dict[str, object]) -> pd.DataFrame:
    """Assign column values on rows matching mask, handling pandas nullable/string dtypes."""
    result = df.copy()
    for col, val in updates.items():
        if pd.api.types.is_string_dtype(result[col].dtype):
            val = str(val)
        try:
            result.loc[mask, col] = val
        except TypeError:
            result[col] = result[col].astype(object)
            result.loc[mask, col] = val
    return result