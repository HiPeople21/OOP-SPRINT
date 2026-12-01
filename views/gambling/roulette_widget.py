"""Interactive European Roulette ('Velvet Wheel') with custom QPainter wheel animation."""

from __future__ import annotations

import math
from typing import Any

from controllers.gambling_controller import GamblingController
from models.gambling_model import RouletteEngine
from views.gambling.styles import (
    CRIMSON,
    EMERALD,
    GOLD,
    GOLD_BRIGHT,
    TEXT_MUTED,
    TEXT_PRIMARY,
)
from views.qt_compat import (
    ALIGN_CENTER,
    ANTIALIASING,
    CURSOR_HAND,
    NO_PEN,
    QBrush,
    QColor,
    QFont,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPainter,
    QPen,
    QPointF,
    QPushButton,
    QRectF,
    QSpinBox,
    QTimer,
    TEXT_ANTIALIASING,
    QVBoxLayout,
    QWidget,
)


class RouletteWheelCanvas(QWidget):
    """Custom QPainter European single-zero roulette wheel with smooth eased ball spin."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(280, 280)
        self._wheel_angle = 0.0
        self._ball_angle = -90.0
        self._ball_radius_ratio = 0.84
        self._highlight_number: int | None = None

        self._anim_step = 0
        self._anim_total = 70
        self._start_wheel = 0.0
        self._target_wheel = 0.0
        self._start_ball = -90.0
        self._target_ball = -90.0
        self._on_done: Any = None

        self._timer = QTimer(self)
        self._timer.setInterval(26)
        self._timer.timeout.connect(self._tick)

    def spin_to_index(self, wheel_index: int, winning_number: int, on_done: Any) -> None:
        self._highlight_number = None
        self._on_done = on_done
        self._anim_step = 0
        self._anim_total = 68

        pocket_deg = 360.0 / len(RouletteEngine.WHEEL_ORDER)
        self._start_wheel = self._wheel_angle % 360.0
        # Wheel spins clockwise ~3 full turns
        self._target_wheel = self._start_wheel + 1080.0 + (wheel_index * 7.0)

        # Compute exact world angle of the winning pocket at the end of wheel rotation
        # Pocket `i` center is at angle (wheel_angle + i * pocket_deg - 90)
        final_pocket_angle = self._target_wheel + (wheel_index * pocket_deg) - 90.0

        self._start_ball = self._ball_angle
        # Ball orbits counter-clockwise ~5 full turns and lands right in the pocket
        turns = math.floor((self._start_ball - final_pocket_angle) / 360.0)
        self._target_ball = final_pocket_angle - 360.0 * (5 - turns)
        self._pending_number = winning_number
        self._timer.start()

    def _tick(self) -> None:
        self._anim_step += 1
        t = min(1.0, self._anim_step / self._anim_total)
        # Cubic ease-out for wheel, quartic ease-out for ball settling into pocket
        w_ease = 1.0 - (1.0 - t) ** 3
        b_ease = 1.0 - (1.0 - t) ** 4

        self._wheel_angle = self._start_wheel + (self._target_wheel - self._start_wheel) * w_ease
        self._ball_angle = self._start_ball + (self._target_ball - self._start_ball) * b_ease
        # Ball drops from outer track (0.88) into pocket ring (0.68) near end of spin
        drop_t = max(0.0, (t - 0.55) / 0.45)
        self._ball_radius_ratio = 0.88 - 0.20 * (drop_t ** 2)

        self.update()
        if self._anim_step >= self._anim_total:
            self._timer.stop()
            self._highlight_number = self._pending_number
            self.update()
            if callable(self._on_done):
                cb = self._on_done
                self._on_done = None
                cb()

    def paintEvent(self, _event: Any) -> None:
        p = QPainter(self)
        p.setRenderHint(ANTIALIASING)
        p.setRenderHint(TEXT_ANTIALIASING)

        size = min(self.width(), self.height()) - 14
        cx, cy = self.width() / 2.0, self.height() / 2.0
        radius = size / 2.0

        # Outer Mahogany & Gold Rim
        p.setPen(QPen(QColor(GOLD), 3.0))
        p.setBrush(QBrush(QColor("#1A1410")))
        p.drawEllipse(QPointF(cx, cy), radius, radius)

        inner_r = radius * 0.89
        p.setPen(QPen(QColor("#6E561C"), 1.5))
        p.setBrush(QBrush(QColor("#0D121C")))
        p.drawEllipse(QPointF(cx, cy), inner_r, inner_r)

        # Draw 37 European Wheel Pockets
        n = len(RouletteEngine.WHEEL_ORDER)
        pocket_deg = 360.0 / n
        wheel_r = radius * 0.82
        wheel_rect = QRectF(cx - wheel_r, cy - wheel_r, wheel_r * 2, wheel_r * 2)

        bold_weight = QFont.Weight.Bold if hasattr(QFont, "Weight") else QFont.Bold
        p.setFont(QFont("Segoe UI", max(7, int(radius * 0.068)), bold_weight))

        for i, num in enumerate(RouletteEngine.WHEEL_ORDER):
            # Qt drawPie uses counter-clockwise 1/16th degrees from 3 o'clock; convert clockwise degrees
            center_deg = self._wheel_angle + i * pocket_deg - 90.0
            start_qt = int((-(center_deg + pocket_deg / 2.0)) * 16)
            span_qt = int(pocket_deg * 16)

            col = RouletteEngine.number_color(num)
            if col == "green":
                fill = QColor("#0E8A58")
            elif col == "red":
                fill = QColor("#B91C1C")
            else:
                fill = QColor("#111827")

            if self._highlight_number == num:
                fill = fill.lighter(150)

            p.setBrush(QBrush(fill))
            p.setPen(QPen(QColor("#8A6D23"), 0.8))
            p.drawPie(wheel_rect, start_qt, span_qt)

            # Pocket number label
            rad = math.radians(center_deg)
            tx = cx + math.cos(rad) * (wheel_r * 0.86)
            ty = cy + math.sin(rad) * (wheel_r * 0.86)
            p.setPen(QColor("#F8FAFC"))
            p.drawText(QRectF(tx - 11, ty - 8, 22, 16), ALIGN_CENTER, str(num))

        # Inner Gold Turret Hub
        hub_r = radius * 0.48
        p.setBrush(QBrush(QColor("#111827")))
        p.setPen(QPen(QColor(GOLD), 2.5))
        p.drawEllipse(QPointF(cx, cy), hub_r, hub_r)

        # Center Display (Winning Number or Emblem)
        if self._highlight_number is not None:
            col = RouletteEngine.number_color(self._highlight_number)
            badge_col = "#10B981" if col == "green" else ("#EF4444" if col == "red" else "#E2E8F0")
            p.setPen(QColor(badge_col))
            p.setFont(QFont("Segoe UI", max(18, int(radius * 0.22)), bold_weight))
            p.drawText(QRectF(cx - hub_r, cy - hub_r, hub_r * 2, hub_r * 2), ALIGN_CENTER, str(self._highlight_number))
        else:
            p.setPen(QColor(GOLD_BRIGHT))
            p.setFont(QFont("Segoe UI", max(14, int(radius * 0.16)), bold_weight))
            p.drawText(QRectF(cx - hub_r, cy - hub_r, hub_r * 2, hub_r * 2), ALIGN_CENTER, "♛")

        # Ivory Ball
        ball_rad = math.radians(self._ball_angle)
        bx = cx + math.cos(ball_rad) * (radius * self._ball_radius_ratio)
        by = cy + math.sin(ball_rad) * (radius * self._ball_radius_ratio)
        p.setPen(NO_PEN)
        p.setBrush(QBrush(QColor("#FFFFFF")))
        p.drawEllipse(QPointF(bx, by), max(4.5, radius * 0.045), max(4.5, radius * 0.045))
        p.end()


class RouletteGameWidget(QWidget):
    """Interactive European Roulette screen with multi-bet felt and custom wheel."""

    def __init__(self, controller: GamblingController, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self._chip_value = 25.0
        self._bets: dict[str, float] = {}
        self._spinning = False
        self._recent_numbers: list[int] = []
        self._bet_buttons: dict[str, QPushButton] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 14, 20, 14)
        root.setSpacing(12)

        # Header
        hdr = QHBoxLayout()
        title = QLabel("VELVET WHEEL — EUROPEAN ROULETTE")
        title.setObjectName("SectionTitle")
        hdr.addWidget(title)
        hdr.addStretch()
        self.recent_lbl = QLabel("Recent spins: —")
        self.recent_lbl.setObjectName("MutedLabel")
        hdr.addWidget(self.recent_lbl)
        root.addLayout(hdr)

        # Main horizontal layout: Wheel (Left) + Felt & Controls (Right)
        body = QHBoxLayout()
        body.setSpacing(16)

        # Left Wheel Card
        wheel_card = QFrame()
        wheel_card.setObjectName("GamePanel")
        wc_layout = QVBoxLayout(wheel_card)
        wc_layout.setContentsMargins(16, 14, 16, 14)
        wc_layout.setSpacing(10)

        self.wheel = RouletteWheelCanvas()
        wc_layout.addWidget(self.wheel, stretch=1)

        self.result_banner = QLabel("Click any felt zone to place chips, then spin!")
        self.result_banner.setAlignment(ALIGN_CENTER)
        self.result_banner.setWordWrap(True)
        self.result_banner.setStyleSheet(
            f"background-color: #0D121C; color: {TEXT_MUTED}; border: 1px solid #263148; "
            f"border-radius: 10px; padding: 8px 10px; font-size: 13px; font-weight: 700;"
        )
        wc_layout.addWidget(self.result_banner)
        body.addWidget(wheel_card, stretch=4)

        # Right Betting Felt & Controls
        right_col = QVBoxLayout()
        right_col.setSpacing(10)

        # Chip Denomination Selector
        chip_bar = QFrame()
        chip_bar.setObjectName("GamePanel")
        cb_layout = QHBoxLayout(chip_bar)
        cb_layout.setContentsMargins(12, 10, 12, 10)
        cb_layout.setSpacing(8)

        cb_lbl = QLabel("CHIP VALUE:")
        cb_lbl.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 11px; font-weight: 800; letter-spacing: 1px;")
        cb_layout.addWidget(cb_lbl)

        self._chip_btns: dict[float, QPushButton] = {}
        for val in (5.0, 25.0, 100.0, 250.0):
            btn = QPushButton(f"${int(val)}")
            btn.setCursor(CURSOR_HAND)
            btn.clicked.connect(lambda _=False, v=val: self._select_chip(v))
            self._chip_btns[val] = btn
            cb_layout.addWidget(btn)
        cb_layout.addStretch()
        self._select_chip(25.0)
        right_col.addWidget(chip_bar)

        # Betting Felt
        felt = QFrame()
        felt.setObjectName("FeltTable")
        felt_layout = QVBoxLayout(felt)
        felt_layout.setContentsMargins(16, 14, 16, 14)
        felt_layout.setSpacing(10)

        felt_title = QLabel("CLICK ZONES TO STACK CHIPS")
        felt_title.setStyleSheet(
            f"color: {GOLD_BRIGHT}; font-size: 11px; font-weight: 800; letter-spacing: 1.5px; background: transparent;"
        )
        felt_layout.addWidget(felt_title)

        grid = QGridLayout()
        grid.setSpacing(8)

        outside_specs = [
            ("red", "RED (2×)", "#B91C1C", 0, 0),
            ("black", "BLACK (2×)", "#111827", 0, 1),
            ("even", "EVEN (2×)", "#1E293B", 1, 0),
            ("odd", "ODD (2×)", "#1E293B", 1, 1),
            ("low", "1 – 18 (2×)", "#1E293B", 2, 0),
            ("high", "19 – 36 (2×)", "#1E293B", 2, 1),
            ("dozen_1", "1st 12 (3×)", "#163B50", 3, 0),
            ("dozen_2", "2nd 12 (3×)", "#163B50", 3, 1),
            ("dozen_3", "3rd 12 (3×)", "#163B50", 4, 0),
            ("straight:0", "GREEN 0 (36×)", "#0E7A4D", 4, 1),
        ]
        for key, label, bg, r, c in outside_specs:
            btn = QPushButton(label)
            btn.setCursor(CURSOR_HAND)
            btn.setMinimumHeight(40)
            btn.setProperty("base_label", label)
            btn.setProperty("base_bg", bg)
            btn.clicked.connect(lambda _=False, k=key: self._add_bet(k))
            self._bet_buttons[key] = btn
            self._style_felt_btn(btn, 0.0)
            grid.addWidget(btn, r, c)

        felt_layout.addLayout(grid)

        # Straight-Up Number Picker Row
        straight_row = QHBoxLayout()
        straight_row.setSpacing(8)
        sn_lbl = QLabel("Straight Number (36×):")
        sn_lbl.setStyleSheet("color: #E2E8F0; font-size: 12px; font-weight: 700; background: transparent;")
        straight_row.addWidget(sn_lbl)

        self.straight_spin = QSpinBox()
        self.straight_spin.setRange(0, 36)
        self.straight_spin.setValue(17)
        self.straight_spin.setMinimumWidth(68)
        self.straight_spin.setStyleSheet(
            "background-color: #0D121C; color: #F5D061; border: 1px solid #D4AF37; border-radius: 8px; padding: 5px 8px; font-weight: 800;"
        )
        straight_row.addWidget(self.straight_spin)

        add_straight_btn = QPushButton("+ Bet Number")
        add_straight_btn.setObjectName("ChipButton")
        add_straight_btn.setCursor(CURSOR_HAND)
        add_straight_btn.clicked.connect(
            lambda: self._add_bet(f"straight:{self.straight_spin.value()}")
        )
        straight_row.addWidget(add_straight_btn)
        straight_row.addStretch()
        felt_layout.addLayout(straight_row)

        right_col.addWidget(felt, stretch=1)

        # Bet Slip & Spin Bar
        slip = QFrame()
        slip.setObjectName("GamePanel")
        slip_layout = QVBoxLayout(slip)
        slip_layout.setContentsMargins(14, 10, 14, 10)
        slip_layout.setSpacing(8)

        self.slip_summary = QLabel("Active Slip: None  •  Total Wager: $0.00")
        self.slip_summary.setWordWrap(True)
        self.slip_summary.setStyleSheet(f"color: {GOLD_BRIGHT}; font-size: 12px; font-weight: 700;")
        slip_layout.addWidget(self.slip_summary)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self.clear_btn = QPushButton("CLEAR BETS")
        self.clear_btn.setObjectName("ActionButton")
        self.clear_btn.setCursor(CURSOR_HAND)
        self.clear_btn.clicked.connect(self._clear_bets)
        btn_row.addWidget(self.clear_btn)

        self.spin_btn = QPushButton("🎡  SPIN WHEEL")
        self.spin_btn.setObjectName("GoldButton")
        self.spin_btn.setMinimumHeight(44)
        self.spin_btn.setCursor(CURSOR_HAND)
        self.spin_btn.clicked.connect(self._spin_wheel)
        btn_row.addWidget(self.spin_btn, stretch=2)

        slip_layout.addLayout(btn_row)
        right_col.addWidget(slip)

        body.addLayout(right_col, stretch=5)
        root.addLayout(body, stretch=1)

    def _select_chip(self, value: float) -> None:
        self._chip_value = value
        for val, btn in self._chip_btns.items():
            if val == value:
                btn.setStyleSheet(
                    f"background-color: {GOLD}; color: #0B0E14; border: 1.5px solid {GOLD_BRIGHT}; "
                    f"border-radius: 9px; padding: 6px 12px; font-size: 12px; font-weight: 900;"
                )
            else:
                btn.setStyleSheet(
                    f"background-color: #1A2336; color: {TEXT_PRIMARY}; border: 1px solid #334155; "
                    f"border-radius: 9px; padding: 6px 12px; font-size: 12px; font-weight: 700;"
                )

    def _style_felt_btn(self, btn: QPushButton, stake: float) -> None:
        base_bg = btn.property("base_bg")
        base_label = btn.property("base_label")
        if stake > 0:
            btn.setText(f"{base_label}  •  ${stake:,.0f}")
            btn.setStyleSheet(
                f"background-color: {base_bg}; color: {GOLD_BRIGHT}; border: 2px solid {GOLD_BRIGHT}; "
                f"border-radius: 9px; font-size: 12px; font-weight: 900;"
            )
        else:
            btn.setText(base_label)
            btn.setStyleSheet(
                f"background-color: {base_bg}; color: #F8FAFC; border: 1px solid rgba(255,255,255,0.22); "
                f"border-radius: 9px; font-size: 12px; font-weight: 700;"
            )

    def _add_bet(self, key: str) -> None:
        if self._spinning:
            return
        self._bets[key] = round(self._bets.get(key, 0.0) + self._chip_value, 2)
        if key in self._bet_buttons:
            self._style_felt_btn(self._bet_buttons[key], self._bets[key])
        self._refresh_slip()

    def _clear_bets(self) -> None:
        if self._spinning:
            return
        self._bets.clear()
        for btn in self._bet_buttons.values():
            self._style_felt_btn(btn, 0.0)
        self._refresh_slip()

    def _refresh_slip(self) -> None:
        if not self._bets:
            self.slip_summary.setText("Active Slip: None  •  Total Wager: $0.00")
            return
        total = sum(self._bets.values())
        parts = [f"{k.replace('straight:', '#').upper()} (${v:,.0f})" for k, v in self._bets.items()]
        self.slip_summary.setText(f"Active Slip: {', '.join(parts)}  •  Total: ${total:,.2f}")

    def _spin_wheel(self) -> None:
        if self._spinning:
            return
        try:
            outcome = self.controller.play_roulette(dict(self._bets))
        except Exception as exc:
            self.result_banner.setText(str(exc))
            self.result_banner.setStyleSheet(
                "background-color: rgba(239,68,68,0.16); color: #FCA5A5; border: 1px solid #EF4444; "
                "border-radius: 10px; padding: 8px 10px; font-size: 13px; font-weight: 700;"
            )
            return

        self._spinning = True
        self.spin_btn.setEnabled(False)
        self.clear_btn.setEnabled(False)
        self.result_banner.setText(f"No more bets! Wheel spinning (${outcome['total_bet']:,.2f} wagered)...")
        self.result_banner.setStyleSheet(
            f"background-color: #0D121C; color: {GOLD_BRIGHT}; border: 1px solid {GOLD}; "
            f"border-radius: 10px; padding: 8px 10px; font-size: 13px; font-weight: 700;"
        )

        self.wheel.spin_to_index(
            outcome["wheel_index"],
            outcome["number"],
            on_done=lambda: self._on_wheel_stopped(outcome),
        )

    def _on_wheel_stopped(self, outcome: dict[str, Any]) -> None:
        self._spinning = False
        self.spin_btn.setEnabled(True)
        self.clear_btn.setEnabled(True)

        num = outcome["number"]
        color = outcome["color"].upper()
        self._recent_numbers.insert(0, num)
        self._recent_numbers = self._recent_numbers[:10]
        self.recent_lbl.setText(
            "Recent spins:  " + "  •  ".join(str(n) for n in self._recent_numbers)
        )

        if outcome["payout"] > 0:
            net = outcome["net_profit"]
            sign = "+" if net >= 0 else "-"
            self.result_banner.setText(
                f"LANDED ON {num} ({color})  —  Payout ${outcome['payout']:,.2f} (Net {sign}${abs(net):,.2f})"
            )
            self.result_banner.setStyleSheet(
                f"background-color: rgba(16,185,129,0.2); color: #34D399; border: 1.5px solid {EMERALD}; "
                f"border-radius: 10px; padding: 8px 10px; font-size: 13px; font-weight: 800;"
            )
        else:
            self.result_banner.setText(
                f"LANDED ON {num} ({color})  —  No winning bets (-${outcome['total_bet']:,.2f})"
            )
            self.result_banner.setStyleSheet(
                f"background-color: rgba(239,68,68,0.16); color: #FCA5A5; border: 1px solid {CRIMSON}; "
                f"border-radius: 10px; padding: 8px 10px; font-size: 13px; font-weight: 700;"
            )

        self.controller.commit_visual_update()
