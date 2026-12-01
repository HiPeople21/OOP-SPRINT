"""Luxury 'Velvet Vault' visual design tokens, QSS stylesheets, and shared BetControlBar."""

from __future__ import annotations

from typing import Callable

from views.qt_compat import (
    CURSOR_HAND,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
    pyqtSignal,
)

# Color tokens for the Velvet Vault casino identity
BG_OBSIDIAN = "#0B0E14"
BG_PANEL = "#131824"
BG_CARD = "#1A2233"
BG_FELT = "#0B3D2C"
BORDER_SUBTLE = "#263148"
GOLD = "#D4AF37"
GOLD_BRIGHT = "#F5D061"
EMERALD = "#10B981"
CRIMSON = "#EF4444"
TEXT_PRIMARY = "#F8FAFC"
TEXT_MUTED = "#94A3B8"


CASINO_STYLESHEET = f"""
QWidget#VelvetVaultRoot, QWidget#VaultAuthRoot {{
    background-color: {BG_OBSIDIAN};
    color: {TEXT_PRIMARY};
    font-family: 'Segoe UI', 'Inter', sans-serif;
}}

QFrame#VaultCard, QFrame#GamePanel {{
    background-color: {BG_PANEL};
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 16px;
}}

QFrame#VaultHeader {{
    background-color: #0F1420;
    border-bottom: 1px solid #263148;
}}

QFrame#VaultSidebar {{
    background-color: #0F1420;
    border-right: 1px solid #263148;
}}

QFrame#FeltTable {{
    background: qradialgradient(cx:0.5, cy:0.45, radius:0.85,
        stop:0 #145C43, stop:0.65 #0D4230, stop:1 #08291E);
    border: 2px solid #8A6D23;
    border-radius: 18px;
}}

QLabel#SectionTitle {{
    color: {GOLD_BRIGHT};
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 0.6px;
}}

QLabel#MutedLabel {{
    color: {TEXT_MUTED};
    font-size: 12px;
}}

QLineEdit, QDoubleSpinBox, QComboBox {{
    background-color: #0D121C;
    color: {TEXT_PRIMARY};
    border: 1px solid #2C3A57;
    border-radius: 10px;
    padding: 8px 12px;
    font-size: 14px;
    selection-background-color: {GOLD};
    selection-color: #0B0E14;
}}

QLineEdit:focus, QDoubleSpinBox:focus, QComboBox:focus {{
    border: 1.5px solid {GOLD_BRIGHT};
}}

QComboBox::drop-down {{
    border: none;
    width: 26px;
}}

QComboBox QAbstractItemView {{
    background-color: #131824;
    color: {TEXT_PRIMARY};
    border: 1px solid {GOLD};
    selection-background-color: #243049;
}}

QPushButton#GoldButton {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #F5D061, stop:0.5 #D4AF37, stop:1 #B8860B);
    color: #0B0E14;
    border: none;
    border-radius: 11px;
    padding: 11px 22px;
    font-size: 14px;
    font-weight: 800;
    letter-spacing: 0.5px;
}}
QPushButton#GoldButton:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #FFE082, stop:0.5 #E5C158, stop:1 #C99A22);
}}
QPushButton#GoldButton:pressed {{
    background: #B8860B;
}}
QPushButton#GoldButton:disabled {{
    background: #2C3446;
    color: #64748B;
}}

QPushButton#EmeraldButton {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #34D399, stop:1 #059669);
    color: #052016;
    border: none;
    border-radius: 11px;
    padding: 11px 20px;
    font-size: 14px;
    font-weight: 800;
}}
QPushButton#EmeraldButton:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #6EE7B7, stop:1 #10B981);
}}
QPushButton#EmeraldButton:disabled {{
    background: #22303C;
    color: #64748B;
}}

QPushButton#ActionButton {{
    background-color: #1E293B;
    color: {TEXT_PRIMARY};
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 9px 16px;
    font-size: 13px;
    font-weight: 700;
}}
QPushButton#ActionButton:hover {{
    background-color: #29364E;
    border-color: {GOLD};
    color: {GOLD_BRIGHT};
}}
QPushButton#ActionButton:disabled {{
    background-color: #141A26;
    color: #475569;
    border-color: #1E293B;
}}

QPushButton#GhostDangerButton {{
    background-color: rgba(239, 68, 68, 0.12);
    color: #FCA5A5;
    border: 1px solid rgba(239, 68, 68, 0.35);
    border-radius: 9px;
    padding: 7px 14px;
    font-size: 12px;
    font-weight: 700;
}}
QPushButton#GhostDangerButton:hover {{
    background-color: rgba(239, 68, 68, 0.25);
    color: #FFFFFF;
}}

QPushButton#ChipButton {{
    background-color: #1A2336;
    color: {GOLD_BRIGHT};
    border: 1px solid #3B4968;
    border-radius: 9px;
    padding: 6px 10px;
    font-size: 12px;
    font-weight: 700;
}}
QPushButton#ChipButton:hover {{
    background-color: #26334D;
    border-color: {GOLD_BRIGHT};
}}

QPushButton#NavButton {{
    background-color: transparent;
    color: #CBD5E1;
    border: 1px solid transparent;
    border-radius: 11px;
    padding: 12px 14px;
    text-align: left;
    font-size: 13px;
    font-weight: 700;
}}
QPushButton#NavButton:hover {{
    background-color: #172033;
    color: #FFFFFF;
}}
QPushButton#NavButton[active="true"] {{
    background-color: rgba(212, 175, 55, 0.14);
    color: {GOLD_BRIGHT};
    border: 1px solid rgba(212, 175, 55, 0.55);
}}

QTableWidget {{
    background-color: #0F1420;
    alternate-background-color: #141B2B;
    color: {TEXT_PRIMARY};
    gridline-color: #1E293B;
    border: 1px solid #263148;
    border-radius: 10px;
    font-size: 12px;
}}
QHeaderView::section {{
    background-color: #172033;
    color: {GOLD_BRIGHT};
    border: none;
    border-bottom: 1px solid #263148;
    padding: 8px;
    font-weight: 700;
    font-size: 12px;
}}
"""


class BetControlBar(QFrame):
    """Reusable wager bar with numeric spinbox, quick chips, and 1/2 / 2x / MAX controls."""

    betChanged = pyqtSignal(float)

    def __init__(
        self,
        get_balance_fn: Callable[[], float],
        default_bet: float = 25.0,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._get_balance = get_balance_fn
        self.setObjectName("GamePanel")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        top_row = QHBoxLayout()
        lbl = QLabel("WAGER AMOUNT")
        lbl.setStyleSheet(
            f"color: {TEXT_MUTED}; font-size: 11px; font-weight: 700; letter-spacing: 1px;"
        )
        top_row.addWidget(lbl)
        top_row.addStretch()

        self.bet_spin = QDoubleSpinBox()
        self.bet_spin.setPrefix("$ ")
        self.bet_spin.setRange(1.00, 100000.00)
        self.bet_spin.setDecimals(2)
        self.bet_spin.setSingleStep(5.0)
        self.bet_spin.setValue(default_bet)
        self.bet_spin.setMinimumWidth(140)
        self.bet_spin.valueChanged.connect(lambda v: self.betChanged.emit(float(v)))
        top_row.addWidget(self.bet_spin)
        layout.addLayout(top_row)

        chips_row = QHBoxLayout()
        chips_row.setSpacing(6)
        for amount in (10, 25, 50, 100, 500):
            btn = QPushButton(f"${amount}")
            btn.setObjectName("ChipButton")
            btn.setCursor(CURSOR_HAND)
            btn.clicked.connect(lambda _=False, a=amount: self.set_bet(float(a)))
            chips_row.addWidget(btn)

        half_btn = QPushButton("½")
        half_btn.setObjectName("ChipButton")
        half_btn.setCursor(CURSOR_HAND)
        half_btn.clicked.connect(lambda: self.set_bet(max(1.0, round(self.bet_amount() / 2.0, 2))))
        chips_row.addWidget(half_btn)

        dbl_btn = QPushButton("2×")
        dbl_btn.setObjectName("ChipButton")
        dbl_btn.setCursor(CURSOR_HAND)
        dbl_btn.clicked.connect(self._double_bet)
        chips_row.addWidget(dbl_btn)

        max_btn = QPushButton("MAX")
        max_btn.setObjectName("ChipButton")
        max_btn.setCursor(CURSOR_HAND)
        max_btn.clicked.connect(self._max_bet)
        chips_row.addWidget(max_btn)

        layout.addLayout(chips_row)

    def bet_amount(self) -> float:
        return round(float(self.bet_spin.value()), 2)

    def set_bet(self, value: float) -> None:
        clamped = max(1.0, min(100000.0, round(float(value), 2)))
        self.bet_spin.setValue(clamped)

    def _double_bet(self) -> None:
        bal = max(1.0, self._safe_balance())
        self.set_bet(min(bal, round(self.bet_amount() * 2.0, 2)))

    def _max_bet(self) -> None:
        bal = self._safe_balance()
        if bal >= 1.0:
            self.set_bet(bal)

    def _safe_balance(self) -> float:
        try:
            return float(self._get_balance())
        except Exception:
            return 0.0

    def set_controls_enabled(self, enabled: bool) -> None:
        self.setEnabled(enabled)
