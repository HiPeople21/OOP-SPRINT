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


def match_id(df: pd.DataFrame, id_col: str, record_id: int | str) -> pd.Series:
    """Return a boolean mask matching record_id across int and str representations."""
    candidates: list[int | str] = [record_id, str(record_id)]
    if isinstance(record_id, str) and record_id.isdigit():
        candidates.append(int(record_id))
    return df[id_col].isin(candidates)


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


def append_row(df: pd.DataFrame, columns: list[str], row: list[object]) -> pd.DataFrame:
    """Return a DataFrame with one row appended, avoiding empty-concat dtype issues."""
    new_row = pd.DataFrame(data=[row], columns=columns)
    if df.empty:
        return new_row
    return pd.concat([df, new_row], ignore_index=True)


def filter_rows(df: pd.DataFrame, **criteria: object) -> pd.DataFrame:
    """Filter rows by non-None column values, matching ID columns across int/str."""
    result = df
    for col, val in criteria.items():
        if val is None:
            continue
        if col.endswith("_id"):
            result = result[match_id(result, col, val)]  # type: ignore[arg-type]
        else:
            result = result[result[col] == val]
    return result.reset_index(drop=True)


def update_row_by_id(
    df: pd.DataFrame,
    id_col: str,
    record_id: int | str,
    updates: dict[str, object],
) -> tuple[pd.DataFrame, bool]:
    """Update non-None fields for rows matching record_id and return (df, found)."""
    mask = match_id(df, id_col, record_id)
    if not bool(mask.any()):
        return df.copy(), False
    clean_updates = {col: val for col, val in updates.items() if val is not None}
    if not clean_updates:
        return df.copy(), True
    return assign_row_values(df, mask, clean_updates), True


def delete_row_by_id(
    df: pd.DataFrame,
    id_col: str,
    record_id: int | str,
) -> tuple[pd.DataFrame, bool]:
    """Remove rows matching record_id and return (df, deleted)."""
    mask = match_id(df, id_col, record_id)
    deleted = bool(mask.any())
    if not deleted:
        return df.copy(), False
    return df[~mask].reset_index(drop=True), True