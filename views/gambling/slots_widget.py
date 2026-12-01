"""Interactive animated 3-reel Royal Slots ('Golden Vault 777') game widget."""

from __future__ import annotations

import secrets
from typing import Any

from controllers.gambling_controller import GamblingController
from models.gambling_model import SlotMachineEngine, SlotSymbol
from views.gambling.styles import (
    BetControlBar,
    CRIMSON,
    EMERALD,
    GOLD,
    GOLD_BRIGHT,
    TEXT_MUTED,
    TEXT_PRIMARY,
)
from views.qt_compat import (
    ALIGN_CENTER,
    CURSOR_HAND,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTimer,
    QVBoxLayout,
    QWidget,
)

_RNG = secrets.SystemRandom()


class _ReelBox(QFrame):
    """Single styled slot reel drum displaying a glowing high-contrast symbol."""

    def __init__(self, initial_symbol: SlotSymbol, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(130, 145)
        self.setMaximumHeight(165)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 12, 10, 12)
        layout.setSpacing(4)

        self.glyph_lbl = QLabel()
        self.glyph_lbl.setAlignment(ALIGN_CENTER)
        layout.addWidget(self.glyph_lbl)

        self.name_lbl = QLabel()
        self.name_lbl.setAlignment(ALIGN_CENTER)
        layout.addWidget(self.name_lbl)

        self.set_symbol(initial_symbol, highlight=False)

    def set_symbol(self, symbol: SlotSymbol, highlight: bool = False, spinning: bool = False) -> None:
        border = GOLD_BRIGHT if highlight else ("#3B4C70" if spinning else "#2B3854")
        bg = (
            "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2A2515, stop:0.5 #1B1E2B, stop:1 #2A2515)"
            if highlight
            else "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0A0F1A, stop:0.5 #171F30, stop:1 #0A0F1A)"
        )
        self.setStyleSheet(
            f"QFrame {{ background: {bg}; border: 2px solid {border}; border-radius: 16px; }}"
        )
        self.glyph_lbl.setText(symbol.glyph)
        self.glyph_lbl.setStyleSheet(
            f"color: {symbol.color}; font-size: 56px; font-weight: 900; background: transparent; border: none;"
        )
        self.name_lbl.setText(symbol.label.upper())
        self.name_lbl.setStyleSheet(
            f"color: {TEXT_MUTED}; font-size: 10px; font-weight: 700; letter-spacing: 1px; background: transparent; border: none;"
        )


class SlotsGameWidget(QWidget):
    """Golden Vault 777 — 3-reel slot machine with staggered reel stop animation."""

    def __init__(self, controller: GamblingController, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self._spinning = False
        self._pending_outcome: dict[str, Any] | None = None
        self._tick_count = 0

        self._spin_timer = QTimer(self)
        self._spin_timer.setInterval(65)
        self._spin_timer.timeout.connect(self._on_spin_tick)

        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(14)

        # Header
        header_row = QHBoxLayout()
        title = QLabel("GOLDEN VAULT 777 — ROYAL SLOTS")
        title.setObjectName("SectionTitle")
        header_row.addWidget(title)
        header_row.addStretch()
        sub = QLabel("Staggered 3-Reel Machine  •  Pairs Pay 1.5×  •  Triple 7s Pay 25×")
        sub.setObjectName("MutedLabel")
        header_row.addWidget(sub)
        root.addLayout(header_row)

        # Machine Cabinet
        cabinet = QFrame()
        cabinet.setStyleSheet(
            f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #181F30, stop:0.5 #101521, stop:1 #181F30);
                border: 2px solid {GOLD};
                border-radius: 20px;
            }}
            """
        )
        cab_layout = QVBoxLayout(cabinet)
        cab_layout.setContentsMargins(28, 22, 28, 22)
        cab_layout.setSpacing(16)

        marquee = QLabel("✦   ROYAL PAYLINE   ✦")
        marquee.setAlignment(ALIGN_CENTER)
        marquee.setStyleSheet(
            f"color: {GOLD_BRIGHT}; font-size: 13px; font-weight: 800; letter-spacing: 3px; border: none; background: transparent;"
        )
        cab_layout.addWidget(marquee)

        # Reels row
        reels_row = QHBoxLayout()
        reels_row.setSpacing(18)
        reels_row.addStretch()
        self.reels: list[_ReelBox] = []
        default_syms = (
            SlotMachineEngine.SYMBOLS[0],
            SlotMachineEngine.SYMBOLS[1],
            SlotMachineEngine.SYMBOLS[2],
        )
        for sym in default_syms:
            box = _ReelBox(sym)
            self.reels.append(box)
            reels_row.addWidget(box)
        reels_row.addStretch()
        cab_layout.addLayout(reels_row)

        # Result banner
        self.banner = QLabel("Place your wager and press SPIN REELS to play.")
        self.banner.setAlignment(ALIGN_CENTER)
        self.banner.setMinimumHeight(42)
        self.banner.setStyleSheet(
            f"""
            background-color: #0D121C;
            color: {TEXT_MUTED};
            border: 1px solid #263148;
            border-radius: 10px;
            padding: 8px 14px;
            font-size: 14px;
            font-weight: 700;
            """
        )
        cab_layout.addWidget(self.banner)
        root.addWidget(cabinet)

        # Bottom Split: Bet Controls + Paytable
        bottom = QHBoxLayout()
        bottom.setSpacing(14)

        left_col = QVBoxLayout()
        left_col.setSpacing(10)
        self.bet_bar = BetControlBar(self.controller.get_balance, default_bet=25.0)
        left_col.addWidget(self.bet_bar)

        self.spin_btn = QPushButton("🎰  SPIN REELS")
        self.spin_btn.setObjectName("GoldButton")
        self.spin_btn.setMinimumHeight(48)
        self.spin_btn.setCursor(CURSOR_HAND)
        self.spin_btn.clicked.connect(self._start_spin)
        left_col.addWidget(self.spin_btn)
        bottom.addLayout(left_col, stretch=3)

        # Compact Paytable Card
        pay_card = QFrame()
        pay_card.setObjectName("GamePanel")
        pay_layout = QGridLayout(pay_card)
        pay_layout.setContentsMargins(14, 10, 14, 10)
        pay_layout.setHorizontalSpacing(14)
        pay_layout.setVerticalSpacing(4)

        pt_hdr = QLabel("PAYTABLE (3 OF A KIND)")
        pt_hdr.setStyleSheet(f"color: {GOLD_BRIGHT}; font-size: 11px; font-weight: 800; letter-spacing: 1px;")
        pay_layout.addWidget(pt_hdr, 0, 0, 1, 2)

        for idx, sym in enumerate(SlotMachineEngine.SYMBOLS, start=1):
            left = QLabel(f"{sym.glyph} {sym.glyph} {sym.glyph}  {sym.label}")
            left.setStyleSheet(f"color: {sym.color}; font-size: 12px; font-weight: 700;")
            right = QLabel(f"{sym.triple_mult:g}×")
            right.setStyleSheet(f"color: {TEXT_PRIMARY}; font-size: 12px; font-weight: 800;")
            pay_layout.addWidget(left, idx, 0)
            pay_layout.addWidget(right, idx, 1)

        pair_l = QLabel("✦ Any Matching Pair")
        pair_l.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 11px; font-weight: 600;")
        pair_r = QLabel("1.5×")
        pair_r.setStyleSheet(f"color: {EMERALD}; font-size: 12px; font-weight: 800;")
        pay_layout.addWidget(pair_l, len(SlotMachineEngine.SYMBOLS) + 1, 0)
        pay_layout.addWidget(pair_r, len(SlotMachineEngine.SYMBOLS) + 1, 1)

        bottom.addWidget(pay_card, stretch=2)
        root.addLayout(bottom)
        root.addStretch()

    def _set_banner(self, text: str, tone: str = "neutral") -> None:
        if tone == "win":
            style = (
                f"background-color: rgba(16, 185, 129, 0.16); color: #34D399; "
                f"border: 1.5px solid {EMERALD}; border-radius: 10px; padding: 8px 14px; font-size: 15px; font-weight: 800;"
            )
        elif tone == "jackpot":
            style = (
                f"background-color: rgba(245, 208, 97, 0.22); color: {GOLD_BRIGHT}; "
                f"border: 2px solid {GOLD_BRIGHT}; border-radius: 10px; padding: 8px 14px; font-size: 16px; font-weight: 900;"
            )
        elif tone == "loss":
            style = (
                f"background-color: rgba(239, 68, 68, 0.12); color: #FCA5A5; "
                f"border: 1px solid rgba(239, 68, 68, 0.4); border-radius: 10px; padding: 8px 14px; font-size: 14px; font-weight: 700;"
            )
        else:
            style = (
                f"background-color: #0D121C; color: {TEXT_MUTED}; "
                f"border: 1px solid #263148; border-radius: 10px; padding: 8px 14px; font-size: 14px; font-weight: 700;"
            )
        self.banner.setText(text)
        self.banner.setStyleSheet(style)

    def _start_spin(self) -> None:
        if self._spinning:
            return
        bet = self.bet_bar.bet_amount()
        try:
            outcome = self.controller.play_slots(bet)
        except Exception as exc:
            self._set_banner(str(exc), tone="loss")
            return

        self._spinning = True
        self._pending_outcome = outcome
        self._tick_count = 0
        self.spin_btn.setEnabled(False)
        self.bet_bar.set_controls_enabled(False)
        self._set_banner(f"Spinning for ${bet:,.2f}...", tone="neutral")
        self._spin_timer.start()

    def _on_spin_tick(self) -> None:
        self._tick_count += 1
        outcome = self._pending_outcome
        if outcome is None:
            self._spin_timer.stop()
            return

        final_reels: list[SlotSymbol] = outcome["reels"]
        stop_ticks = (10, 16, 22)

        for idx, reel_box in enumerate(self.reels):
            if self._tick_count < stop_ticks[idx]:
                rand_sym = _RNG.choice(SlotMachineEngine.SYMBOLS)
                reel_box.set_symbol(rand_sym, highlight=False, spinning=True)
            elif self._tick_count == stop_ticks[idx]:
                reel_box.set_symbol(final_reels[idx], highlight=False, spinning=False)

        if self._tick_count >= stop_ticks[-1]:
            self._spin_timer.stop()
            self._finish_spin(outcome)

    def _finish_spin(self, outcome: dict[str, Any]) -> None:
        self._spinning = False
        self.spin_btn.setEnabled(True)
        self.bet_bar.set_controls_enabled(True)

        final_reels: list[SlotSymbol] = outcome["reels"]
        won = outcome["payout"] > 0
        for idx, reel_box in enumerate(self.reels):
            reel_box.set_symbol(final_reels[idx], highlight=won, spinning=False)

        if outcome["is_jackpot"]:
            self._set_banner(
                f"✦ {outcome['label']}  —  WON ${outcome['payout']:,.2f} (+${outcome['net_profit']:,.2f}) ✦",
                tone="jackpot",
            )
        elif won:
            self._set_banner(
                f"{outcome['label']}  —  Payout: ${outcome['payout']:,.2f} (Net +${outcome['net_profit']:,.2f})",
                tone="win",
            )
        else:
            self._set_banner(
                f"{outcome['label']}  —  Lost ${outcome['bet_amount']:,.2f}",
                tone="loss",
            )

        self.controller.commit_visual_update()
