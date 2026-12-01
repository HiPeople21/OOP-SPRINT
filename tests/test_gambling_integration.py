"""Integration & UI tests verifying the synced origin/main codebase + The Velvet Vault."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from controllers.customerController import CustomerController
from controllers.gambling_controller import GamblingController
from controllers.LoginController import LoginController
from controllers.TransactionController import TransactionController
from models.data_manager import DataManager
from models.gambling_model import (
    BlackjackEngine,
    GamblingModel,
    PlayingCard,
    RouletteEngine,
    SECRET_ACCESS_CODE,
    SlotMachineEngine,
    VaultMinesEngine,
    authenticate_bank_customer,
    ensure_demo_data,
    is_secret_access_code,
)


class GamblingIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmpdir.name) / "test_bank.db"
        self.dm = DataManager(db_path=self.db_path)
        ensure_demo_data(self.dm)
        self.model = GamblingModel(self.dm)
        self.login_ctrl = LoginController()
        self.cust_ctrl = CustomerController(data_manager=self.dm)
        self.tx_ctrl = TransactionController()
        self.gamb_ctrl = GamblingController(self.dm, self.model)

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    def test_team_controllers_import_and_work_with_demo_data(self) -> None:
        # CustomerController RBAC & validation work cleanly with seeded demo data
        self.cust_ctrl.set_current_user({"role": "Admin", "username": "admin"})
        all_customers = self.cust_ctrl.get_all_customers()
        self.assertEqual(len(all_customers), 2)

        # Password verification works with LoginController PBKDF2 hashes
        alice_row = self.dm.customers.iloc[0]
        self.assertTrue(self.login_ctrl.verify_password("alice123", alice_row["password"]))
        self.assertFalse(self.login_ctrl.verify_password("wrong", alice_row["password"]))

        # Bank customer authentication supports User ID, email, and name
        self.assertEqual(len(authenticate_bank_customer(self.dm, "1001", "alice123")), 1)
        self.assertEqual(len(authenticate_bank_customer(self.dm, "alice@bank.com", "alice123")), 1)
        self.assertEqual(len(authenticate_bank_customer(self.dm, "Alice Sterling", "alice123")), 1)
        self.assertEqual(len(authenticate_bank_customer(self.dm, "alice@bank.com", "wrong")), 0)

        # Secret access code check
        self.assertTrue(is_secret_access_code(SECRET_ACCESS_CODE, ""))
        self.assertTrue(is_secret_access_code("any", SECRET_ACCESS_CODE.lower()))
        self.assertFalse(is_secret_access_code("alice@bank.com", "alice123"))

    def test_security_and_atomic_idempotency(self) -> None:
        alice = authenticate_bank_customer(self.dm, "alice@bank.com", "alice123").iloc[0]
        bob = authenticate_bank_customer(self.dm, "bob@bank.com", "bob12345").iloc[0]
        bob_card = str(self.dm.get_cards(customer_id=bob["customer_id"]).iloc[0]["card_id"])
        alice_card = str(self.dm.get_cards(customer_id=alice["customer_id"]).iloc[0]["card_id"])

        # Alice cannot wager using Bob's card
        with self.assertRaises(ValueError):
            self.model.place_bet(alice["customer_id"], bob_card, "Royal Slots", 50.0)

        # Insufficient balance rejected atomically
        before = self.model.get_card_balance(alice_card)
        with self.assertRaises(ValueError):
            self.model.place_bet(alice["customer_id"], alice_card, "Royal Slots", before + 100.0)
        self.assertAlmostEqual(self.model.get_card_balance(alice_card), before, places=2)

        # Double settlement prevented
        bet_tx = self.model.place_bet(alice["customer_id"], alice_card, "Royal Slots", 100.0)
        self.assertAlmostEqual(bet_tx["new_balance"], before - 100.0, places=2)
        settled = self.model.settle_round(
            bet_tx["round_id"], alice["customer_id"], alice_card, 250.0, "Test win"
        )
        self.assertAlmostEqual(settled["new_balance"], before + 150.0, places=2)
        with self.assertRaises(ValueError):
            self.model.settle_round(
                bet_tx["round_id"], alice["customer_id"], alice_card, 250.0, "Duplicate"
            )

    def test_all_four_games_update_real_balance_and_compatible_invoices(self) -> None:
        auth = self.gamb_ctrl.login_bank_account("1001", "alice123")
        self.assertEqual(auth["status"], "authenticated")
        start_bal = auth["balance"]
        self.assertAlmostEqual(start_bal, 5000.00, places=2)

        # 1. Royal Slots
        slots_res = self.gamb_ctrl.play_slots(50.00)
        expected_after_slots = round(start_bal - 50.00 + slots_res["payout"], 2)
        self.assertAlmostEqual(self.gamb_ctrl.get_balance(), expected_after_slots, places=2)

        # 2. VIP Blackjack
        bj_state = self.gamb_ctrl.blackjack_deal(100.00)
        if bj_state["status"] == "PLAYER_TURN":
            bj_state = self.gamb_ctrl.blackjack_stand()
        self.assertEqual(bj_state["status"], "FINISHED")
        expected_after_bj = round(expected_after_slots - bj_state["bet"] + bj_state["payout"], 2)
        self.assertAlmostEqual(self.gamb_ctrl.get_balance(), expected_after_bj, places=2)

        # 3. European Roulette
        roul_res = self.gamb_ctrl.play_roulette({"red": 25.0, "even": 25.0, "straight:17": 10.0})
        expected_after_roul = round(expected_after_bj - 60.0 + roul_res["payout"], 2)
        self.assertAlmostEqual(self.gamb_ctrl.get_balance(), expected_after_roul, places=2)

        # 4. Vault Mines
        mines_start = self.gamb_ctrl.mines_start(40.00, 3)
        self.assertTrue(mines_start["active"])
        safe_idx = next(i for i in range(25) if i not in self.gamb_ctrl.mines.mines)
        after_gem = self.gamb_ctrl.mines_reveal(safe_idx)
        self.assertEqual(after_gem["event"], "GEM")
        cashout = self.gamb_ctrl.mines_cashout()
        self.assertEqual(cashout["event"], "CASHOUT")
        expected_final = round(expected_after_roul - 40.00 + cashout["payout"], 2)
        self.assertAlmostEqual(self.gamb_ctrl.get_balance(), expected_final, places=2)

        # Verify invoices use valid TransactionController transaction types ("Withdrawal" / "Deposit")
        invoices = self.dm.get_invoices_by_customer(auth["customer"]["customer_id"])
        self.assertGreaterEqual(len(invoices), 4)
        for tx_type in invoices["transaction_type"]:
            self.assertIn(tx_type, TransactionController.TRANSACTION_TYPES)

        # Verify Pandas history & analytics
        stats = self.gamb_ctrl.get_session_stats()
        self.assertEqual(stats["rounds_played"], 4)
        self.assertAlmostEqual(stats["net_profit"], round(expected_final - start_bal, 2), places=2)

    def test_game_engine_rules_unit(self) -> None:
        total, is_soft = BlackjackEngine.hand_value([PlayingCard("A", "♠"), PlayingCard("6", "♥")])
        self.assertEqual((total, is_soft), (17, True))
        self.assertEqual(RouletteEngine.evaluate_bet("straight:0", 10.0, 0), 360.0)
        self.assertEqual(RouletteEngine.evaluate_bet("red", 25.0, 1), 50.0)
        m1 = VaultMinesEngine.multiplier_for(1, 5)
        m2 = VaultMinesEngine.multiplier_for(2, 5)
        self.assertLess(m1, m2)
        self.assertEqual(len(SlotMachineEngine.spin(20.0)["reels"]), 3)

    def test_full_ui_flow_with_unmodified_team_views(self) -> None:
        from main import BankingApplicationWindow
        from views.qt_compat import QApplication
        from views.view import CustomerView

        app = QApplication.instance() or QApplication([])
        win = BankingApplicationWindow(db_path=self.db_path)
        win.show()
        app.processEvents()

        # Step 1: Enter secret access code in unmodified team MainView login screen
        win.main_view.username_input.setText(SECRET_ACCESS_CODE)
        win.main_view.login_submit_btn.click()
        app.processEvents()
        self.assertIs(win.root_stack.currentWidget(), win.gambling_auth_view)

        # Step 2: Log in with separate bank account credentials on VIP Gate
        win.gambling_auth_view.identifier_input.setText("alice@bank.com")
        win.gambling_auth_view.password_input.setText("alice123")
        win.gambling_auth_view._handle_login()
        app.processEvents()
        self.assertIs(win.root_stack.currentWidget(), win.gambling_hub_view)
        self.assertIn("5,000.00", win.gambling_hub_view.balance_label.text())

        # Step 3: Navigate all 5 casino tabs & play Blackjack via UI
        for idx in range(5):
            win.gambling_hub_view.switch_game(idx)
            app.processEvents()
        win.gambling_hub_view.switch_game(1)
        win.gambling_hub_view.blackjack_widget.bet_bar.set_bet(25.0)
        win.gambling_hub_view.blackjack_widget._on_deal()
        if win.gambling_controller.blackjack.status == "PLAYER_TURN":
            win.gambling_hub_view.blackjack_widget._on_stand()
        app.processEvents()

        # Step 4: Exit Vault back to Banking Login
        win.gambling_hub_view._on_exit()
        app.processEvents()
        self.assertIs(win.root_stack.currentWidget(), win.auth_container)

        # Step 5: Log in normally on unmodified team MainView -> opens team's CustomerView
        win.main_view.username_input.setText("1001")
        win.main_view.login_password_input.setText("alice123")
        win.main_view.login_submit_btn.click()
        app.processEvents()
        self.assertIsInstance(win.dashboard_view, CustomerView)
        self.assertIs(win.root_stack.currentWidget(), win.dashboard_view)
        win.dashboard_view.show_page("transactions")
        app.processEvents()
        self.assertGreaterEqual(win.dashboard_view.tables["transactions"].rowCount(), 1)

        win.close()
        app.processEvents()


if __name__ == "__main__":
    unittest.main(verbosity=2)
