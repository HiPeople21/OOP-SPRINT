
import hashlib
import secrets
import hmac

from models.customer import Customer

from models.customers import (
    load_customers,
    save_customers,
    add_customer,
    get_customer_by_username
)


class LoginController:

    # =================================
    # Password Hashing
    # =================================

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

    # =================================
    # Password Verification
    # =================================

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

        except (ValueError, TypeError):
            return False

    # =================================
    # Username Validation
    # =================================

    def validate_username(self, name, surname):

        username = name.strip() + surname.strip()

        df = load_customers()

        existing = get_customer_by_username(
            df,
            username
        )

        return existing.empty

    # =================================
    # Register
    # =================================

    def register(self, name, surname, password):

        if not name.strip() or not surname.strip():
            return False, "Name cannot be empty"

        if len(password) < 8:
            return False, "Password must contain at least 8 characters"

        # Check username
        if not self.validate_username(name, surname):
            return False, "Username already exists"

        # Create Customer object
        customer = Customer(
            name=name.strip(),
            surname=surname.strip(),
            password=password
        )

        # Hash password
        hashed_password = self.hash_password(
            customer.password
        )

        # Load database
        df = load_customers()

        # Add new customer
        updated_df = add_customer(
            df,
            name=customer.name,
            surname=customer.surname,
            city="",
            email="",
            phone="",
            password=hashed_password
        )

        # Save database
        save_customers(updated_df)

        return True, "Registration successful"

    # =================================
    # Login
    # =================================

    def login(self, username, password):

        df = load_customers()

        # Find username
        customer = get_customer_by_username(
            df,
            username
        )

        if customer.empty:
            return False, "Username not found"

        if len(customer) > 1:
            return False, "Duplicate username found"

        # Get stored password
        stored_password = customer.iloc[0]["password"]

        # Verify password
        if self.verify_password(password, stored_password):
            return True, "Login successful"

        return False, "Incorrect password"
