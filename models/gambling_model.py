"""Gambling domain model, atomic banking transaction ledger, and casino game engines.

Built on top of the existing SQLite + Pandas banking architecture (`models.utils` and
`models.data_manager.DataManager`). All balance debits and credits execute atomically
inside SQLite `BEGIN IMMEDIATE` transactions, record audit entries in both the existing
`invoices` table and the `gambling_history` table, and synchronize `DataManager`.
"""

from __future__ import annotations

import hashlib
import hmac
import math
import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import pandas as pd

from .data_manager import DataManager
from .utils import get_conn, load_table, match_id

# Secret code entered in the existing banking login screen to unlock the hidden casino gate.
SECRET_ACCESS_CODE = "777VAULT"

MIN_BET = 1.00
MAX_BET = 100_000.00

GAMBLING_HISTORY_TABLE = "gambling_history"
GAMBLING_HISTORY_COLUMNS = [
    "round_id",
    "customer_id",
    "card_id",
    "game",
    "bet_amount",
    "payout",
    "net_profit",
    "details",
    "created_at",
]

_RNG = secrets.SystemRandom()


def is_secret_access_code(username: str, password: str) -> bool:
    """Return True if the user entered the secret gambling access code in login fields."""
    u = (username or "").strip().upper()
    p = (password or "").strip().upper()
    return u == SECRET_ACCESS_CODE or p == SECRET_ACCESS_CODE


def _round_money(value: float) -> float:
    return round(float(value) + 1e-12, 2)


def _validate_positive_amount(amount: float, label: str = "Amount") -> float:
    if not isinstance(amount, (int, float)) or not math.isfinite(amount):
        raise ValueError(f"{label} must be a valid finite number.")
    rounded = _round_money(amount)
    if rounded < MIN_BET:
        raise ValueError(f"{label} must be at least ${MIN_BET:,.2f}.")
    if rounded > MAX_BET:
        raise ValueError(f"{label} cannot exceed ${MAX_BET:,.2f}.")
    return rounded


def hash_bank_password(password: str) -> str:
    """Hash a password using the same PBKDF2-SHA256 format as `controllers.LoginController`."""
    salt = secrets.token_bytes(16)
    hashed = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 600000)
    return salt.hex() + "$" + hashed.hex()


def verify_bank_password(password: str, stored_password: str) -> bool:
    """Verify either PBKDF2-hashed passwords (`salt$hash`) or legacy plaintext passwords."""
    if not isinstance(stored_password, str) or not stored_password:
        return False
    if "$" in stored_password:
        try:
            salt_hex, hash_hex = stored_password.split("$", 1)
            salt = bytes.fromhex(salt_hex)
            hashed = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 600000)
            return hmac.compare_digest(hashed.hex(), hash_hex)
        except (ValueError, TypeError):
            return False
    return hmac.compare_digest(str(password), stored_password)


def authenticate_bank_customer(
    data_manager: DataManager,
    identifier: str,
    password: str,
) -> pd.DataFrame:
    """Authenticate a customer by user_id, customer_id, email, full name, or first name."""
    data_manager.load()
    df = data_manager.customers
    if df.empty:
        return df.iloc[0:0].reset_index(drop=True)

    ident = str(identifier).strip()
    ident_lower = ident.lower()

    names = df["name"].fillna("").astype(str).str.strip()
    surnames = df["surname"].fillna("").astype(str).str.strip()
    full_names = (names + " " + surnames).str.strip().str.lower()
    emails = df["email"].fillna("").astype(str).str.strip().str.lower()
    user_ids = df["user_id"].fillna("").astype(str).str.strip().str.replace(r"\.0$", "", regex=True).str.lower()
    cust_ids = df["customer_id"].fillna("").astype(str).str.strip().str.replace(r"\.0$", "", regex=True).str.lower()

    id_match = (
        user_ids.eq(ident_lower)
        | cust_ids.eq(ident_lower)
        | emails.eq(ident_lower)
        | full_names.eq(ident_lower)
        | names.str.lower().eq(ident_lower)
    )
    candidates = df.loc[id_match]
    if candidates.empty:
        return df.iloc[0:0].reset_index(drop=True)

    pw_mask = candidates["password"].fillna("").astype(str).apply(
        lambda stored: verify_bank_password(password, stored)
    )
    return candidates.loc[pw_mask].reset_index(drop=True)


def ensure_demo_data(data_manager: DataManager) -> None:
    """Seed initial demo bank customers, users, and funded cards if the database is empty."""
    data_manager.load()
    if not data_manager.customers.empty:
        return

    # Demo customer 1: Alice Sterling (User ID 1001, PBKDF2-hashed password & 11-digit phone)
    alice = data_manager.add_customer(
        name="Alice",
        surname="Sterling",
        city="London",
        email="alice@bank.com",
        phone="07123456789",
        password=hash_bank_password("alice123"),
        user_id=1001,
    )
    alice_id = alice["customer_id"]
    if data_manager.get_user("alice").empty:
        data_manager.add_user("alice", "alice123", "Customer")
    if data_manager.get_user("admin").empty:
        data_manager.add_user("admin", "admin123", "Admin")
    data_manager.add_card(
        customer_id=alice_id,
        card_type="Platinum Debit",
        card_id="4532-8810-4421",
        balance=5000.00,
    )
    data_manager.add_card(
        customer_id=alice_id,
        card_type="Vault Savings",
        card_id="4532-8810-9902",
        balance=12500.00,
    )

    # Demo customer 2: Bob Mercer (User ID 1002)
    bob = data_manager.add_customer(
        name="Bob",
        surname="Mercer",
        city="Manchester",
        email="bob@bank.com",
        phone="07987654321",
        password=hash_bank_password("bob12345"),
        user_id=1002,
    )
    bob_id = bob["customer_id"]
    if data_manager.get_user("bob").empty:
        data_manager.add_user("bob", "bob12345", "Customer")
    data_manager.add_card(
        customer_id=bob_id,
        card_type="Standard Debit",
        card_id="4916-3302-1188",
        balance=1500.00,
    )

    data_manager.save()


# ---------------------------------------------------------------------------
# GamblingModel: Atomic SQLite Ledger + Pandas Analytics
# ---------------------------------------------------------------------------


class GamblingModel:
    """Handles secure, atomic bank balance updates and Pandas-backed gambling analytics."""

    def __init__(self, data_manager: DataManager) -> None:
        self.data_manager = data_manager
        self.db_path = data_manager.db_path
        self._ensure_schema()

    def _ensure_schema(self) -> None:
        conn = get_conn(self.db_path)
        try:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS gambling_rounds (
                       round_id TEXT PRIMARY KEY,
                       customer_id TEXT NOT NULL,
                       card_id TEXT NOT NULL,
                       game TEXT NOT NULL,
                       stake REAL NOT NULL CHECK (stake > 0),
                       status TEXT NOT NULL DEFAULT 'OPEN',
                       created_at TEXT NOT NULL
                   )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS gambling_history (
                       round_id TEXT PRIMARY KEY,
                       customer_id TEXT NOT NULL,
                       card_id TEXT NOT NULL,
                       game TEXT NOT NULL,
                       bet_amount REAL NOT NULL,
                       payout REAL NOT NULL,
                       net_profit REAL NOT NULL,
                       details TEXT NOT NULL,
                       created_at TEXT NOT NULL
                   )"""
            )
            # Ensure invoices table exists in case DB was freshly initialized
            conn.execute(
                """CREATE TABLE IF NOT EXISTS invoices (
                       transaction_id TEXT,
                       card_id TEXT,
                       amount REAL,
                       amount_paid REAL,
                       transaction_type TEXT,
                       fraud_flag INTEGER
                   )"""
            )
            # Ensure cards table has balance column if table exists
            cards_exists = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='cards'"
            ).fetchone()
            if cards_exists:
                cols = {row[1] for row in conn.execute("PRAGMA table_info(cards)")}
                if "balance" not in cols:
                    conn.execute("ALTER TABLE cards ADD COLUMN balance REAL NOT NULL DEFAULT 0")
            conn.commit()
        finally:
            conn.close()

    def get_customer_cards(self, customer_id: int | str) -> pd.DataFrame:
        """Reload and return all cards owned by customer_id."""
        self.data_manager.load()
        cards = self.data_manager.get_cards(customer_id=customer_id)
        if not cards.empty:
            cards = cards.copy()
            cards["balance"] = pd.to_numeric(cards["balance"], errors="coerce").fillna(0.0)
        return cards

    def get_card_balance(self, card_id: int | str) -> float:
        """Return live card balance directly from SQLite."""
        conn = get_conn(self.db_path)
        try:
            row = conn.execute(
                "SELECT CAST(balance AS REAL) FROM cards WHERE CAST(card_id AS TEXT) = ?",
                (str(card_id),),
            ).fetchone()
            if row is None:
                raise ValueError(f"Card {card_id!r} not found.")
            return _round_money(row[0] or 0.0)
        finally:
            conn.close()

    def _insert_invoice_tx(
        self,
        conn: Any,
        card_id: int | str,
        amount: float,
        amount_paid: float,
        transaction_type: str,
        prefix: str = "GMB",
    ) -> str:
        tx_id = f"{prefix}-{uuid.uuid4().hex[:8].upper()}"
        conn.execute(
            """INSERT INTO invoices
                   (transaction_id, card_id, amount, amount_paid, transaction_type, fraud_flag)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (tx_id, str(card_id), float(amount), float(amount_paid), transaction_type, 0),
        )
        return tx_id

    def place_bet(
        self,
        customer_id: int | str,
        card_id: int | str,
        game: str,
        amount: float,
        round_id: str | None = None,
    ) -> dict[str, Any]:
        """Atomically verify ownership & funds, debit card, record invoice, and open round."""
        stake = _validate_positive_amount(amount, "Bet")
        rid = round_id or f"RND-{uuid.uuid4().hex[:12].upper()}"
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

        conn = get_conn(self.db_path)
        try:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                """SELECT CAST(customer_id AS TEXT), CAST(balance AS REAL)
                   FROM cards WHERE CAST(card_id AS TEXT) = ?""",
                (str(card_id),),
            ).fetchone()
            if row is None:
                raise ValueError("Selected bank card was not found.")
            owner_id, current_balance = row[0], float(row[1] or 0.0)
            if str(owner_id) != str(customer_id):
                raise ValueError("Security error: card does not belong to the authenticated customer.")
            if current_balance + 1e-9 < stake:
                raise ValueError(
                    f"Insufficient balance. Available: ${current_balance:,.2f}, Required: ${stake:,.2f}."
                )

            new_balance = _round_money(current_balance - stake)
            cur = conn.execute(
                """UPDATE cards
                   SET balance = ?
                   WHERE CAST(card_id AS TEXT) = ? AND CAST(balance AS REAL) + 1e-9 >= ?""",
                (new_balance, str(card_id), stake),
            )
            if cur.rowcount != 1:
                raise ValueError("Insufficient funds or concurrent modification detected.")

            conn.execute(
                """INSERT INTO gambling_rounds
                       (round_id, customer_id, card_id, game, stake, status, created_at)
                   VALUES (?, ?, ?, ?, ?, 'OPEN', ?)""",
                (rid, str(customer_id), str(card_id), game, stake, now),
            )
            self._insert_invoice_tx(conn, card_id, stake, 0.0, "Withdrawal", prefix="GMB-BET")
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

        self.data_manager.load()
        return {"round_id": rid, "stake": stake, "new_balance": new_balance}

    def add_wager(
        self,
        round_id: str,
        customer_id: int | str,
        card_id: int | str,
        extra_amount: float,
    ) -> dict[str, Any]:
        """Atomically add an additional wager (e.g., Blackjack Double Down) to an open round."""
        extra = _validate_positive_amount(extra_amount, "Additional bet")
        conn = get_conn(self.db_path)
        try:
            conn.execute("BEGIN IMMEDIATE")
            rnd = conn.execute(
                "SELECT customer_id, card_id, game, stake, status FROM gambling_rounds WHERE round_id = ?",
                (round_id,),
            ).fetchone()
            if rnd is None or rnd[4] != "OPEN":
                raise ValueError("Round is not open for additional wagers.")
            if str(rnd[0]) != str(customer_id) or str(rnd[1]) != str(card_id):
                raise ValueError("Round ownership mismatch.")

            row = conn.execute(
                "SELECT CAST(balance AS REAL) FROM cards WHERE CAST(card_id AS TEXT) = ?",
                (str(card_id),),
            ).fetchone()
            if row is None or float(row[0] or 0.0) + 1e-9 < extra:
                avail = float(row[0] or 0.0) if row else 0.0
                raise ValueError(f"Insufficient balance to double down (need ${extra:,.2f}, have ${avail:,.2f}).")

            new_balance = _round_money(float(row[0]) - extra)
            new_stake = _round_money(float(rnd[3]) + extra)
            conn.execute(
                "UPDATE cards SET balance = ? WHERE CAST(card_id AS TEXT) = ?",
                (new_balance, str(card_id)),
            )
            conn.execute(
                "UPDATE gambling_rounds SET stake = ? WHERE round_id = ?",
                (new_stake, round_id),
            )
            self._insert_invoice_tx(conn, card_id, extra, 0.0, "Withdrawal", prefix="GMB-DBL")
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

        self.data_manager.load()
        return {"round_id": round_id, "stake": new_stake, "new_balance": new_balance}

    def settle_round(
        self,
        round_id: str,
        customer_id: int | str,
        card_id: int | str,
        payout: float,
        details: str = "",
    ) -> dict[str, Any]:
        """Atomically settle an OPEN round, credit any winnings, and log to invoices & history."""
        if not isinstance(payout, (int, float)) or not math.isfinite(payout) or payout < 0:
            raise ValueError("Payout must be a non-negative finite number.")
        clean_payout = _round_money(payout)
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

        conn = get_conn(self.db_path)
        try:
            conn.execute("BEGIN IMMEDIATE")
            rnd = conn.execute(
                "SELECT customer_id, card_id, game, stake, status FROM gambling_rounds WHERE round_id = ?",
                (round_id,),
            ).fetchone()
            if rnd is None:
                raise ValueError(f"Unknown round {round_id!r}.")
            if rnd[4] != "OPEN":
                raise ValueError(f"Round {round_id!r} has already been settled.")
            if str(rnd[0]) != str(customer_id) or str(rnd[1]) != str(card_id):
                raise ValueError("Security error: round settlement mismatch.")

            game = str(rnd[2])
            stake = _round_money(float(rnd[3]))
            net_profit = _round_money(clean_payout - stake)

            row = conn.execute(
                "SELECT CAST(balance AS REAL) FROM cards WHERE CAST(card_id AS TEXT) = ?",
                (str(card_id),),
            ).fetchone()
            if row is None:
                raise ValueError("Bank card not found during settlement.")
            current_balance = float(row[0] or 0.0)
            new_balance = _round_money(current_balance + clean_payout)

            if clean_payout > 0:
                conn.execute(
                    "UPDATE cards SET balance = ? WHERE CAST(card_id AS TEXT) = ?",
                    (new_balance, str(card_id)),
                )
                self._insert_invoice_tx(conn, card_id, 0.0, clean_payout, "Deposit", prefix="GMB-WIN")

            conn.execute(
                "UPDATE gambling_rounds SET status = 'SETTLED' WHERE round_id = ?",
                (round_id,),
            )
            conn.execute(
                """INSERT INTO gambling_history
                       (round_id, customer_id, card_id, game, bet_amount, payout, net_profit, details, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    round_id,
                    str(customer_id),
                    str(card_id),
                    game,
                    stake,
                    clean_payout,
                    net_profit,
                    details,
                    now,
                ),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

        self.data_manager.load()
        return {
            "round_id": round_id,
            "game": game,
            "bet_amount": stake,
            "payout": clean_payout,
            "net_profit": net_profit,
            "new_balance": new_balance,
            "details": details,
        }

    def get_history_df(
        self,
        customer_id: int | str | None = None,
        card_id: int | str | None = None,
    ) -> pd.DataFrame:
        """Return gambling history as a Pandas DataFrame (newest first)."""
        df = load_table(GAMBLING_HISTORY_TABLE, GAMBLING_HISTORY_COLUMNS, path=self.db_path)
        if df.empty:
            return df
        if customer_id is not None:
            df = df[match_id(df, "customer_id", customer_id)]
        if card_id is not None:
            df = df[match_id(df, "card_id", card_id)]
        if df.empty:
            return pd.DataFrame(columns=GAMBLING_HISTORY_COLUMNS)
        df = df.copy()
        for col in ("bet_amount", "payout", "net_profit"):
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
        return df.iloc[::-1].reset_index(drop=True)

    def get_session_stats(self, customer_id: int | str) -> dict[str, Any]:
        """Compute Pandas-powered gambling statistics for customer_id."""
        df = self.get_history_df(customer_id=customer_id)
        if df.empty:
            return {
                "rounds_played": 0,
                "total_wagered": 0.0,
                "total_payout": 0.0,
                "net_profit": 0.0,
                "win_rate": 0.0,
                "biggest_win": 0.0,
                "by_game": pd.DataFrame(columns=["game", "rounds", "wagered", "payout", "net_profit"]),
            }

        wins = int((df["net_profit"] > 0).sum())
        rounds = len(df)
        by_game = (
            df.groupby("game", as_index=False)
            .agg(
                rounds=("round_id", "count"),
                wagered=("bet_amount", "sum"),
                payout=("payout", "sum"),
                net_profit=("net_profit", "sum"),
            )
            .sort_values("rounds", ascending=False)
            .reset_index(drop=True)
        )
        return {
            "rounds_played": rounds,
            "total_wagered": _round_money(df["bet_amount"].sum()),
            "total_payout": _round_money(df["payout"].sum()),
            "net_profit": _round_money(df["net_profit"].sum()),
            "win_rate": round((wins / rounds) * 100.0, 1) if rounds else 0.0,
            "biggest_win": _round_money(max(0.0, float(df["net_profit"].max()))),
            "by_game": by_game,
        }


# ---------------------------------------------------------------------------
# Game Engine 1: Royal Slots ("Golden Vault 777")
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SlotSymbol:
    code: str
    glyph: str
    label: str
    color: str
    weight: int
    triple_mult: float


class SlotMachineEngine:
    """Weighted 3-reel slot machine engine with fair RNG and clear paytable."""

    SYMBOLS: tuple[SlotSymbol, ...] = (
        SlotSymbol("SEVEN", "7", "Lucky Seven", "#F5D061", weight=6, triple_mult=25.0),
        SlotSymbol("DIAMOND", "◆", "Vault Diamond", "#38BDF8", weight=9, triple_mult=15.0),
        SlotSymbol("CROWN", "♛", "Royal Crown", "#FBBF24", weight=12, triple_mult=10.0),
        SlotSymbol("STAR", "★", "Gold Star", "#A78BFA", weight=16, triple_mult=7.0),
        SlotSymbol("BELL", "▲", "Vault Bell", "#FB923C", weight=18, triple_mult=5.0),
        SlotSymbol("CLOVER", "♣", "Emerald Clover", "#34D399", weight=20, triple_mult=3.5),
        SlotSymbol("HEART", "♥", "Ruby Heart", "#F43F5E", weight=22, triple_mult=3.0),
    )

    PAIR_MULTIPLIER = 1.5

    @classmethod
    def _pick_symbol(cls) -> SlotSymbol:
        weights = [s.weight for s in cls.SYMBOLS]
        return _RNG.choices(cls.SYMBOLS, weights=weights, k=1)[0]

    @classmethod
    def spin(cls, bet_amount: float) -> dict[str, Any]:
        reels = [cls._pick_symbol() for _ in range(3)]
        codes = [r.code for r in reels]

        if codes[0] == codes[1] == codes[2]:
            mult = reels[0].triple_mult
            payout = _round_money(bet_amount * mult)
            is_jackpot = reels[0].code in ("SEVEN", "DIAMOND")
            label = (
                f"JACKPOT! Triple {reels[0].label} ({mult:g}x)"
                if is_jackpot
                else f"TRIPLE {reels[0].label.upper()}! ({mult:g}x)"
            )
        elif codes[0] == codes[1] or codes[1] == codes[2] or codes[0] == codes[2]:
            mult = cls.PAIR_MULTIPLIER
            payout = _round_money(bet_amount * mult)
            is_jackpot = False
            label = f"MATCHING PAIR! ({mult:g}x)"
        else:
            mult = 0.0
            payout = 0.0
            is_jackpot = False
            label = "No match — try again"

        return {
            "reels": reels,
            "multiplier": mult,
            "payout": payout,
            "label": label,
            "is_jackpot": is_jackpot,
            "details": f"Reels [{' '.join(r.glyph for r in reels)}] -> {label}",
        }


# ---------------------------------------------------------------------------
# Game Engine 2: VIP Blackjack (21)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PlayingCard:
    rank: str
    suit: str  # '♠', '♥', '♦', '♣'

    @property
    def is_red(self) -> bool:
        return self.suit in ("♥", "♦")

    @property
    def base_value(self) -> int:
        if self.rank in ("J", "Q", "K"):
            return 10
        if self.rank == "A":
            return 11
        return int(self.rank)

    def __str__(self) -> str:
        return f"{self.rank}{self.suit}"


class BlackjackEngine:
    """Full-featured 6-deck Blackjack engine supporting Hit, Stand, Double Down, and 3:2 Naturals."""

    RANKS = ("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")
    SUITS = ("♠", "♥", "♦", "♣")

    def __init__(self) -> None:
        self.shoe: list[PlayingCard] = []
        self.player_hand: list[PlayingCard] = []
        self.dealer_hand: list[PlayingCard] = []
        self.bet: float = 0.0
        self.round_id: str | None = None
        self.status: str = "IDLE"  # IDLE, PLAYER_TURN, FINISHED
        self.outcome_label: str = ""
        self.payout: float = 0.0
        self._reshuffle()

    def _reshuffle(self) -> None:
        self.shoe = [
            PlayingCard(rank, suit)
            for _ in range(6)
            for suit in self.SUITS
            for rank in self.RANKS
        ]
        _RNG.shuffle(self.shoe)

    def _draw(self) -> PlayingCard:
        if len(self.shoe) < 30:
            self._reshuffle()
        return self.shoe.pop()

    @staticmethod
    def hand_value(hand: list[PlayingCard]) -> tuple[int, bool]:
        """Return (best_total, is_soft)."""
        total = sum(c.base_value for c in hand)
        aces = sum(1 for c in hand if c.rank == "A")
        while total > 21 and aces > 0:
            total -= 10
            aces -= 1
        return total, aces > 0

    @classmethod
    def is_blackjack(cls, hand: list[PlayingCard]) -> bool:
        return len(hand) == 2 and cls.hand_value(hand)[0] == 21

    def start_round(self, bet: float, round_id: str) -> dict[str, Any]:
        self.bet = _round_money(bet)
        self.round_id = round_id
        self.player_hand = [self._draw(), self._draw()]
        self.dealer_hand = [self._draw(), self._draw()]
        self.status = "PLAYER_TURN"
        self.outcome_label = ""
        self.payout = 0.0

        player_bj = self.is_blackjack(self.player_hand)
        dealer_bj = self.is_blackjack(self.dealer_hand)
        if player_bj or dealer_bj:
            self.status = "FINISHED"
            if player_bj and dealer_bj:
                self.payout = self.bet
                self.outcome_label = "PUSH — Both have Blackjack"
            elif player_bj:
                self.payout = _round_money(self.bet * 2.5)
                self.outcome_label = "BLACKJACK! Pays 3:2"
            else:
                self.payout = 0.0
                self.outcome_label = "Dealer Blackjack"

        return self.state()

    def hit(self) -> dict[str, Any]:
        if self.status != "PLAYER_TURN":
            raise ValueError("Cannot hit when round is not active.")
        self.player_hand.append(self._draw())
        total, _ = self.hand_value(self.player_hand)
        if total > 21:
            self.status = "FINISHED"
            self.payout = 0.0
            self.outcome_label = f"BUST ({total}) — Dealer Wins"
        elif total == 21:
            return self.stand()
        return self.state()

    def double_down(self, new_total_bet: float) -> dict[str, Any]:
        if self.status != "PLAYER_TURN" or len(self.player_hand) != 2:
            raise ValueError("Double down is only allowed on the initial 2-card hand.")
        self.bet = _round_money(new_total_bet)
        self.player_hand.append(self._draw())
        total, _ = self.hand_value(self.player_hand)
        if total > 21:
            self.status = "FINISHED"
            self.payout = 0.0
            self.outcome_label = f"DOUBLE BUST ({total})"
            return self.state()
        return self.stand()

    def stand(self) -> dict[str, Any]:
        if self.status != "PLAYER_TURN":
            raise ValueError("Cannot stand when round is not active.")
        while self.hand_value(self.dealer_hand)[0] < 17:
            self.dealer_hand.append(self._draw())

        p_val, _ = self.hand_value(self.player_hand)
        d_val, _ = self.hand_value(self.dealer_hand)
        self.status = "FINISHED"

        if d_val > 21:
            self.payout = _round_money(self.bet * 2.0)
            self.outcome_label = f"DEALER BUSTS ({d_val}) — You Win!"
        elif p_val > d_val:
            self.payout = _round_money(self.bet * 2.0)
            self.outcome_label = f"YOU WIN! ({p_val} vs {d_val})"
        elif p_val == d_val:
            self.payout = self.bet
            self.outcome_label = f"PUSH ({p_val} vs {d_val}) — Bet Returned"
        else:
            self.payout = 0.0
            self.outcome_label = f"DEALER WINS ({d_val} vs {p_val})"

        return self.state()

    def state(self) -> dict[str, Any]:
        p_val, p_soft = self.hand_value(self.player_hand)
        d_val, _ = self.hand_value(self.dealer_hand)
        hide_hole = self.status == "PLAYER_TURN"
        visible_dealer = self.dealer_hand[:1] if hide_hole else self.dealer_hand
        d_visible_val, _ = self.hand_value(visible_dealer)
        return {
            "status": self.status,
            "round_id": self.round_id,
            "bet": self.bet,
            "player_hand": list(self.player_hand),
            "dealer_hand": list(self.dealer_hand),
            "hide_dealer_hole": hide_hole,
            "player_total": p_val,
            "player_soft": p_soft,
            "dealer_total": d_visible_val if hide_hole else d_val,
            "can_double": self.status == "PLAYER_TURN" and len(self.player_hand) == 2,
            "outcome_label": self.outcome_label,
            "payout": self.payout,
            "details": (
                f"Player {[str(c) for c in self.player_hand]} ({p_val}) vs "
                f"Dealer {[str(c) for c in self.dealer_hand]} ({d_val}) -> {self.outcome_label}"
            ),
        }


# ---------------------------------------------------------------------------
# Game Engine 3: European Roulette ("Velvet Wheel")
# ---------------------------------------------------------------------------


class RouletteEngine:
    """Authentic 37-pocket European single-zero roulette engine."""

    WHEEL_ORDER: tuple[int, ...] = (
        0, 32, 15, 19, 4, 21, 2, 25, 17, 34, 6, 27, 13, 36, 11, 30, 8, 23, 10,
        5, 24, 16, 33, 1, 20, 14, 31, 9, 22, 18, 29, 7, 28, 12, 35, 3, 26,
    )
    RED_NUMBERS: frozenset[int] = frozenset({
        1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36,
    })

    @classmethod
    def number_color(cls, number: int) -> str:
        if number == 0:
            return "green"
        return "red" if number in cls.RED_NUMBERS else "black"

    @classmethod
    def evaluate_bet(cls, bet_key: str, stake: float, winning_number: int) -> float:
        """Return gross payout (including stake) for a single bet key."""
        color = cls.number_color(winning_number)
        if bet_key == "red":
            return _round_money(stake * 2.0) if color == "red" else 0.0
        if bet_key == "black":
            return _round_money(stake * 2.0) if color == "black" else 0.0
        if bet_key == "even":
            return _round_money(stake * 2.0) if winning_number != 0 and winning_number % 2 == 0 else 0.0
        if bet_key == "odd":
            return _round_money(stake * 2.0) if winning_number % 2 == 1 else 0.0
        if bet_key == "low":
            return _round_money(stake * 2.0) if 1 <= winning_number <= 18 else 0.0
        if bet_key == "high":
            return _round_money(stake * 2.0) if 19 <= winning_number <= 36 else 0.0
        if bet_key == "dozen_1":
            return _round_money(stake * 3.0) if 1 <= winning_number <= 12 else 0.0
        if bet_key == "dozen_2":
            return _round_money(stake * 3.0) if 13 <= winning_number <= 24 else 0.0
        if bet_key == "dozen_3":
            return _round_money(stake * 3.0) if 25 <= winning_number <= 36 else 0.0
        if bet_key.startswith("straight:"):
            target = int(bet_key.split(":", 1)[1])
            return _round_money(stake * 36.0) if winning_number == target else 0.0
        raise ValueError(f"Unsupported roulette bet type: {bet_key!r}")

    @classmethod
    def spin(cls, bets: dict[str, float]) -> dict[str, Any]:
        """Spin the European wheel and evaluate all placed bets."""
        if not bets:
            raise ValueError("Place at least one chip on the roulette table.")
        winning_number = _RNG.choice(cls.WHEEL_ORDER)
        wheel_index = cls.WHEEL_ORDER.index(winning_number)
        color = cls.number_color(winning_number)

        total_bet = _round_money(sum(bets.values()))
        total_payout = 0.0
        winning_keys: list[str] = []
        for key, stake in bets.items():
            win = cls.evaluate_bet(key, stake, winning_number)
            if win > 0:
                total_payout = _round_money(total_payout + win)
                winning_keys.append(key)

        return {
            "number": winning_number,
            "wheel_index": wheel_index,
            "color": color,
            "total_bet": total_bet,
            "payout": total_payout,
            "winning_keys": winning_keys,
            "details": (
                f"Ball landed on {winning_number} ({color.upper()}) | "
                f"Bets: {', '.join(bets.keys())} | Payout: ${total_payout:,.2f}"
            ),
        }


# ---------------------------------------------------------------------------
# Game Engine 4: Diamond Vault Mines (5x5 Risk/Reward Grid)
# ---------------------------------------------------------------------------


class VaultMinesEngine:
    """5x5 interactive minefield with fair hypergeometric multipliers and instant cashout."""

    GRID_SIZE = 25
    HOUSE_EDGE = 0.97  # 3% house edge

    def __init__(self) -> None:
        self.active: bool = False
        self.round_id: str | None = None
        self.bet: float = 0.0
        self.mine_count: int = 3
        self.mines: set[int] = set()
        self.revealed: set[int] = set()
        self.exploded_tile: int | None = None

    @classmethod
    def multiplier_for(cls, revealed_count: int, mine_count: int) -> float:
        """Compute fair payout multiplier for revealing `revealed_count` safe gems."""
        if revealed_count <= 0:
            return 1.0
        safe_total = cls.GRID_SIZE - mine_count
        if revealed_count > safe_total:
            return 1.0
        prob = 1.0
        for i in range(revealed_count):
            prob *= (safe_total - i) / (cls.GRID_SIZE - i)
        return round(max(1.01, (cls.HOUSE_EDGE / prob)), 2)

    def start_round(self, bet: float, mine_count: int, round_id: str) -> dict[str, Any]:
        if mine_count not in (3, 5, 10):
            raise ValueError("Mine count must be 3, 5, or 10.")
        self.active = True
        self.round_id = round_id
        self.bet = _round_money(bet)
        self.mine_count = mine_count
        self.mines = set(_RNG.sample(range(self.GRID_SIZE), k=mine_count))
        self.revealed = set()
        self.exploded_tile = None
        return self.state()

    def reveal_tile(self, index: int) -> dict[str, Any]:
        if not self.active:
            raise ValueError("No active Vault Mines round.")
        if not (0 <= index < self.GRID_SIZE):
            raise ValueError("Tile index out of range.")
        if index in self.revealed:
            return self.state()

        if index in self.mines:
            self.active = False
            self.exploded_tile = index
            st = self.state()
            st["event"] = "BOOM"
            st["payout"] = 0.0
            st["details"] = (
                f"Hit mine at tile #{index + 1} after {len(self.revealed)} gems ({self.mine_count} mines)"
            )
            return st

        self.revealed.add(index)
        safe_total = self.GRID_SIZE - self.mine_count
        if len(self.revealed) >= safe_total:
            # Cleared the entire vault! Auto-cashout max multiplier!
            return self.cash_out(auto_cleared=True)

        st = self.state()
        st["event"] = "GEM"
        return st

    def cash_out(self, auto_cleared: bool = False) -> dict[str, Any]:
        if not self.active:
            raise ValueError("No active Vault Mines round to cash out.")
        if not self.revealed:
            raise ValueError("Reveal at least one safe vault tile before cashing out.")
        mult = self.multiplier_for(len(self.revealed), self.mine_count)
        payout = _round_money(self.bet * mult)
        self.active = False
        st = self.state()
        st["event"] = "CLEARED" if auto_cleared else "CASHOUT"
        st["payout"] = payout
        st["details"] = (
            f"Cashed out after {len(self.revealed)} gems @ {mult:.2f}x ({self.mine_count} mines)"
        )
        return st

    def state(self) -> dict[str, Any]:
        current_mult = self.multiplier_for(len(self.revealed), self.mine_count)
        next_mult = self.multiplier_for(len(self.revealed) + 1, self.mine_count)
        cashout_value = _round_money(self.bet * current_mult) if self.revealed else 0.0
        return {
            "active": self.active,
            "round_id": self.round_id,
            "bet": self.bet,
            "mine_count": self.mine_count,
            "revealed": set(self.revealed),
            "mines": set(self.mines) if not self.active else set(),
            "exploded_tile": self.exploded_tile,
            "current_multiplier": current_mult,
            "next_multiplier": next_mult,
            "cashout_value": cashout_value,
            "can_cashout": self.active and len(self.revealed) > 0,
        }
