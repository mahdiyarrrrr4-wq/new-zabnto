"""Business rules, kept free of I/O so they can be tested directly.

Amounts are in toman (the old app's currency). Dates are Tehran calendar days
("YYYY-MM-DD"), because streaks and the weekly wheel were counted that way.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

TEHRAN = ZoneInfo("Asia/Tehran")

# Plans: days of access and price in toman, before any discount.
PLANS: dict[str, dict[str, int]] = {
    "m": {"days": 30, "price": 1_499_000},
    "y": {"days": 365, "price": 12_999_000},
}

# Weekly prize wheel. A slot with percent > 0 becomes a coupon for a monthly plan.
WHEEL: list[dict] = [
    {"label": "۵٪ تخفیف", "percent": 5, "weight": 30},
    {"label": "۱۰٪ تخفیف", "percent": 10, "weight": 25},
    {"label": "۱۵٪ تخفیف", "percent": 15, "weight": 16},
    {"label": "۲۰٪ تخفیف", "percent": 20, "weight": 12},
    {"label": "۲۵٪ تخفیف", "percent": 25, "weight": 8},
    {"label": "۳۰٪ تخفیف", "percent": 30, "weight": 5},
    {"label": "۴۰٪ تخفیف", "percent": 40, "weight": 3},
    {"label": "۵۰٪ تخفیف", "percent": 50, "weight": 1},
]

REFERRAL_INVITER_REWARD = 500_000  # paid to the inviter when the friend first buys a plan
REFERRAL_INVITEE_REWARD = 500_000  # paid to the friend at the same moment
REFERRAL_SIGNUPS_PER_IP_PER_DAY = 3
MIN_TRANSFER = 10_000
SPIN_STREAK_DAYS = 7
SPIN_INTERVAL = timedelta(days=7)
COUPON_DAYS = 30


def round_toman(amount: float) -> int:
    """Prices are whole thousands."""
    return int(round(amount / 1000) * 1000)


def price_for(plan: str, discount_percent: int = 0) -> int:
    """Price of a plan after a discount. The discount only applies to monthly plans."""
    base = PLANS[plan]["price"]
    if plan != "m" or discount_percent <= 0:
        return base
    return round_toman(base * (100 - discount_percent) / 100)


def pick_wheel_slot(roll: float) -> int:
    """Index of the wheel slot for a roll in [0, 1), weighted by each slot's weight."""
    total = sum(s["weight"] for s in WHEEL)
    target = roll * total
    for i, slot in enumerate(WHEEL):
        target -= slot["weight"]
        if target < 0:
            return i
    return len(WHEEL) - 1


def spin(rng: random.Random) -> int:
    return pick_wheel_slot(rng.random())


def tehran_day(moment: datetime) -> str:
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(TEHRAN).date().isoformat()


def streak(active_days: set[str], today: str) -> int:
    """Consecutive active days ending today. If today is not active yet, counting
    starts from yesterday, so the streak does not reset until a day is missed."""
    day = date.fromisoformat(today)
    if today not in active_days:
        # Today is still open: the streak counts from yesterday.
        day -= timedelta(days=1)
    count = 0
    while day.isoformat() in active_days:
        count += 1
        day -= timedelta(days=1)
    return count


def can_spin(last_spin: datetime | None, now: datetime, current_streak: int) -> bool:
    if current_streak < SPIN_STREAK_DAYS:
        return False
    if last_spin is None:
        return True
    if last_spin.tzinfo is None:
        last_spin = last_spin.replace(tzinfo=timezone.utc)
    return now - last_spin >= SPIN_INTERVAL


def next_spin_at(last_spin: datetime | None) -> datetime | None:
    if last_spin is None:
        return None
    if last_spin.tzinfo is None:
        last_spin = last_spin.replace(tzinfo=timezone.utc)
    return last_spin + SPIN_INTERVAL


def access_until(current: datetime | None, now: datetime, days: int) -> datetime:
    """Subscriptions stack: a new plan starts when the current one ends."""
    if current is not None and current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    start = max(now, current) if current else now
    return start + timedelta(days=days)


@dataclass(frozen=True)
class Transfer:
    amount: int
    ok: bool
    reason: str = ""


def check_transfer(amount: int, balance: int, is_self: bool) -> Transfer:
    if amount < MIN_TRANSFER:
        return Transfer(amount, False, "amount")
    if is_self:
        return Transfer(amount, False, "self")
    if balance < amount:
        return Transfer(amount, False, "low")
    return Transfer(amount, True)
