"""Main Velvet Vault casino hub combining VIP header, card switcher, nav rail, and games."""

from __future__ import annotations

from typing import Any

from controllers.gambling_controller import GamblingController
from views.gambling.blackjack_widget import BlackjackGameWidget
from views.gambling.history_widget import GamblingHistoryWidget
from views.gambling.mines_widget import VaultMinesGameWidget
from views.gambling.roulette_widget import RouletteGameWidget
from views.gambling.slots_widget import SlotsGameWidget
from views.gambling.styles import CASINO_STYLESHEET, GOLD, GOLD_BRIGHT, TEXT_MUTED, TEXT_PRIMARY
from views.qt_compat import (
    AnimatedBalanceLabel,
    CURSOR_HAND,
    FadeStackedWidget,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
    pyqtSignal,
)


class GamblingHubView(QWidget):
    """Top-level interactive casino lounge shell with smooth transitions across games."""

    exitToBanking = pyqtSignal()

    def __init__(self, controller: GamblingController, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self.setObjectName("VelvetVaultRoot")
        self.setStyleSheet(CASINO_STYLESHEET)

        self._nav_buttons: list[QPushButton] = []
        self._suppress_card_signal = False
        self._build_ui()

        self.controller.on_balance_changed(self._on_balance_updated)
        self.controller.on_history_changed(self._on_history_updated)

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---- Top VIP Header Bar ----
        header = QFrame()
        header.setObjectName("VaultHeader")
        header.setFixedHeight(70)
        hdr_layout = QHBoxLayout(header)
        hdr_layout.setContentsMargins(20, 10, 20, 10)
        hdr_layout.setSpacing(14)

        brand = QLabel("♛  THE VELVET VAULT")
        brand.setStyleSheet(
            f"color: {GOLD_BRIGHT}; font-size: 18px; font-weight: 900; letter-spacing: 1.8px;"
        )
        hdr_layout.addWidget(brand)

        self.player_lbl = QLabel("VIP Guest")
        self.player_lbl.setStyleSheet(
            f"color: {TEXT_MUTED}; font-size: 12px; font-weight: 700; padding-left: 8px;"
        )
        hdr_layout.addWidget(self.player_lbl)
        hdr_layout.addStretch()

        # Bank Card Selector
        card_lbl = QLabel("BANK ACCOUNT:")
        card_lbl.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 10px; font-weight: 800; letter-spacing: 1px;")
        hdr_layout.addWidget(card_lbl)

        self.card_combo = QComboBox()
        self.card_combo.setMinimumWidth(230)
        self.card_combo.currentIndexChanged.connect(self._on_card_selected)
        hdr_layout.addWidget(self.card_combo)

        # Animated Balance Pill
        bal_box = QFrame()
        bal_box.setStyleSheet(
            f"background-color: #141B2B; border: 1.5px solid {GOLD}; border-radius: 12px;"
        )
        bal_layout = QHBoxLayout(bal_box)
        bal_layout.setContentsMargins(14, 4, 14, 4)
        bal_layout.setSpacing(8)
        bal_tag = QLabel("LIVE BALANCE")
        bal_tag.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 10px; font-weight: 800; border: none;")
        self.balance_label = AnimatedBalanceLabel(0.0)
        bal_layout.addWidget(bal_tag)
        bal_layout.addWidget(self.balance_label)
        hdr_layout.addWidget(bal_box)

        exit_btn = QPushButton("Exit Vault → Bank")
        exit_btn.setObjectName("GhostDangerButton")
        exit_btn.setCursor(CURSOR_HAND)
        exit_btn.clicked.connect(self._on_exit)
        hdr_layout.addWidget(exit_btn)

        root.addWidget(header)

        # ---- Main Body: Left Navigation Rail + Animated Game Stage ----
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("VaultSidebar")
        sidebar.setFixedWidth(215)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(14, 18, 14, 18)
        side_layout.setSpacing(8)

        rail_lbl = QLabel("CASINO FLOOR")
        rail_lbl.setStyleSheet(
            f"color: {TEXT_MUTED}; font-size: 10px; font-weight: 800; letter-spacing: 1.5px; padding-left: 8px;"
        )
        side_layout.addWidget(rail_lbl)
        side_layout.addSpacing(4)

        nav_items = [
            ("🎰   Royal Slots 777", 0),
            ("♠   VIP Blackjack 21", 1),
            ("🎡   European Roulette", 2),
            ("◆   Vault Mines 5×5", 3),
            ("📊   Ledger & Stats", 4),
        ]
        for label, idx in nav_items:
            btn = QPushButton(label)
            btn.setObjectName("NavButton")
            btn.setCursor(CURSOR_HAND)
            btn.setProperty("active", "true" if idx == 0 else "false")
            btn.clicked.connect(lambda _=False, i=idx: self.switch_game(i))
            self._nav_buttons.append(btn)
            side_layout.addWidget(btn)

        side_layout.addStretch()

        # Quick live sync note
        info_card = QFrame()
        info_card.setStyleSheet(
            "background-color: #131B2C; border: 1px solid #243049; border-radius: 12px;"
        )
        ic_layout = QVBoxLayout(info_card)
        ic_layout.setContentsMargins(12, 10, 12, 10)
        ic_layout.setSpacing(4)
        ic_t = QLabel("BANK SYNC ACTIVE")
        ic_t.setStyleSheet("color: #34D399; font-size: 10px; font-weight: 800; letter-spacing: 1px;")
        ic_d = QLabel("All bets & payouts settle atomically to your SQLite bank account & invoice ledger.")
        ic_d.setWordWrap(True)
        ic_d.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 11px;")
        ic_layout.addWidget(ic_t)
        ic_layout.addWidget(ic_d)
        side_layout.addWidget(info_card)

        body.addWidget(sidebar)

        # Animated Game Stack
        self.game_stack = FadeStackedWidget(duration_ms=220)
        self.slots_widget = SlotsGameWidget(self.controller)
        self.blackjack_widget = BlackjackGameWidget(self.controller)
        self.roulette_widget = RouletteGameWidget(self.controller)
        self.mines_widget = VaultMinesGameWidget(self.controller)
        self.history_widget = GamblingHistoryWidget(self.controller)

        self.game_stack.addWidget(self.slots_widget)
        self.game_stack.addWidget(self.blackjack_widget)
        self.game_stack.addWidget(self.roulette_widget)
        self.game_stack.addWidget(self.mines_widget)
        self.game_stack.addWidget(self.history_widget)

        body.addWidget(self.game_stack, stretch=1)
        root.addLayout(body, stretch=1)

    def load_session(self, auth_payload: dict[str, Any]) -> None:
        """Populate VIP header, bank cards dropdown, live balance, and history on login."""
        customer = auth_payload["customer"]
        full_name = f"{customer.get('name', '')} {customer.get('surname', '')}".strip()
        self.player_lbl.setText(f"•  {full_name} ({customer.get('email', '')})")

        self._populate_cards(auth_payload["cards"], auth_payload["active_card_id"])
        self.balance_label.set_balance(auth_payload["balance"], animate=False)
        self.history_widget.refresh()
        self.switch_game(0)

    def _populate_cards(self, cards: list[dict[str, Any]], active_card_id: str) -> None:
        self._suppress_card_signal = True
        self.card_combo.clear()
        selected_idx = 0
        for idx, card in enumerate(cards):
            cid = str(card["card_id"])
            ctype = str(card.get("card_type", "Debit"))
            bal = float(card.get("balance", 0.0))
            self.card_combo.addItem(f"{ctype} • {cid} (${bal:,.2f})", cid)
            if cid == str(active_card_id):
                selected_idx = idx
        self.card_combo.setCurrentIndex(selected_idx)
        self._suppress_card_signal = False

    def _on_card_selected(self, index: int) -> None:
        if self._suppress_card_signal or index < 0:
            return
        card_id = self.card_combo.itemData(index)
        if not card_id:
            return
        try:
            new_bal = self.controller.select_card(str(card_id))
            self.balance_label.set_balance(new_bal, animate=True)
        except Exception as exc:
            QMessageBox.warning(self, "Cannot Switch Card", str(exc))
            # Revert combo selection to active card
            self._populate_cards(self.controller.get_cards(), self.controller.active_card_id or "")

    def _on_balance_updated(self, new_balance: float) -> None:
        self.balance_label.set_balance(new_balance, animate=True)
        if self.controller.customer is not None and self.controller.active_card_id:
            self._populate_cards(self.controller.get_cards(), self.controller.active_card_id)

    def _on_history_updated(self) -> None:
        self.history_widget.refresh()

    def switch_game(self, index: int) -> None:
        for i, btn in enumerate(self._nav_buttons):
            btn.setProperty("active", "true" if i == index else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        if index == 4:
            self.history_widget.refresh()
        self.game_stack.setCurrentIndexAnimated(index)

    def _on_exit(self) -> None:
        if self.controller.has_open_round():
            QMessageBox.warning(
                self,
                "Active Round in Progress",
                "Please finish or cash out your active Blackjack or Vault Mines round before exiting.",
            )
            return
        self.controller.logout()
        self.exitToBanking.emit()
