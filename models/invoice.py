import pandas as pd

from models.utils import load_table, save_table

INVOICE_COLUMNS = [
    "transaction_id",
    "card_id",
    "amount",
    "amount_paid",
    "transaction_type",
    "fraud_flag",
]


def _invoices() -> pd.DataFrame:
    return load_table("invoices", INVOICE_COLUMNS)


def _matching(value: object, column: pd.Series) -> pd.Series:
    return column.astype(str).eq(str(value))


def get_invoice(
    transaction_id: str,
    card_id: str = None,
    amount: float = None,
    amount_paid: float = None,
    transaction_type: str = None,
    fraud_flag: bool = None,
):
    invoices = _invoices()
    matches = invoices.loc[_matching(transaction_id, invoices["transaction_id"])]
    return matches.iloc[0] if not matches.empty else None


def get_all_invoices():
    return _invoices()


def get_invoices(card_id: str):
    return get_invoice_by_card(card_id)


def setup_invoice(
    transaction_id: str,
    card_id: str,
    amount: float,
    amount_paid: float,
    transaction_type: str,
    fraud_flag: bool,
):
    invoices = _invoices()
    if bool(_matching(transaction_id, invoices["transaction_id"]).any()):
        raise ValueError(f"Invoice with transaction id {transaction_id} already exists.")
    row = pd.DataFrame([{
        "transaction_id": transaction_id,
        "card_id": card_id,
        "amount": amount,
        "amount_paid": amount_paid,
        "transaction_type": transaction_type,
        "fraud_flag": fraud_flag,
    }], columns=INVOICE_COLUMNS)
    save_table(pd.concat([invoices, row], ignore_index=True), "invoices")
    return get_invoice(transaction_id)


def update_invoice(
    transaction_id: str,
    card_id: str,
    amount: float,
    amount_paid: float,
    transaction_type: str,
    fraud_flag: bool,
):
    invoices = _invoices()
    mask = _matching(transaction_id, invoices["transaction_id"])
    invoices.loc[mask, ["card_id", "amount", "amount_paid", "transaction_type", "fraud_flag"]] = [
        card_id,
        amount,
        amount_paid,
        transaction_type,
        fraud_flag,
    ]
    save_table(invoices, "invoices")
    return get_invoice(transaction_id)


def delete_invoice(transaction_id: str):
    invoices = _invoices()
    invoices = invoices.loc[~_matching(transaction_id, invoices["transaction_id"])]
    save_table(invoices, "invoices")
    return True


def get_invoice_by_card(card_id: str):
    invoices = _invoices()
    matches = invoices.loc[_matching(card_id, invoices["card_id"])]
    return matches if not matches.empty else None


def get_invoice_by_type(transaction_type: str):
    invoices = _invoices()
    matches = invoices.loc[invoices["transaction_type"].eq(transaction_type)]
    return matches if not matches.empty else None


def get_invoice_by_card_and_type(card_id: str, transaction_type: str):
    invoices = _invoices()
    mask = _matching(card_id, invoices["card_id"]) & invoices["transaction_type"].eq(transaction_type)
    matches = invoices.loc[mask]
    return matches if not matches.empty else None
