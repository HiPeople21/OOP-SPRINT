from models.utils import get_conn
def get_User(username: str,
         password: str,
         CityDirector: str):
    # Roles:
#• Admin
#• CityDirector
#CRM & Banking System Project | 5
#• Manager
#• Customer
conn = get_conn()
username,password = pd.read_sql("SELECT * FROM users WHERE username = %s AND password = %s", conn, params=(username, password))
return username, password if not username.empty and not password.empty else None

def get_User_by_role(role: str):
    conn = get_conn()
    users = pd.read_sql("SELECT * FROM users WHERE role = %s", conn, params=(role,))
    return users if not users.empty else None   

def new_user(username: str,
             password: str,
             role: str):
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO users (username, password, role) VALUES (%s, %s, %s)",
                   (username, password, role))
    conn.commit()
    return get_User(username, password, role)

def update_user(username: str,
                password: str,
                role: str):
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET password = %s, role = %s WHERE username = %s",
                   (password, role, username))
    conn.commit()
    return get_User(username, password, role)       
def delete_user(username: str):
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE username = %s", (username,))
    conn.commit()
    return True 
