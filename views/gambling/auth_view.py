"""VIP Gate authentication view shown after the user enters the secret access code.

Requires separate bank account credentials so the gambling session connects securely
to a real bank customer and their live card balances.
"""

from __future__ import annotations

from controllers.gambling_controller import GamblingController
from views.gambling.styles import CASINO_STYLESHEET, GOLD, GOLD_BRIGHT, TEXT_MUTED
from views.qt_compat import (
    ALIGN_CENTER,
    CURSOR_HAND,
    ECHO_NORMAL,
    ECHO_PASSWORD,
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
    pyqtSignal,
)


class GamblingAuthView(QWidget):
    """Separate bank-account sign-in gate inside the unlocked Velvet Vault section."""

    authenticated = pyqtSignal(dict)
    backToBanking = pyqtSignal()

    def __init__(self, controller: GamblingController, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self.setObjectName("VaultAuthRoot")
        self.setStyleSheet(CASINO_STYLESHEET)
        self._build_ui()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(32, 32, 32, 32)
        outer.addStretch()

        card = QFrame()
        card.setObjectName("VaultCard")
        card.setMaximumWidth(460)
        card.setMinimumWidth(420)
        card.setStyleSheet(
            f"""
            QFrame#VaultCard {{
                background-color: #111724;
                border: 1.5px solid {GOLD};
                border-radius: 20px;
            }}
            """
        )

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(34, 32, 34, 28)
        card_layout.setSpacing(14)

        # Unlock badge
        badge = QLabel("✦  ACCESS CODE VERIFIED  ✦")
        badge.setAlignment(ALIGN_CENTER)
        badge.setStyleSheet(
            """
            background-color: rgba(16, 185, 129, 0.14);
            color: #34D399;
            border: 1px solid rgba(16, 185, 129, 0.45);
            border-radius: 12px;
            padding: 5px 12px;
            font-size: 11px;
            font-weight: 800;
            letter-spacing: 1.5px;
            """
        )
        card_layout.addWidget(badge)

        # Crest & Title
        crest = QLabel("♛  THE VELVET VAULT  ♛")
        crest.setAlignment(ALIGN_CENTER)
        crest.setStyleSheet(
            f"color: {GOLD_BRIGHT}; font-size: 24px; font-weight: 900; letter-spacing: 2px; margin-top: 4px;"
        )
        card_layout.addWidget(crest)

        subtitle = QLabel(
            "Private High-Stakes Lounge\nSign in with your separate bank account credentials to link your live balance."
        )
        subtitle.setAlignment(ALIGN_CENTER)
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 13px; line-height: 1.4;")
        card_layout.addWidget(subtitle)

        card_layout.addSpacing(6)

        # Bank identifier field
        id_lbl = QLabel("BANK ACCOUNT EMAIL OR NAME")
        id_lbl.setStyleSheet(f"color: {GOLD_BRIGHT}; font-size: 11px; font-weight: 700; letter-spacing: 0.8px;")
        card_layout.addWidget(id_lbl)

        self.identifier_input = QLineEdit()
        self.identifier_input.setPlaceholderText("e.g. alice@bank.com or Alice Sterling")
        self.identifier_input.returnPressed.connect(self._handle_login)
        card_layout.addWidget(self.identifier_input)

        # Password field
        pw_lbl = QLabel("BANK ACCOUNT PASSWORD")
        pw_lbl.setStyleSheet(f"color: {GOLD_BRIGHT}; font-size: 11px; font-weight: 700; letter-spacing: 0.8px;")
        card_layout.addWidget(pw_lbl)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Enter your bank password")
        self.password_input.setEchoMode(ECHO_PASSWORD)
        self.password_input.returnPressed.connect(self._handle_login)
        card_layout.addWidget(self.password_input)

        self.show_pw_check = QCheckBox("Show password")
        self.show_pw_check.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
        self.show_pw_check.toggled.connect(self._toggle_pw)
        card_layout.addWidget(self.show_pw_check)

        # Error message label
        self.error_label = QLabel("")
        self.error_label.setAlignment(ALIGN_CENTER)
        self.error_label.setWordWrap(True)
        self.error_label.setStyleSheet("color: #F87171; font-size: 12px; font-weight: 600;")
        self.error_label.hide()
        card_layout.addWidget(self.error_label)

        # Submit button
        self.enter_btn = QPushButton("CONNECT BANK ACCOUNT & ENTER VAULT")
        self.enter_btn.setObjectName("GoldButton")
        self.enter_btn.setCursor(CURSOR_HAND)
        self.enter_btn.clicked.connect(self._handle_login)
        card_layout.addWidget(self.enter_btn)

        # Return to banking
        back_btn = QPushButton("← Return to Standard Banking Login")
        back_btn.setCursor(CURSOR_HAND)
        back_btn.setStyleSheet(
            f"""
            QPushButton {{
                background: transparent;
                border: none;
                color: {TEXT_MUTED};
                font-size: 12px;
                padding: 6px;
            }}
            QPushButton:hover {{
                color: {GOLD_BRIGHT};
                text-decoration: underline;
            }}
            """
        )
        back_btn.clicked.connect(self._on_back)
        card_layout.addWidget(back_btn)

        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(card)
        row.addStretch()
        outer.addLayout(row)
        outer.addStretch()

    def _toggle_pw(self, checked: bool) -> None:
        self.password_input.setEchoMode(ECHO_NORMAL if checked else ECHO_PASSWORD)

    def reset_form(self) -> None:
        self.identifier_input.clear()
        self.password_input.clear()
        self.error_label.hide()
        self.identifier_input.setFocus()

    def _handle_login(self) -> None:
        result = self.controller.login_bank_account(
            self.identifier_input.text(),
            self.password_input.text(),
        )
        if result["status"] == "authenticated":
            self.error_label.hide()
            self.password_input.clear()
            self.authenticated.emit(result)
        else:
            self.error_label.setText(result.get("message", "Authentication failed."))
            self.error_label.show()

    def _on_back(self) -> None:
        self.reset_form()
        self.backToBanking.emit()
