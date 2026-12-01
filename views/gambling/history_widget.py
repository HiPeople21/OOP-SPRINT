"""Pandas-powered Session Analytics & Transaction Ledger widget for the Velvet Vault."""

from __future__ import annotations

from controllers.gambling_controller import GamblingController
from views.gambling.styles import CRIMSON, EMERALD, GOLD_BRIGHT, TEXT_MUTED, TEXT_PRIMARY
from views.qt_compat import (
    ALIGN_CENTER,
    ALIGN_LEFT,
    ALIGN_RIGHT,
    ALIGN_VCENTER,
    EDIT_NONE,
    HEADER_RESIZE_CONTENTS,
    HEADER_STRETCH,
    QColor,
    QFrame,
    QHBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    SELECT_ROWS,
)


class _StatCard(QFrame):
    def __init__(self, label: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("GamePanel")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(4)

        self.title_lbl = QLabel(label.upper())
        self.title_lbl.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 10px; font-weight: 800; letter-spacing: 1px;")
        self.val_lbl = QLabel("—")
        self.val_lbl.setStyleSheet(f"color: {TEXT_PRIMARY}; font-size: 19px; font-weight: 900;")
        layout.addWidget(self.title_lbl)
        layout.addWidget(self.val_lbl)

    def set_value(self, text: str, color: str = TEXT_PRIMARY) -> None:
        self.val_lbl.setText(text)
        self.val_lbl.setStyleSheet(f"color: {color}; font-size: 19px; font-weight: 900;")


class GamblingHistoryWidget(QWidget):
    """Displays live Pandas aggregations and itemized gambling transaction history."""

    def __init__(self, controller: GamblingController, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 14, 20, 14)
        root.setSpacing(14)

        hdr = QHBoxLayout()
        title = QLabel("VAULT LEDGER & SESSION ANALYTICS")
        title.setObjectName("SectionTitle")
        hdr.addWidget(title)
        hdr.addStretch()
        sub = QLabel("Backed by Pandas & SQLite • Synchronized with Banking Invoices")
        sub.setObjectName("MutedLabel")
        hdr.addWidget(sub)
        root.addLayout(hdr)

        # KPI Cards Row
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(10)
        self.card_rounds = _StatCard("Rounds Played")
        self.card_wagered = _StatCard("Total Wagered")
        self.card_net = _StatCard("Net Profit / Loss")
        self.card_winrate = _StatCard("Win Rate")
        self.card_best = _StatCard("Biggest Win")
        for c in (
            self.card_rounds,
            self.card_wagered,
            self.card_net,
            self.card_winrate,
            self.card_best,
        ):
            kpi_row.addWidget(c)
        root.addLayout(kpi_row)

        # History Table
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["Time (UTC)", "Game", "Bank Card", "Wager", "Payout", "Net P&L", "Outcome Details"]
        )
        self.table.setEditTriggers(EDIT_NONE)
        self.table.setSelectionBehavior(SELECT_ROWS)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        hdr_view = self.table.horizontalHeader()
        for col in range(6):
            hdr_view.setSectionResizeMode(col, HEADER_RESIZE_CONTENTS)
        hdr_view.setSectionResizeMode(6, HEADER_STRETCH)
        root.addWidget(self.table, stretch=1)

    def refresh(self) -> None:
        if self.controller.customer is None:
            return
        stats = self.controller.get_session_stats()
        self.card_rounds.set_value(str(stats["rounds_played"]), GOLD_BRIGHT)
        self.card_wagered.set_value(f"${stats['total_wagered']:,.2f}", TEXT_PRIMARY)

        net = stats["net_profit"]
        net_col = EMERALD if net > 0 else (CRIMSON if net < 0 else TEXT_PRIMARY)
        net_sign = "+" if net > 0 else ("-" if net < 0 else "")
        self.card_net.set_value(f"{net_sign}${abs(net):,.2f}", net_col)
        self.card_winrate.set_value(f"{stats['win_rate']:.1f}%", "#38BDF8")
        self.card_best.set_value(f"+${stats['biggest_win']:,.2f}", EMERALD)

        df = self.controller.get_history_df()
        self.table.setRowCount(len(df))
        for row_idx, (_, rec) in enumerate(df.iterrows()):
            bet = float(rec["bet_amount"])
            payout = float(rec["payout"])
            pnl = float(rec["net_profit"])
            pnl_str = f"+${pnl:,.2f}" if pnl > 0 else (f"-${abs(pnl):,.2f}" if pnl < 0 else "$0.00")

            values = [
                str(rec["created_at"]),
                str(rec["game"]),
                str(rec["card_id"]),
                f"${bet:,.2f}",
                f"${payout:,.2f}",
                pnl_str,
                str(rec["details"]),
            ]
            for col_idx, text in enumerate(values):
                item = QTableWidgetItem(text)
                if col_idx in (3, 4, 5):
                    item.setTextAlignment(ALIGN_RIGHT | ALIGN_VCENTER)
                elif col_idx in (0, 2):
                    item.setTextAlignment(ALIGN_CENTER)
                else:
                    item.setTextAlignment(ALIGN_LEFT | ALIGN_VCENTER)

                if col_idx == 5:
                    if pnl > 0:
                        item.setForeground(QColor("#34D399"))
                    elif pnl < 0:
                        item.setForeground(QColor("#F87171"))
                    else:
                        item.setForeground(QColor(GOLD_BRIGHT))
                self.table.setItem(row_idx, col_idx, item)
