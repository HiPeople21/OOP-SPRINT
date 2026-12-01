"""Main entry point integrating the team's Banking CRM (`views/view.py`,
`controllers/LoginController.py`, `controllers/customerController.py`,
`controllers/TransactionController.py`) with The Velvet Vault gambling platform.

Run with:
    python main.py

Secret Access Code (enter in the existing Banking Login screen username or password field):
    777VAULT

Demo Bank Accounts (auto-seeded if database is empty):
    User ID 1001 / alice@bank.com  |  password: alice123  ($5,000.00 + $12,500.00)
    User ID 1002 / bob@bank.com    |  password: bob12345  ($1,500.00)
    Admin user:    admin           |  password: admin123
"""

from __future__ import annotations

import secrets
import sys
from pathlib import Path
from typing import Any

# Ensure repository root is on sys.path when invoked from any working directory.
ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from controllers.customerController import CustomerController
from controllers.gambling_controller import GamblingController
from controllers.LoginController import LoginController
from controllers.TransactionController import TransactionController
from models.data_manager import DataManager
from models.gambling_model import (
    GamblingModel,
    authenticate_bank_customer,
    ensure_demo_data,
    hash_bank_password,
    is_secret_access_code,
)
from views.gambling.auth_view import GamblingAuthView
from views.gambling.hub_view import GamblingHubView
from views.qt_compat import (
    FadeStackedWidget,
    QApplication,
    QHBoxLayout,
    QMainWindow,
    QVBoxLayout,
    QWidget,
    exec_app,
)
from views.view import (
    AdminView,
    CityDirectorView,
    CustomerView,
    DashboardView,
    MainView,
    ManagerView,
)


class BankingApplicationWindow(QMainWindow):
    """Unified MVC window coordinating the team's Banking CRM views and The Velvet Vault."""

    def __init__(self, db_path: Path | str | None = None) -> None:
        super().__init__()
        self.setWindowTitle("Bank CRM")
        self.resize(1160, 740)
        self.setMinimumSize(960, 640)

        # Shared Model Layer
        self.data_manager = DataManager(db_path=db_path) if db_path else DataManager()
        ensure_demo_data(self.data_manager)
        self.gambling_model = GamblingModel(self.data_manager)

        # Controller Layer (reusing existing team controllers untouched)
        self.login_controller = LoginController()
        self.customer_controller = CustomerController(data_manager=self.data_manager)
        self.transaction_controller = TransactionController()
        self.gambling_controller = GamblingController(self.data_manager, self.gambling_model)

        # Top-Level Animated Stack
        self.root_stack = FadeStackedWidget(self, duration_ms=260)
        self.setCentralWidget(self.root_stack)

        # 1. Existing Team Login/Register MainView (wrapped so its fixed 450x300 centers cleanly)
        self.main_view = MainView()
        self.main_view.show_login_page()
        self.auth_container = QWidget()
        auth_v = QVBoxLayout(self.auth_container)
        auth_v.addStretch()
        auth_h = QHBoxLayout()
        auth_h.addStretch()
        auth_h.addWidget(self.main_view)
        auth_h.addStretch()
        auth_v.addLayout(auth_h)
        auth_v.addStretch()

        # 2. Active Banking Dashboard placeholder (swapped per logged-in role)
        self.dashboard_view: DashboardView | None = None

        # 3. Velvet Vault VIP Gate (separate bank credentials login)
        self.gambling_auth_view = GamblingAuthView(self.gambling_controller)

        # 4. Velvet Vault Casino Hub
        self.gambling_hub_view = GamblingHubView(self.gambling_controller)

        self.root_stack.addWidget(self.auth_container)
        self.root_stack.addWidget(self.gambling_auth_view)
        self.root_stack.addWidget(self.gambling_hub_view)
        self.root_stack.setCurrentWidget(self.auth_container)

        # Wire Signals from existing MainView & Gambling views
        self.main_view.login_requested.connect(self._handle_banking_login)
        self.main_view.register_requested.connect(self._handle_banking_register)
        self.gambling_auth_view.backToBanking.connect(self.show_banking_login)
        self.gambling_auth_view.authenticated.connect(self.show_gambling_hub)
        self.gambling_hub_view.exitToBanking.connect(self.show_banking_login)

    # ------------------------------------------------------------------
    # Banking Login & Registration (connects to unmodified views/view.py)
    # ------------------------------------------------------------------

    def _handle_banking_login(self, payload: dict[str, str]) -> None:
        username = (payload.get("username") or "").strip()
        password = payload.get("password") or ""

        # Secret access code unlocks the hidden gambling gate
        if is_secret_access_code(username, password):
            self.main_view.clear_login_inputs()
            self.show_gambling_gate()
            return

        if not username or not password:
            self.main_view.show_error("Please enter both Username / User ID and Password.")
            return

        self.data_manager.load()

        # 1. Authenticate bank customers (supports User ID, email, full name, PBKDF2 or plaintext)
        cust_matches = authenticate_bank_customer(self.data_manager, username, password)
        if not cust_matches.empty:
            customer = cust_matches.iloc[0].to_dict()
            self.main_view.clear_login_inputs()
            self._open_dashboard(role="Customer", username=username, customer=customer)
            return

        # 2. Authenticate staff / role users from users table
        user_matches = self.data_manager.authenticate_user(username, password)
        if not user_matches.empty:
            user_row = user_matches.iloc[0].to_dict()
            role = str(user_row.get("role", "Customer"))
            self.main_view.clear_login_inputs()
            self._open_dashboard(role=role, username=username, customer=None)
            return

        self.main_view.show_error("Invalid credentials. Please check your User ID / email and password.")

    def _handle_banking_register(self, payload: dict[str, str]) -> None:
        full_name = (payload.get("name") or "").strip()
        password = payload.get("password") or ""
        confirm = payload.get("confirm") or ""

        if not full_name:
            self.main_view.show_error("Please enter your full name.")
            return
        if len(password) < 8:
            self.main_view.show_error("Password must contain at least 8 characters.")
            return
        if password != confirm:
            self.main_view.show_error("Passwords do not match.")
            return

        parts = full_name.split(maxsplit=1)
        first_name = parts[0]
        surname = parts[1] if len(parts) > 1 else "Account"
        email = f"{first_name.lower()}.{secrets.randbelow(900) + 100}@bank.com"

        self.data_manager.load()
        user_id = self.login_controller.generate_user_id(self.data_manager.customers)
        hashed_pw = hash_bank_password(password)
        customer_row = self.data_manager.add_customer(
            name=first_name,
            surname=surname,
            city="London",
            email=email,
            phone="07000000000",
            password=hashed_pw,
            user_id=user_id,
        )
        card_id = f"4532-{secrets.randbelow(9000) + 1000}-{secrets.randbelow(9000) + 1000}"
        self.data_manager.add_card(
            customer_id=customer_row["customer_id"],
            card_type="Standard Debit",
            card_id=card_id,
            balance=1000.00,
        )
        self.data_manager.save()

        self.main_view.show_success(
            f"Registration successful!\nUser ID: {user_id}\nEmail: {email}\n"
            f"Starter Card: {card_id} ($1,000.00)"
        )
        self.main_view.show_login_page()

    # ------------------------------------------------------------------
    # Banking CRM Dashboard (reuses AdminView / ManagerView / CustomerView)
    # ------------------------------------------------------------------

    def _open_dashboard(
        self,
        role: str,
        username: str,
        customer: dict[str, Any] | None = None,
    ) -> None:
        if self.dashboard_view is not None:
            self.root_stack.removeWidget(self.dashboard_view)
            self.dashboard_view.deleteLater()
            self.dashboard_view = None

        normalized = role.strip().lower().replace(" ", "")
        if normalized == "admin":
            self.customer_controller.set_current_user({"role": "Admin", "username": username})
            view: DashboardView = AdminView(username=username)
        elif normalized == "citydirector":
            self.customer_controller.set_current_user(
                {"role": "City Director", "username": username, "city": "London"}
            )
            view = CityDirectorView(username=username, city="London")
        elif normalized == "manager":
            self.customer_controller.set_current_user({"role": "Manager", "username": username})
            view = ManagerView(username=username)
        else:
            self.customer_controller.set_current_user(
                {
                    "role": "Customer",
                    "username": username,
                    "customer_id": customer["customer_id"] if customer else None,
                }
            )
            display_name = (
                f"{customer.get('name', '')} {customer.get('surname', '')}".strip()
                if customer
                else username
            )
            view = CustomerView(username=display_name)

        self.dashboard_view = view
        self.root_stack.addWidget(view)

        view.logout_requested.connect(self.show_banking_login)
        view.page_requested.connect(lambda key: self._populate_dashboard_page(view, key, customer))
        view.search_requested.connect(
            lambda key, kw, flt: self._populate_dashboard_page(view, key, customer, kw, flt)
        )

        # Populate initial visible page
        first_key = next(iter(view.pages.keys()))
        self._populate_dashboard_page(view, first_key, customer)

        self.setWindowTitle(f"Bank CRM - {role}")
        self.root_stack.setCurrentWidgetAnimated(view)

    def _populate_dashboard_page(
        self,
        view: DashboardView,
        key: str,
        customer: dict[str, Any] | None,
        keyword: str = "",
        filter_type: str = "All",
    ) -> None:
        self.data_manager.load()

        if key == "profile" and customer is not None:
            cards = self.gambling_model.get_customer_cards(customer["customer_id"])
            total_bal = float(cards["balance"].sum()) if not cards.empty else 0.0
            view.set_profile(
                {
                    "Customer ID": customer.get("customer_id", "—"),
                    "Name": customer.get("name", "—"),
                    "Surname": customer.get("surname", "—"),
                    "City": customer.get("city", "—"),
                    "Email": customer.get("email", "—"),
                    "Phone": customer.get("phone", "—"),
                    "Balance": f"${total_bal:,.2f}",
                }
            )
        elif key == "customers":
            df = self.customer_controller.get_all_customers()
            if keyword.strip():
                df = self.customer_controller.search_customers_by_name(keyword.strip())
            rows = [
                [r["customer_id"], r["name"], r["surname"], r["city"], r["email"], r["phone"]]
                for _, r in df.iterrows()
            ]
            view.set_rows("customers", rows)
        elif key == "cards":
            if customer is not None:
                cards = self.gambling_model.get_customer_cards(customer["customer_id"])
                rows = [
                    [f"{r['card_id']} (${float(r['balance']):,.2f})", r["card_type"]]
                    for _, r in cards.iterrows()
                ]
            else:
                cards = self.data_manager.get_cards()
                rows = [
                    [r["card_id"], r["customer_id"], f"{r['card_type']} (${float(r['balance']):,.2f})"]
                    for _, r in cards.iterrows()
                ]
            view.set_rows("cards", rows)
        elif key == "transactions":
            if customer is not None:
                inv = self.data_manager.get_invoices_by_customer(customer["customer_id"])
            else:
                inv = self.data_manager.get_invoices()
            if filter_type and filter_type != "All" and not inv.empty:
                inv = inv[inv["transaction_type"].astype(str) == filter_type]
            if keyword.strip() and not inv.empty:
                kw = keyword.strip().lower()
                mask = inv.astype(str).apply(lambda col: col.str.lower().str.contains(kw, regex=False)).any(axis=1)
                inv = inv[mask]
            rows = [
                [
                    r["card_id"],
                    r["transaction_id"],
                    float(r["amount"]),
                    float(r["amount_paid"]),
                    r["transaction_type"],
                    bool(r["fraud_flag"]),
                ]
                for _, r in inv.iloc[::-1].iterrows()
            ]
            view.set_rows("transactions", rows)
        elif key == "users":
            users = self.data_manager.get_users()
            view.set_rows("users", [[r["username"], r["role"]] for _, r in users.iterrows()])

    # ------------------------------------------------------------------
    # Section Navigation
    # ------------------------------------------------------------------

    def show_banking_login(self) -> None:
        self.setWindowTitle("Bank CRM")
        self.main_view.show_login_page()
        self.root_stack.setCurrentWidgetAnimated(self.auth_container)

    def show_gambling_gate(self) -> None:
        self.setWindowTitle("The Velvet Vault — VIP Access Gate")
        self.gambling_auth_view.reset_form()
        self.root_stack.setCurrentWidgetAnimated(self.gambling_auth_view)

    def show_gambling_hub(self, auth_payload: dict[str, Any]) -> None:
        self.setWindowTitle("The Velvet Vault — Private High-Stakes Lounge")
        self.gambling_hub_view.load_session(auth_payload)
        self.root_stack.setCurrentWidgetAnimated(self.gambling_hub_view)


def main() -> int:
    app = QApplication(sys.argv)
    window = BankingApplicationWindow()
    window.show()
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
