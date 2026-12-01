
import hashlib
import secrets
import hmac

from models.customer import Customer

from models.customers import (
    load_customers,
    save_customers,
    add_customer
)

from models.utils import next_id


class LoginController:

    # =====================================
    # 1. Password Hashing
    # =====================================

    @staticmethod
    def hash_password(password):

        salt = secrets.token_bytes(16)

        hashed = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            600000
        )

        return salt.hex() + "$" + hashed.hex()

    # =====================================
    # 2. Password Verification
    # =====================================

    @staticmethod
    def verify_password(password, stored_password):

        try:
            salt_hex, hash_hex = stored_password.split("$")

            salt = bytes.fromhex(salt_hex)

            hashed = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                salt,
                600000
            )

            return hmac.compare_digest(
                hashed.hex(),
                hash_hex
            )

        except (ValueError, TypeError, AttributeError):
            return False

    # =====================================
    # 3. Generate User ID
    # =====================================

    @staticmethod
    def generate_user_id(df):

        return next_id(df, "user_id")

    # =====================================
    # 4. Register
    # =====================================

    def register(
        self,
        name,
        surname,
        password,
        city="",
        email="",
        phone=""
    ):

        # Validate input
        if not isinstance(name, str) or not name.strip():
            return False, "Please enter your first name", None

        if not isinstance(surname, str) or not surname.strip():
            return False, "Please enter your surname", None

        if not isinstance(password, str) or len(password) < 8:
            return False, "Password must contain at least 8 characters", None

        # Load database
        df = load_customers()

        # Generate User ID
        user_id = self.generate_user_id(df)

        # Check User ID uniqueness
        if df["user_id"].astype("string").eq(str(user_id)).any():
            return False, "User ID already exists", None

        # Create Customer object
        customer = Customer(
            name=name.strip(),
            surname=surname.strip(),
            password=password,
            user_id=user_id,
            city=city,
            email=email,
            phone=phone
        )

        # Hash password
        hashed_password = self.hash_password(
            customer.password
        )

        # Add customer to DataFrame
        updated_df = add_customer(
            df,
            name=customer.name,
            surname=customer.surname,
            city=customer.city,
            email=customer.email,
            phone=customer.phone,
            password=hashed_password,
            user_id=customer.user_id
        )

        # Save database
        save_customers(updated_df)

        return True, "Registration successful", user_id

    # =====================================
    # 5. Login
    # =====================================

    def login(self, user_id, password):

        # Validate input
        if not str(user_id).strip() or not password:
            return False, "Please enter User ID and password", None

        try:
            user_id = int(user_id)
        except (ValueError, TypeError):
            return False, "Invalid User ID", None

        # Load database
        df = load_customers()

        # Search by User ID (NOT Customer ID)
        matching_users = df[
            df["user_id"].astype("string").str.strip()
            == str(user_id)
        ].reset_index(drop=True)

        # Check whether user exists
        if matching_users.empty:
            return False, "User ID not found", None

        # Check duplicate User IDs
        if len(matching_users) > 1:
            return False, "Duplicate User ID detected", None

        # Get stored password
        stored_password = matching_users.iloc[0]["password"]

        # Verify password
        if not self.verify_password(password, stored_password):
            return False, "Incorrect password", None

        # Return customer information after successful login
        customer_data = matching_users.iloc[0].to_dict()

        return True, "Login successful", customer_data
