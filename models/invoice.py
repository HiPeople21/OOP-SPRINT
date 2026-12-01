from models.utils import get_conn
def get_invoice(
        transaction_id: str,
        card_id: str,
        amount: float,
        amount_paid: float,
        transaction_type: str,
        fraud_flag: bool):
    # transaction id cannot change
    conn = get_conn()
    invoice = pd.read_sql("SELECT * FROM invoices WHERE transaction_id = %s", conn, params=(transaction_id,))
    return invoice.iloc[0] if not invoice.empty else None


def get_invoices(card_id: str):
    conn = get_conn()
    invoices = pd.read_sql("SELECT * FROM invoices WHERE card_id = %s", conn, params=(card_id,))
    return invoices if not invoices.empty else None

def setup_invoice(
        transaction_id: str,
        card_id: str,
        amount: float,
        amount_paid: float,
        transaction_type: str,
        fraud_flag: bool):
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO invoices (transaction_id, card_id, amount, amount_paid, transaction_type, fraud_flag) VALUES (%s, %s, %s, %s, %s, %s)",
                   (transaction_id, card_id, amount, amount_paid, transaction_type, fraud_flag))
    conn.commit()
    return get_invoice(transaction_id, card_id, amount, amount_paid, transaction_type, fraud_flag)

def update_invoice(
        transaction_id: str,
        card_id: str,
        amount: float,
        amount_paid: float,
        transaction_type: str,
        fraud_flag: bool):
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("UPDATE invoices SET card_id = %s, amount = %s, amount_paid = %s, transaction_type = %s, fraud_flag = %s WHERE transaction_id = %s",
                   (card_id, amount, amount_paid, transaction_type, fraud_flag, transaction_id))
    conn.commit()
    return get_invoice(transaction_id, card_id, amount, amount_paid, transaction_type, fraud_flag)

def delete_invoice(transaction_id: str):
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM invoices WHERE transaction_id = %s", (transaction_id,))
    conn.commit()
    return True

def get_invoice_by_card(card_id: str):
    conn = get_conn()
    invoices = pd.read_sql("SELECT * FROM invoices WHERE card_id = %s", conn, params=(card_id,))
    return invoices if not invoices.empty else None

def get_invoice_by_type(transaction_type: str):
    conn = get_conn()
    invoices = pd.read_sql("SELECT * FROM invoices WHERE transaction_type = %s", conn, params=(transaction_type,))
    return invoices if not invoices.empty else None

def get_invoice_by_card_and_type(card_id: str, transaction_type: str):
    conn = get_conn()
    invoices = pd.read_sql("SELECT * FROM invoices WHERE card_id = %s AND transaction_type = %s", conn, params=(card_id, transaction_type))
    return invoices if not invoices.empty else None

