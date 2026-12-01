from models.utils import get_conn

def get_card(card_id: str,
             customer_id: str,
             card_type: str):
    # card_type ∈ {Credit, Debit}
    conn = get_conn()
    cards = pd.read_sql("SELECT * FROM cards WHERE card_id = %s", conn, params=(card_id,))
    return cards.iloc[0] if not cards.empty else None

def get_cards(customer_id: str):
    conn = get_conn()
    cards = pd.read_sql("SELECT * FROM cards WHERE customer_id = %s", conn, params=(customer_id,))
    return cards if not cards.empty else None

def setup_card(card_id: str,
              customer_id: str,
              card_type: str):
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO cards (card_id, customer_id, card_type) VALUES (%s, %s, %s)",
                   (card_id, customer_id, card_type))
    conn.commit()
    return get_card(card_id, customer_id, card_type)

def update_card(card_id: str,
                customer_id: str,
                card_type: str):
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("UPDATE cards SET customer_id = %s, card_type = %s WHERE card_id = %s",
                   (customer_id, card_type, card_id))
    conn.commit()
    return get_card(card_id, customer_id, card_type)

def delete_card(card_id: str):
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM cards WHERE card_id = %s", (card_id,))
    conn.commit()
    return True

def get_card_by_customer(customer_id: str):
    conn = get_conn()
    cards = pd.read_sql("SELECT * FROM cards WHERE customer_id = %s", conn, params=(customer_id,))
    return cards if not cards.empty else None  

def get_card_by_type(card_type: str):
    conn = get_conn()
    cards = pd.read_sql("SELECT * FROM cards WHERE card_type = %s", conn, params=(card_type,))
    return cards if not cards.empty else None

def get_card_by_customer_and_type(customer_id: str, card_type: str):
    conn = get_conn()
    cards = pd.read_sql("SELECT * FROM cards WHERE customer_id = %s AND card_type = %s", conn, params=(customer_id, card_type))
    return cards if not cards.empty else None
