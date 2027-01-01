import random
from datetime import datetime, timedelta, timezone

from app import domain
from app.services.wallet import normalize_code, normalize_phone

UTC = timezone.utc


def test_price_is_whole_thousands_and_discount_only_on_monthly():
    assert domain.price_for("m") == 1_499_000
    assert domain.price_for("m", 10) == 1_349_000
    assert domain.price_for("y", 50) == 12_999_000  # no discount on yearly plans
    assert domain.price_for("m", 33) % 1000 == 0


def test_wheel_weights_pick_by_roll():
    total = sum(s["weight"] for s in domain.WHEEL)
    assert domain.pick_wheel_slot(0.0) == 0
    assert domain.pick_wheel_slot((domain.WHEEL[0]["weight"] - 0.001) / total) == 0
    assert domain.pick_wheel_slot(domain.WHEEL[0]["weight"] / total) == 1
    assert domain.pick_wheel_slot(0.9999999) == len(domain.WHEEL) - 1


def test_wheel_is_fair_over_many_spins():
    rng = random.Random(1)
    counts = [0] * len(domain.WHEEL)
    for _ in range(20_000):
        counts[domain.spin(rng)] += 1
    assert counts[0] > counts[-1] * 10  # the 5% slot is far more common than the 50% one


def test_streak_counts_back_from_today():
    days = {"2027-01-01", "2026-12-31", "2026-12-30"}
    assert domain.streak(days, "2027-01-01") == 3


def test_streak_is_not_lost_before_today_is_played():
    days = {"2026-12-31", "2026-12-30"}
    assert domain.streak(days, "2027-01-01") == 2


def test_streak_breaks_on_a_missed_day():
    days = {"2027-01-01", "2026-12-30"}
    assert domain.streak(days, "2027-01-01") == 1


def test_tehran_day_crosses_midnight_in_tehran_not_utc():
    # 21:00 UTC on 31 Dec is already 1 Jan in Tehran (UTC+3:30)
    assert domain.tehran_day(datetime(2026, 12, 31, 21, 0, tzinfo=UTC)) == "2027-01-01"
    assert domain.tehran_day(datetime(2026, 12, 31, 12, 0, tzinfo=UTC)) == "2026-12-31"


def test_spin_needs_a_seven_day_streak_and_a_week_between_spins():
    now = datetime(2027, 1, 20, tzinfo=UTC)
    assert not domain.can_spin(None, now, 6)
    assert domain.can_spin(None, now, 7)
    assert not domain.can_spin(now - timedelta(days=6), now, 30)
    assert domain.can_spin(now - timedelta(days=7), now, 30)


def test_subscriptions_stack_on_the_current_end_date():
    now = datetime(2027, 1, 1, tzinfo=UTC)
    assert domain.access_until(None, now, 30) == now + timedelta(days=30)
    future = now + timedelta(days=10)
    assert domain.access_until(future, now, 30) == future + timedelta(days=30)
    past = now - timedelta(days=10)
    assert domain.access_until(past, now, 30) == now + timedelta(days=30)


def test_transfer_rules():
    assert domain.check_transfer(5_000, 10**9, False).reason == "amount"
    assert domain.check_transfer(20_000, 10**9, True).reason == "self"
    assert domain.check_transfer(20_000, 10_000, False).reason == "low"
    assert domain.check_transfer(20_000, 20_000, False).ok


def test_phone_and_code_normalisation():
    assert normalize_phone("۰۹۱۲ ۳۴۵ ۶۷۸۹") == "09123456789"
    assert normalize_phone("+98 912 345 6789") == "09123456789"
    assert normalize_phone("9123456789") == "09123456789"
    assert normalize_code(" w-ab 12 ") == "WAB12"
