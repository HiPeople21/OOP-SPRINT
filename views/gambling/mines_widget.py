"""Interactive 5x5 Diamond Vault Mines game widget with live multiplier & instant cashout."""

from __future__ import annotations

from typing import Any

from controllers.gambling_controller import GamblingController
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
    QVBoxLayout,
    QWidget,
)


class VaultMinesGameWidget(QWidget):
    """5x5 risk-reward grid: uncover vault diamonds to climb multipliers or cash out early."""

    def __init__(self, controller: GamblingController, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self._mine_count = 3
        self._tiles: list[QPushButton] = []
        self._mine_btns: dict[int, QPushButton] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 14, 20, 14)
        root.setSpacing(12)

        hdr = QHBoxLayout()
        title = QLabel("DIAMOND VAULT MINES")
        title.setObjectName("SectionTitle")
        hdr.addWidget(title)
        hdr.addStretch()
        sub = QLabel("Uncover Diamonds to Multiply Your Stake  •  Cash Out Any Time Before Hitting a Mine")
        sub.setObjectName("MutedLabel")
        hdr.addWidget(sub)
        root.addLayout(hdr)

        body = QHBoxLayout()
        body.setSpacing(16)

        # Left Control Column
        left = QVBoxLayout()
        left.setSpacing(10)

        self.bet_bar = BetControlBar(self.controller.get_balance, default_bet=25.0)
        left.addWidget(self.bet_bar)

        # Mine Count Card
        mine_card = QFrame()
        mine_card.setObjectName("GamePanel")
        mc_layout = QVBoxLayout(mine_card)
        mc_layout.setContentsMargins(14, 12, 14, 12)
        mc_layout.setSpacing(8)

        mc_lbl = QLabel("VAULT DIFFICULTY (MINES)")
        mc_lbl.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 11px; font-weight: 800; letter-spacing: 1px;")
        mc_layout.addWidget(mc_lbl)

        mine_row = QHBoxLayout()
        mine_row.setSpacing(8)
        for count, desc in ((3, "3 Mines • Safe"), (5, "5 Mines • Bold"), (10, "10 Mines • Extreme")):
            btn = QPushButton(desc)
            btn.setCursor(CURSOR_HAND)
            btn.clicked.connect(lambda _=False, c=count: self._select_mines(c))
            self._mine_btns[count] = btn
            mine_row.addWidget(btn)
        mc_layout.addLayout(mine_row)
        self._select_mines(3)
        left.addWidget(mine_card)

        # Live Multiplier Telemetry Card
        stats_card = QFrame()
        stats_card.setObjectName("GamePanel")
        st_layout = QGridLayout(stats_card)
        st_layout.setContentsMargins(14, 12, 14, 12)
        st_layout.setSpacing(8)

        st_layout.addWidget(self._muted_lbl("CURRENT MULTIPLIER"), 0, 0)
        st_layout.addWidget(self._muted_lbl("NEXT GEM"), 0, 1)
        self.curr_mult_lbl = QLabel("1.00×")
        self.curr_mult_lbl.setStyleSheet(f"color: {GOLD_BRIGHT}; font-size: 24px; font-weight: 900;")
        self.next_mult_lbl = QLabel("1.10×")
        self.next_mult_lbl.setStyleSheet("color: #38BDF8; font-size: 24px; font-weight: 900;")
        st_layout.addWidget(self.curr_mult_lbl, 1, 0)
        st_layout.addWidget(self.next_mult_lbl, 1, 1)
        left.addWidget(stats_card)

        # Start / Cashout CTAs
        self.start_btn = QPushButton("🔓  START VAULT RUN")
        self.start_btn.setObjectName("GoldButton")
        self.start_btn.setMinimumHeight(46)
        self.start_btn.setCursor(CURSOR_HAND)
        self.start_btn.clicked.connect(self._on_start)
        left.addWidget(self.start_btn)

        self.cashout_btn = QPushButton("💰  CASH OUT ($0.00)")
        self.cashout_btn.setObjectName("EmeraldButton")
        self.cashout_btn.setMinimumHeight(46)
        self.cashout_btn.setCursor(CURSOR_HAND)
        self.cashout_btn.setEnabled(False)
        self.cashout_btn.clicked.connect(self._on_cashout)
        left.addWidget(self.cashout_btn)

        self.banner = QLabel("Select difficulty & wager, then start your vault run.")
        self.banner.setAlignment(ALIGN_CENTER)
        self.banner.setWordWrap(True)
        self.banner.setStyleSheet(
            f"background-color: #0D121C; color: {TEXT_MUTED}; border: 1px solid #263148; "
            f"border-radius: 10px; padding: 10px; font-size: 13px; font-weight: 700;"
        )
        left.addWidget(self.banner)
        left.addStretch()
        body.addLayout(left, stretch=4)

        # Right 5x5 Vault Grid
        grid_card = QFrame()
        grid_card.setObjectName("GamePanel")
        grid_card.setStyleSheet(
            f"QFrame#GamePanel {{ background-color: #101622; border: 1.5px solid {GOLD}; border-radius: 18px; }}"
        )
        grid = QGridLayout(grid_card)
        grid.setContentsMargins(20, 20, 20, 20)
        grid.setSpacing(10)

        for idx in range(25):
            tile = QPushButton("?")
            tile.setMinimumSize(70, 68)
            tile.setCursor(CURSOR_HAND)
            tile.setEnabled(False)
            tile.clicked.connect(lambda _=False, i=idx: self._on_tile_click(i))
            self._style_tile(tile, "idle")
            self._tiles.append(tile)
            grid.addWidget(tile, idx // 5, idx % 5)

        body.addWidget(grid_card, stretch=5)
        root.addLayout(body, stretch=1)

    @staticmethod
    def _muted_lbl(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 10px; font-weight: 800; letter-spacing: 1px;")
        return lbl

    def _select_mines(self, count: int) -> None:
        self._mine_count = count
        for c, btn in self._mine_btns.items():
            if c == count:
                btn.setStyleSheet(
                    f"background-color: {GOLD}; color: #0B0E14; border: 1.5px solid {GOLD_BRIGHT}; "
                    f"border-radius: 9px; padding: 7px 10px; font-size: 11px; font-weight: 900;"
                )
            else:
                btn.setStyleSheet(
                    f"background-color: #1A2336; color: {TEXT_PRIMARY}; border: 1px solid #334155; "
                    f"border-radius: 9px; padding: 7px 10px; font-size: 11px; font-weight: 700;"
                )

    @staticmethod
    def _style_tile(btn: QPushButton, mode: str) -> None:
        if mode == "hidden":
            btn.setText("❖")
            btn.setStyleSheet(
                """
                QPushButton {
                    background-color: #1C263B;
                    color: #64748B;
                    border: 1.5px solid #334155;
                    border-radius: 12px;
                    font-size: 22px;
                    font-weight: 800;
                }
                QPushButton:hover {
                    background-color: #263552;
                    border-color: #F5D061;
                    color: #F5D061;
                }
                """
            )
        elif mode == "gem":
            btn.setText("◆")
            btn.setStyleSheet(
                f"background-color: rgba(16, 185, 129, 0.22); color: #34D399; "
                f"border: 2px solid {EMERALD}; border-radius: 12px; font-size: 28px; font-weight: 900;"
            )
        elif mode == "boom":
            btn.setText("✸")
            btn.setStyleSheet(
                f"background-color: rgba(239, 68, 68, 0.35); color: #FFFFFF; "
                f"border: 2px solid {CRIMSON}; border-radius: 12px; font-size: 28px; font-weight: 900;"
            )
        elif mode == "mine_reveal":
            btn.setText("✸")
            btn.setStyleSheet(
                "background-color: rgba(239, 68, 68, 0.14); color: #F87171; "
                "border: 1px solid rgba(239, 68, 68, 0.45); border-radius: 12px; font-size: 22px; font-weight: 800;"
            )
        else:
            btn.setText("❖")
            btn.setStyleSheet(
                "background-color: #141B2B; color: #334155; border: 1px solid #1E293B; "
                "border-radius: 12px; font-size: 20px; font-weight: 700;"
            )

    def _render_state(self, state: dict[str, Any]) -> None:
        active = state["active"]
        revealed = state["revealed"]
        mines = state["mines"]
        exploded = state["exploded_tile"]

        self.curr_mult_lbl.setText(f"{state['current_multiplier']:.2f}×")
        self.next_mult_lbl.setText(f"{state['next_multiplier']:.2f}×" if active else "—")
        self.cashout_btn.setText(f"💰  CASH OUT (${state['cashout_value']:,.2f})")
        self.cashout_btn.setEnabled(bool(state["can_cashout"]))
        self.start_btn.setEnabled(not active)
        self.bet_bar.set_controls_enabled(not active)
        for btn in self._mine_btns.values():
            btn.setEnabled(not active)

        for idx, tile in enumerate(self._tiles):
            if idx == exploded:
                self._style_tile(tile, "boom")
                tile.setEnabled(False)
            elif idx in revealed:
                self._style_tile(tile, "gem")
                tile.setEnabled(False)
            elif not active and idx in mines:
                self._style_tile(tile, "mine_reveal")
                tile.setEnabled(False)
            elif active:
                self._style_tile(tile, "hidden")
                tile.setEnabled(True)
            else:
                self._style_tile(tile, "idle")
                tile.setEnabled(False)

    def _set_banner(self, text: str, tone: str = "neutral") -> None:
        styles = {
            "win": (
                f"background-color: rgba(16,185,129,0.2); color: #34D399; "
                f"border: 1.5px solid {EMERALD}; border-radius: 10px; padding: 10px; font-size: 13px; font-weight: 800;"
            ),
            "loss": (
                f"background-color: rgba(239,68,68,0.18); color: #FCA5A5; "
                f"border: 1px solid {CRIMSON}; border-radius: 10px; padding: 10px; font-size: 13px; font-weight: 800;"
            ),
            "active": (
                f"background-color: rgba(212,175,55,0.14); color: {GOLD_BRIGHT}; "
                f"border: 1px solid {GOLD}; border-radius: 10px; padding: 10px; font-size: 13px; font-weight: 700;"
            ),
            "neutral": (
                f"background-color: #0D121C; color: {TEXT_MUTED}; "
                f"border: 1px solid #263148; border-radius: 10px; padding: 10px; font-size: 13px; font-weight: 700;"
            ),
        }
        self.banner.setText(text)
        self.banner.setStyleSheet(styles[tone])

    def _on_start(self) -> None:
        try:
            state = self.controller.mines_start(self.bet_bar.bet_amount(), self._mine_count)
            self._render_state(state)
            self._set_banner(
                f"Vault unlocked! Pick safe tiles to climb the multiplier ({self._mine_count} mines hidden).",
                tone="active",
            )
        except Exception as exc:
            self._set_banner(str(exc), tone="loss")

    def _on_tile_click(self, index: int) -> None:
        try:
            state = self.controller.mines_reveal(index)
            self._render_state(state)
            ev = state.get("event")
            if ev == "GEM":
                self._set_banner(
                    f"Diamond found! Current value: ${state['cashout_value']:,.2f} ({state['current_multiplier']:.2f}×)",
                    tone="active",
                )
            elif ev == "BOOM":
                self._set_banner(
                    f"MINE DETONATED! Lost ${state['bet']:,.2f}. All hidden mines revealed.",
                    tone="loss",
                )
            elif ev == "CLEARED":
                self._set_banner(
                    f"VAULT CLEARED! Won ${state['payout']:,.2f} (+${state.get('net_profit', 0):,.2f})!",
                    tone="win",
                )
        except Exception as exc:
            self._set_banner(str(exc), tone="loss")

    def _on_cashout(self) -> None:
        try:
            state = self.controller.mines_cashout()
            self._render_state(state)
            self._set_banner(
                f"CASHED OUT AT {state['current_multiplier']:.2f}×  —  "
                f"Won ${state['payout']:,.2f} (+${state.get('net_profit', 0):,.2f})!",
                tone="win",
            )
        except Exception as exc:
            self._set_banner(str(exc), tone="loss")
