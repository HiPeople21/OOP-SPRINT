"""Interactive VIP Blackjack (21) table with custom QPainter-rendered playing cards."""

from __future__ import annotations

from typing import Any

from controllers.gambling_controller import GamblingController
from models.gambling_model import PlayingCard
from views.gambling.styles import (
    BetControlBar,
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
    QBrush,
    QColor,
    QFont,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPainter,
    QPainterPath,
    QPen,
    QPushButton,
    QRectF,
    TEXT_ANTIALIASING,
    QVBoxLayout,
    QWidget,
)


class PlayingCardWidget(QWidget):
    """Crisp custom-painted casino playing card (face-up or ornate gold card back)."""

    def __init__(
        self,
        card: PlayingCard | None = None,
        face_down: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.card = card
        self.face_down = face_down
        self.setFixedSize(92, 130)

    def paintEvent(self, _event: Any) -> None:
        p = QPainter(self)
        p.setRenderHint(ANTIALIASING)
        p.setRenderHint(TEXT_ANTIALIASING)

        rect = QRectF(3, 3, self.width() - 6, self.height() - 6)
        path = QPainterPath()
        path.addRoundedRect(rect, 11, 11)

        if self.face_down or self.card is None:
            # Royal Obsidian & Gold Card Back
            p.fillPath(path, QBrush(QColor("#141C2E")))
            p.setPen(QPen(QColor(GOLD), 2))
            p.drawPath(path)

            inner = rect.adjusted(7, 7, -7, -7)
            inner_path = QPainterPath()
            inner_path.addRoundedRect(inner, 6, 6)
            p.fillPath(inner_path, QBrush(QColor("#1B263F")))
            p.setPen(QPen(QColor("#8A6D23"), 1.2))
            p.drawPath(inner_path)

            p.setPen(QColor(GOLD_BRIGHT))
            p.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold if hasattr(QFont, "Weight") else QFont.Bold))
            p.drawText(inner, ALIGN_CENTER, "♛")
            p.end()
            return

        # Ivory Face-Up Card
        p.fillPath(path, QBrush(QColor("#F8FAFC")))
        p.setPen(QPen(QColor("#CBD5E1"), 1.5))
        p.drawPath(path)

        ink = QColor("#DC2626") if self.card.is_red else QColor("#0F172A")
        p.setPen(ink)

        bold_weight = QFont.Weight.Bold if hasattr(QFont, "Weight") else QFont.Bold
        p.setFont(QFont("Segoe UI", 13, bold_weight))
        p.drawText(QRectF(10, 8, 34, 22), f"{self.card.rank}")
        p.setFont(QFont("Segoe UI", 12))
        p.drawText(QRectF(10, 26, 26, 20), f"{self.card.suit}")

        # Large center suit emblem
        p.setFont(QFont("Segoe UI", 34, bold_weight))
        p.drawText(rect, ALIGN_CENTER, self.card.suit)

        # Bottom-right corner rank
        p.setFont(QFont("Segoe UI", 12, bold_weight))
        p.drawText(QRectF(self.width() - 36, self.height() - 30, 26, 22), ALIGN_CENTER, self.card.rank)
        p.end()


class BlackjackGameWidget(QWidget):
    """VIP 21 Blackjack table connected directly to `GamblingController`."""

    def __init__(self, controller: GamblingController, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(12)

        hdr = QHBoxLayout()
        title = QLabel("VIP BLACKJACK 21")
        title.setObjectName("SectionTitle")
        hdr.addWidget(title)
        hdr.addStretch()
        rules = QLabel("Blackjack Pays 3:2  •  Dealer Stands on 17  •  Double Down Allowed")
        rules.setObjectName("MutedLabel")
        hdr.addWidget(rules)
        root.addLayout(hdr)

        # Emerald Felt Table
        table = QFrame()
        table.setObjectName("FeltTable")
        table_layout = QVBoxLayout(table)
        table_layout.setContentsMargins(24, 18, 24, 18)
        table_layout.setSpacing(14)

        # Dealer Header + Score Badge
        dealer_hdr = QHBoxLayout()
        d_title = QLabel("DEALER HAND")
        d_title.setStyleSheet(
            f"color: {GOLD_BRIGHT}; font-size: 12px; font-weight: 800; letter-spacing: 1.5px; background: transparent;"
        )
        self.dealer_score_badge = QLabel("—")
        self.dealer_score_badge.setStyleSheet(
            "background-color: rgba(11,14,20,0.72); color: #F8FAFC; border: 1px solid #D4AF37; "
            "border-radius: 10px; padding: 3px 12px; font-size: 12px; font-weight: 800;"
        )
        dealer_hdr.addWidget(d_title)
        dealer_hdr.addSpacing(10)
        dealer_hdr.addWidget(self.dealer_score_badge)
        dealer_hdr.addStretch()
        table_layout.addLayout(dealer_hdr)

        self.dealer_cards_row = QHBoxLayout()
        self.dealer_cards_row.setSpacing(12)
        self.dealer_cards_row.addStretch()
        self.dealer_cards_row.addWidget(PlayingCardWidget(face_down=True))
        self.dealer_cards_row.addWidget(PlayingCardWidget(face_down=True))
        self.dealer_cards_row.addStretch()
        table_layout.addLayout(self.dealer_cards_row)

        # Center Status Banner
        self.status_banner = QLabel("Set your wager below and press DEAL HAND to begin.")
        self.status_banner.setAlignment(ALIGN_CENTER)
        self.status_banner.setStyleSheet(
            "background-color: rgba(11,14,20,0.75); color: #E2E8F0; border: 1px solid rgba(212,175,55,0.45); "
            "border-radius: 10px; padding: 8px 16px; font-size: 14px; font-weight: 800;"
        )
        table_layout.addWidget(self.status_banner)

        # Player Header + Score Badge
        player_hdr = QHBoxLayout()
        p_title = QLabel("YOUR HAND")
        p_title.setStyleSheet(
            f"color: {GOLD_BRIGHT}; font-size: 12px; font-weight: 800; letter-spacing: 1.5px; background: transparent;"
        )
        self.player_score_badge = QLabel("—")
        self.player_score_badge.setStyleSheet(
            "background-color: rgba(11,14,20,0.72); color: #34D399; border: 1px solid #10B981; "
            "border-radius: 10px; padding: 3px 12px; font-size: 12px; font-weight: 800;"
        )
        self.active_bet_badge = QLabel("Stake: $0.00")
        self.active_bet_badge.setStyleSheet(
            f"color: {GOLD_BRIGHT}; font-size: 12px; font-weight: 700; background: transparent;"
        )
        player_hdr.addWidget(p_title)
        player_hdr.addSpacing(10)
        player_hdr.addWidget(self.player_score_badge)
        player_hdr.addStretch()
        player_hdr.addWidget(self.active_bet_badge)
        table_layout.addLayout(player_hdr)

        self.player_cards_row = QHBoxLayout()
        self.player_cards_row.setSpacing(12)
        self.player_cards_row.addStretch()
        self.player_cards_row.addWidget(PlayingCardWidget(face_down=True))
        self.player_cards_row.addWidget(PlayingCardWidget(face_down=True))
        self.player_cards_row.addStretch()
        table_layout.addLayout(self.player_cards_row)

        root.addWidget(table, stretch=1)

        # Action Controls + Bet Bar
        controls_row = QHBoxLayout()
        controls_row.setSpacing(12)

        self.bet_bar = BetControlBar(self.controller.get_balance, default_bet=50.0)
        controls_row.addWidget(self.bet_bar, stretch=3)

        actions_frame = QFrame()
        actions_frame.setObjectName("GamePanel")
        act_layout = QVBoxLayout(actions_frame)
        act_layout.setContentsMargins(14, 12, 14, 12)
        act_layout.setSpacing(8)

        self.deal_btn = QPushButton("DEAL HAND")
        self.deal_btn.setObjectName("GoldButton")
        self.deal_btn.setCursor(CURSOR_HAND)
        self.deal_btn.clicked.connect(self._on_deal)
        act_layout.addWidget(self.deal_btn)

        play_btns = QHBoxLayout()
        play_btns.setSpacing(8)

        self.hit_btn = QPushButton("HIT")
        self.hit_btn.setObjectName("EmeraldButton")
        self.hit_btn.setCursor(CURSOR_HAND)
        self.hit_btn.setEnabled(False)
        self.hit_btn.clicked.connect(self._on_hit)
        play_btns.addWidget(self.hit_btn)

        self.stand_btn = QPushButton("STAND")
        self.stand_btn.setObjectName("ActionButton")
        self.stand_btn.setCursor(CURSOR_HAND)
        self.stand_btn.setEnabled(False)
        self.stand_btn.clicked.connect(self._on_stand)
        play_btns.addWidget(self.stand_btn)

        self.double_btn = QPushButton("DOUBLE 2×")
        self.double_btn.setObjectName("ActionButton")
        self.double_btn.setCursor(CURSOR_HAND)
        self.double_btn.setEnabled(False)
        self.double_btn.clicked.connect(self._on_double)
        play_btns.addWidget(self.double_btn)

        act_layout.addLayout(play_btns)
        controls_row.addWidget(actions_frame, stretch=2)
        root.addLayout(controls_row)

    @staticmethod
    def _clear_layout(layout: QHBoxLayout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _render_state(self, state: dict[str, Any]) -> None:
        self._clear_layout(self.dealer_cards_row)
        self.dealer_cards_row.addStretch()
        hide_hole = state["hide_dealer_hole"]
        for idx, card in enumerate(state["dealer_hand"]):
            self.dealer_cards_row.addWidget(PlayingCardWidget(card, face_down=(hide_hole and idx == 1)))
        self.dealer_cards_row.addStretch()

        self._clear_layout(self.player_cards_row)
        self.player_cards_row.addStretch()
        for card in state["player_hand"]:
            self.player_cards_row.addWidget(PlayingCardWidget(card, face_down=False))
        self.player_cards_row.addStretch()

        d_score = f"{state['dealer_total']} + ?" if hide_hole else str(state["dealer_total"])
        self.dealer_score_badge.setText(d_score)

        p_label = f"{state['player_total']} (Soft)" if state["player_soft"] else str(state["player_total"])
        self.player_score_badge.setText(p_label)
        self.active_bet_badge.setText(f"Active Stake: ${state['bet']:,.2f}")

        in_play = state["status"] == "PLAYER_TURN"
        self.deal_btn.setEnabled(not in_play)
        self.bet_bar.set_controls_enabled(not in_play)
        self.hit_btn.setEnabled(in_play)
        self.stand_btn.setEnabled(in_play)
        self.double_btn.setEnabled(bool(state["can_double"]))

        if in_play:
            self.status_banner.setText("Your move — choose HIT, STAND, or DOUBLE DOWN.")
            self.status_banner.setStyleSheet(
                "background-color: rgba(11,14,20,0.75); color: #F5D061; "
                "border: 1px solid #D4AF37; border-radius: 10px; padding: 8px 16px; font-size: 14px; font-weight: 800;"
            )
        else:
            net = state.get("net_profit", state["payout"] - state["bet"])
            if net > 0:
                color, border, bg = "#34D399", EMERALD, "rgba(16,185,129,0.22)"
                suffix = f"  —  Won ${state['payout']:,.2f} (+${net:,.2f})"
            elif abs(net) < 0.005:
                color, border, bg = GOLD_BRIGHT, GOLD, "rgba(212,175,55,0.18)"
                suffix = f"  —  Returned ${state['payout']:,.2f}"
            else:
                color, border, bg = "#FCA5A5", "#EF4444", "rgba(239,68,68,0.18)"
                suffix = f"  —  Lost ${state['bet']:,.2f}"
            self.status_banner.setText(f"{state['outcome_label']}{suffix}")
            self.status_banner.setStyleSheet(
                f"background-color: {bg}; color: {color}; border: 1.5px solid {border}; "
                f"border-radius: 10px; padding: 8px 16px; font-size: 14px; font-weight: 800;"
            )

    def _show_error(self, msg: str) -> None:
        self.status_banner.setText(msg)
        self.status_banner.setStyleSheet(
            "background-color: rgba(239,68,68,0.18); color: #FCA5A5; border: 1px solid #EF4444; "
            "border-radius: 10px; padding: 8px 16px; font-size: 13px; font-weight: 700;"
        )

    def _on_deal(self) -> None:
        try:
            state = self.controller.blackjack_deal(self.bet_bar.bet_amount())
            self._render_state(state)
        except Exception as exc:
            self._show_error(str(exc))

    def _on_hit(self) -> None:
        try:
            state = self.controller.blackjack_hit()
            self._render_state(state)
        except Exception as exc:
            self._show_error(str(exc))

    def _on_stand(self) -> None:
        try:
            state = self.controller.blackjack_stand()
            self._render_state(state)
        except Exception as exc:
            self._show_error(str(exc))

    def _on_double(self) -> None:
        try:
            state = self.controller.blackjack_double()
            self._render_state(state)
        except Exception as exc:
            self._show_error(str(exc))
