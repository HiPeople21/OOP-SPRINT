import pandas as pd

from models.utils import load_table, save_table

USER_COLUMNS = ["username", "password", "role"]


def _users() -> pd.DataFrame:
    return load_table("users", USER_COLUMNS)


def _matching(value: object, column: pd.Series) -> pd.Series:
    return column.astype(str).eq(str(value))


def get_User(username: str, password: str, CityDirector: str = None):
    users = _users()
    mask = _matching(username, users["username"]) & _matching(password, users["password"])
    matches = users.loc[mask]
    return matches.iloc[0] if not matches.empty else None


def get_User_by_role(role: str):
    users = _users()
    matches = users.loc[users["role"].eq(role)]
    return matches if not matches.empty else None


def new_user(username: str, password: str, role: str):
    users = _users()
    row = pd.DataFrame([{
        "username": username,
        "password": password,
        "role": role,
    }], columns=USER_COLUMNS)
    save_table(pd.concat([users, row], ignore_index=True), "users")
    return get_User(username, password, role)


def update_user(username: str, password: str, role: str):
    users = _users()
    mask = _matching(username, users["username"])
    users.loc[mask, ["password", "role"]] = [password, role]
    save_table(users, "users")
    return get_User(username, password, role)


def delete_user(username: str):
    users = _users()
    users = users.loc[~_matching(username, users["username"])]
    save_table(users, "users")
    return True
def get_users():
    users = _users()
    return users if not users.empty else None

def get_user_by_username(username: str):
    users = _users()
    matches = users.loc[_matching(username, users["username"])]
    return matches.iloc[0] if not matches.empty else None

