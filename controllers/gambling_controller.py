"""Gambling section MVC controller.

Manages separate bank-account authentication for the unlocked gambling vault,
active bank card selection, real-time balance queries, and atomic gameplay
coordination across all four casino mini-games (Slots, Blackjack, Roulette, Vault Mines).
"""

from __future__ import annotations

from typing import Any, Callable

import pandas as pd

from models.data_manager import DataManager
from models.gambling_model import (
    BlackjackEngine,
    GamblingModel,
    RouletteEngine,
    SlotMachineEngine,
    VaultMinesEngine,
    authenticate_bank_customer,
)


class GamblingController:
    """Coordinates gambling views with `GamblingModel`, game engines, and `DataManager`."""

    def __init__(self, data_manager: DataManager, model: GamblingModel | None = None) -> None:
        self.data_manager = data_manager
        self.model = model or GamblingModel(data_manager)

        # Authenticated gambling session state
        self.customer: dict[str, Any] | None = None
        self.active_card_id: str | None = None

        # Stateful game engines
        self.blackjack = BlackjackEngine()
        self.mines = VaultMinesEngine()

        # Optional UI observer callbacks
        self._balance_listeners: list[Callable[[float], None]] = []
        self._history_listeners: list[Callable[[], None]] = []

    # ------------------------------------------------------------------
    # Observers
    # ------------------------------------------------------------------

    def on_balance_changed(self, callback: Callable[[float], None]) -> None:
        if callback not in self._balance_listeners:
            self._balance_listeners.append(callback)

    def on_history_changed(self, callback: Callable[[], None]) -> None:
        if callback not in self._history_listeners:
            self._history_listeners.append(callback)

    def _notify_balance(self, new_balance: float) -> None:
        for cb in list(self._balance_listeners):
            cb(new_balance)

    def _notify_history(self) -> None:
        for cb in list(self._history_listeners):
            cb()

    # ------------------------------------------------------------------
    # Separate Bank Account Authentication inside the Vault Gate
    # ------------------------------------------------------------------

    def login_bank_account(self, identifier: str, password: str) -> dict[str, Any]:
        """Authenticate a real bank account to connect its live card balances to the casino."""
        ident = (identifier or "").strip()
        pw = password or ""
        if not ident or not pw:
            return {"status": "error", "message": "Enter your bank account email/name and password."}

        matches = authenticate_bank_customer(self.data_manager, ident, pw)
        if matches.empty:
            return {
                "status": "error",
                "message": "Bank account credentials not recognized. Check your email/name and password.",
            }

        customer = matches.iloc[0].to_dict()
        cards = self.model.get_customer_cards(customer["customer_id"])
        if cards.empty:
            return {
                "status": "error",
                "message": "This bank account has no active card linked to fund wagers.",
            }

        self.customer = customer
        self.active_card_id = str(cards.iloc[0]["card_id"])
        self.blackjack = BlackjackEngine()
        self.mines = VaultMinesEngine()

        balance = self.get_balance()
        self._notify_balance(balance)
        self._notify_history()
        return {
            "status": "authenticated",
            "customer": customer,
            "cards": cards.to_dict(orient="records"),
            "active_card_id": self.active_card_id,
            "balance": balance,
        }

    def logout(self) -> None:
        """End the gambling session cleanly (auto-forfeits nothing if no open round)."""
        self.customer = None
        self.active_card_id = None
        self.blackjack = BlackjackEngine()
        self.mines = VaultMinesEngine()

    def has_open_round(self) -> bool:
        return self.blackjack.status == "PLAYER_TURN" or self.mines.active

    def _require_session(self) -> tuple[Any, str]:
        if self.customer is None or not self.active_card_id:
            raise ValueError("Please sign in with your bank account first.")
        return self.customer["customer_id"], self.active_card_id

    # ------------------------------------------------------------------
    # Card & Balance Access
    # ------------------------------------------------------------------

    def get_cards(self) -> list[dict[str, Any]]:
        customer_id, _ = self._require_session()
        cards = self.model.get_customer_cards(customer_id)
        return cards.to_dict(orient="records")

    def select_card(self, card_id: str) -> float:
        if self.has_open_round():
            raise ValueError("Finish your active Blackjack or Vault Mines round before switching cards.")
        customer_id, _ = self._require_session()
        cards = self.model.get_customer_cards(customer_id)
        valid_ids = {str(cid) for cid in cards["card_id"].tolist()}
        if str(card_id) not in valid_ids:
            raise ValueError("Selected card does not belong to your account.")
        self.active_card_id = str(card_id)
        bal = self.get_balance()
        self._notify_balance(bal)
        return bal

    def get_balance(self) -> float:
        _, card_id = self._require_session()
        return self.model.get_card_balance(card_id)

    def refresh_balance(self) -> float:
        bal = self.get_balance()
        self._notify_balance(bal)
        return bal

    def get_history_df(self) -> pd.DataFrame:
        customer_id, _ = self._require_session()
        return self.model.get_history_df(customer_id=customer_id)

    def get_session_stats(self) -> dict[str, Any]:
        customer_id, _ = self._require_session()
        return self.model.get_session_stats(customer_id=customer_id)

    # ------------------------------------------------------------------
    # Game 1: Royal Slots ("Golden Vault 777")
    # ------------------------------------------------------------------

    def play_slots(self, bet_amount: float) -> dict[str, Any]:
        """Atomically debit bet, spin 3 reels, and settle winnings immediately."""
        customer_id, card_id = self._require_session()
        bet_tx = self.model.place_bet(customer_id, card_id, "Royal Slots", bet_amount)
        self._notify_balance(bet_tx["new_balance"])

        outcome = SlotMachineEngine.spin(bet_tx["stake"])
        settlement = self.model.settle_round(
            round_id=bet_tx["round_id"],
            customer_id=customer_id,
            card_id=card_id,
            payout=outcome["payout"],
            details=outcome["details"],
        )
        # Note: UI may animate reels before revealing final balance, so we return both
        # post-bet balance and post-settlement balance, and let the UI call sync or notify!
        return {
            **outcome,
            "round_id": bet_tx["round_id"],
            "bet_amount": bet_tx["stake"],
            "balance_after_bet": bet_tx["new_balance"],
            "net_profit": settlement["net_profit"],
            "new_balance": settlement["new_balance"],
        }

    def commit_visual_update(self) -> None:
        """Notify UI observers after a spin/wheel animation finishes."""
        if self.customer and self.active_card_id:
            self._notify_balance(self.get_balance())
            self._notify_history()

    # ------------------------------------------------------------------
    # Game 2: VIP Blackjack
    # ------------------------------------------------------------------

    def blackjack_deal(self, bet_amount: float) -> dict[str, Any]:
        if self.blackjack.status == "PLAYER_TURN":
            raise ValueError("Finish your current Blackjack hand before dealing a new one.")
        customer_id, card_id = self._require_session()
        bet_tx = self.model.place_bet(customer_id, card_id, "VIP Blackjack", bet_amount)
        self._notify_balance(bet_tx["new_balance"])

        state = self.blackjack.start_round(bet_tx["stake"], bet_tx["round_id"])
        if state["status"] == "FINISHED":
            settlement = self.model.settle_round(
                round_id=bet_tx["round_id"],
                customer_id=customer_id,
                card_id=card_id,
                payout=state["payout"],
                details=state["details"],
            )
            state["new_balance"] = settlement["new_balance"]
            state["net_profit"] = settlement["net_profit"]
            self._notify_balance(settlement["new_balance"])
            self._notify_history()
        else:
            state["new_balance"] = bet_tx["new_balance"]
        return state

    def blackjack_hit(self) -> dict[str, Any]:
        customer_id, card_id = self._require_session()
        state = self.blackjack.hit()
        if state["status"] == "FINISHED" and state["round_id"]:
            settlement = self.model.settle_round(
                round_id=state["round_id"],
                customer_id=customer_id,
                card_id=card_id,
                payout=state["payout"],
                details=state["details"],
            )
            state["new_balance"] = settlement["new_balance"]
            state["net_profit"] = settlement["net_profit"]
            self._notify_balance(settlement["new_balance"])
            self._notify_history()
        return state

    def blackjack_stand(self) -> dict[str, Any]:
        customer_id, card_id = self._require_session()
        state = self.blackjack.stand()
        if state["status"] == "FINISHED" and state["round_id"]:
            settlement = self.model.settle_round(
                round_id=state["round_id"],
                customer_id=customer_id,
                card_id=card_id,
                payout=state["payout"],
                details=state["details"],
            )
            state["new_balance"] = settlement["new_balance"]
            state["net_profit"] = settlement["net_profit"]
            self._notify_balance(settlement["new_balance"])
            self._notify_history()
        return state

    def blackjack_double(self) -> dict[str, Any]:
        customer_id, card_id = self._require_session()
        if not self.blackjack.state()["can_double"] or not self.blackjack.round_id:
            raise ValueError("Double down is not available right now.")
        extra = self.blackjack.bet
        tx = self.model.add_wager(self.blackjack.round_id, customer_id, card_id, extra)
        self._notify_balance(tx["new_balance"])

        state = self.blackjack.double_down(tx["stake"])
        settlement = self.model.settle_round(
            round_id=self.blackjack.round_id,
            customer_id=customer_id,
            card_id=card_id,
            payout=state["payout"],
            details=state["details"],
        )
        state["new_balance"] = settlement["new_balance"]
        state["net_profit"] = settlement["net_profit"]
        self._notify_balance(settlement["new_balance"])
        self._notify_history()
        return state

    # ------------------------------------------------------------------
    # Game 3: European Roulette ("Velvet Wheel")
    # ------------------------------------------------------------------

    def play_roulette(self, bets: dict[str, float]) -> dict[str, Any]:
        """Atomically wager the combined roulette bet slip, spin, and settle."""
        if not bets:
            raise ValueError("Place at least one bet on the roulette table before spinning.")
        customer_id, card_id = self._require_session()
        total_stake = round(sum(float(v) for v in bets.values()), 2)

        bet_tx = self.model.place_bet(customer_id, card_id, "European Roulette", total_stake)
        self._notify_balance(bet_tx["new_balance"])

        outcome = RouletteEngine.spin(bets)
        settlement = self.model.settle_round(
            round_id=bet_tx["round_id"],
            customer_id=customer_id,
            card_id=card_id,
            payout=outcome["payout"],
            details=outcome["details"],
        )
        return {
            **outcome,
            "round_id": bet_tx["round_id"],
            "balance_after_bet": bet_tx["new_balance"],
            "net_profit": settlement["net_profit"],
            "new_balance": settlement["new_balance"],
        }

    # ------------------------------------------------------------------
    # Game 4: Diamond Vault Mines (5x5 Grid)
    # ------------------------------------------------------------------

    def mines_start(self, bet_amount: float, mine_count: int) -> dict[str, Any]:
        if self.mines.active:
            raise ValueError("Finish or cash out your current Vault Mines board first.")
        customer_id, card_id = self._require_session()
        bet_tx = self.model.place_bet(customer_id, card_id, "Vault Mines", bet_amount)
        self._notify_balance(bet_tx["new_balance"])

        state = self.mines.start_round(bet_tx["stake"], mine_count, bet_tx["round_id"])
        state["new_balance"] = bet_tx["new_balance"]
        return state

    def mines_reveal(self, index: int) -> dict[str, Any]:
        customer_id, card_id = self._require_session()
        state = self.mines.reveal_tile(index)
        event = state.get("event")
        if event in ("BOOM", "CLEARED") and state["round_id"]:
            settlement = self.model.settle_round(
                round_id=state["round_id"],
                customer_id=customer_id,
                card_id=card_id,
                payout=state["payout"],
                details=state["details"],
            )
            state["new_balance"] = settlement["new_balance"]
            state["net_profit"] = settlement["net_profit"]
            self._notify_balance(settlement["new_balance"])
            self._notify_history()
        return state

    def mines_cashout(self) -> dict[str, Any]:
        customer_id, card_id = self._require_session()
        state = self.mines.cash_out()
        settlement = self.model.settle_round(
            round_id=state["round_id"],
            customer_id=customer_id,
            card_id=card_id,
            payout=state["payout"],
            details=state["details"],
        )
        state["new_balance"] = settlement["new_balance"]
        state["net_profit"] = settlement["net_profit"]
        self._notify_balance(settlement["new_balance"])
        self._notify_history()
        return state
