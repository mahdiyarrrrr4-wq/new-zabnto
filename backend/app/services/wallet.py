"""Wallet, subscriptions, referrals and the prize wheel.

Every change to money goes through this module and is written to `wallet_entries`.
The balance is the sum of those entries, so it cannot drift from the history.
Only the server writes these collections (superuser token).
"""

from __future__ import annotations

import random
import re
import secrets
import string
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from app import domain
from app.pb import PocketBase, format_time, lit, parse_time

_CODE_ALPHABET = string.ascii_uppercase.replace("O", "").replace("I", "") + "23456789"
_PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")


class WalletError(Exception):
    def __init__(self, code: str, **extra):
        super().__init__(code)
        self.code = code
        self.extra = extra


def normalize_phone(value: str) -> str:
    digits = re.sub(r"\D", "", value.translate(_PERSIAN_DIGITS))
    digits = re.sub(r"^(0098|98)", "0", digits)
    if digits.startswith("9") and len(digits) == 10:
        digits = "0" + digits
    return digits


def normalize_code(value: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", value.upper())


class Wallet:
    def __init__(self, pb: PocketBase, now=None):
        self.pb = pb
        self._now = now or (lambda: datetime.now(timezone.utc))
        # Invitations accepted per IP per Tehran day. Kept in memory: a restart resets it.
        self._signup_ips: dict[tuple[str, str], int] = defaultdict(int)

    def now(self) -> datetime:
        return self._now()

    # ---- ledger ----

    async def ledger(self, user_id: str) -> list[dict]:
        rows = await self.pb.list_records(
            "wallet_entries", filter=f"user = {lit(user_id)}", sort="-created", admin=True
        )
        return rows

    async def balance(self, user_id: str) -> int:
        rows = await self.ledger(user_id)
        return sum(int(r["amount"]) for r in rows)

    async def post(self, user_id: str, amount: int, reason: str) -> None:
        await self.pb.create(
            "wallet_entries", {"user": user_id, "amount": int(amount), "reason": reason[:200]}
        )

    # ---- referral codes ----

    async def ensure_ref_code(self, user_id: str, current: str) -> str:
        if current:
            return current
        for _ in range(10):
            code = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(6))
            if await self.pb.first("users", f"ref_code = {lit(code)}", admin=True) is None:
                await self.pb.update("users", user_id, {"ref_code": code})
                return code
        raise WalletError("code_unavailable")

    async def find_user(self, identifier: str) -> dict | None:
        raw = identifier.strip()
        if not raw:
            return None
        phone = normalize_phone(raw)
        if re.fullmatch(r"\+?[\d\s-]{8,}", raw.translate(_PERSIAN_DIGITS)):
            return await self.pb.first("users", f"phone = {lit(phone)}", admin=True)
        code = normalize_code(raw)
        if len(code) == 6:
            user = await self.pb.first("users", f"ref_code = {lit(code)}", admin=True)
            if user:
                return user
        return await self.pb.first("users", f"email = {lit(raw.lower())}", admin=True)

    # ---- charge codes ----

    async def redeem_code(self, user_id: str, code: str) -> int:
        clean = normalize_code(code)
        if len(clean) < 6:
            raise WalletError("invalid")
        row = await self.pb.first("charge_codes", f"code = {lit(clean)}", admin=True)
        if row is None:
            raise WalletError("invalid")
        async with self.pb.user_lock(user_id):
            row = await self.pb.get("charge_codes", row["id"], admin=True)
            if row.get("used_at"):
                raise WalletError("used")
            await self.pb.update(
                "charge_codes",
                row["id"],
                {"used_by": user_id, "used_at": format_time(self.now())},
            )
            amount = int(row["amount"])
            await self.post(user_id, amount, "شارژ با کد")
        return amount

    # ---- subscriptions ----

    async def coupons(self, user_id: str) -> list[dict]:
        now = self.now()
        rows = await self.pb.list_records(
            "coupons", filter=f"user = {lit(user_id)} && used = false", sort="expires", admin=True
        )
        return [
            {"id": r["id"], "percent": int(r["percent"]), "expires": r["expires"]}
            for r in rows
            if parse_time(r["expires"]) and parse_time(r["expires"]) > now
        ]

    async def buy_plan(self, buyer_id: str, plan: str, to_identifier: str | None = None, coupon_id: str | None = None) -> dict:
        if plan not in domain.PLANS:
            raise WalletError("plan")
        now = self.now()
        target = None
        if to_identifier:
            target = await self.find_user(to_identifier)
            if target is None:
                raise WalletError("no_user")
        target_id = target["id"] if target else buyer_id

        discount = 0
        coupon = None
        if coupon_id:
            if plan != "m":
                raise WalletError("coupon_plan")
            coupon = await self.pb.get("coupons", coupon_id, admin=True)
            if coupon["user"] != buyer_id or coupon["used"] or (parse_time(coupon["expires"]) or now) <= now:
                raise WalletError("coupon")
            discount = int(coupon["percent"])

        paid = domain.price_for(plan, discount)
        async with self.pb.user_lock(buyer_id):
            balance = await self.balance(buyer_id)
            if balance < paid:
                raise WalletError("low", need=paid - balance)
            if coupon:
                await self.pb.update("coupons", coupon["id"], {"used": True})
            label = "اشتراک ماهانه" if plan == "m" else "اشتراک سالانه"
            reason = f"خرید {label}" if target_id == buyer_id else f"هدیهٔ {label}"
            if discount:
                reason += f" ({discount}٪ تخفیف)"
            await self.post(buyer_id, -paid, reason)

        until, reward = await self.grant_plan(
            target_id, plan, buyer_id=buyer_id, paid=paid, via="wallet", discount=discount
        )
        return {
            "paid": paid,
            "discount": discount,
            "until": format_time(until),
            "gift_to": target_id if target_id != buyer_id else None,
            "referral_reward": reward,
        }

    async def grant_plan(
        self, target_id: str, plan: str, *, buyer_id: str, paid: int, via: str, discount: int = 0
    ) -> tuple[datetime, int]:
        """Gives a plan to a user, records the purchase, and pays any referral reward.

        Used by wallet purchases and by card payments approved in the admin panel.
        """
        now = self.now()
        days = domain.PLANS[plan]["days"]
        target = await self.pb.get("users", target_id, admin=True)
        until = domain.access_until(parse_time(target.get("pro_until")), now, days)
        await self.pb.update("users", target_id, {"pro_until": format_time(until), "plan": plan})
        await self.pb.create(
            "purchases",
            {
                "user": buyer_id,
                "to_user": target_id if target_id != buyer_id else None,
                "plan": plan,
                "days": days,
                "amount": paid,
                "via": via,
                "discount": discount,
            },
        )
        reward = await self._activate_referral(target_id)
        return until, reward

    async def _activate_referral(self, user_id: str) -> int:
        """First purchase by an invited user: both sides get their reward once."""
        user = await self.pb.get("users", user_id, admin=True)
        inviter_id = user.get("referred_by")
        if not inviter_id or user.get("referral_paid"):
            return 0
        await self.pb.update("users", user_id, {"referral_paid": True})
        await self.post(user_id, domain.REFERRAL_INVITEE_REWARD, "هدیهٔ کد معرفی (اشتراکت فعال شد)")
        inviter = await self.pb.get("users", inviter_id, admin=True)
        pending = max(0, int(inviter.get("referral_pending") or 0) - 1)
        await self.pb.update("users", inviter_id, {"referral_pending": pending})
        await self.post(inviter_id, domain.REFERRAL_INVITER_REWARD, f"پاداش دعوت {user.get('name') or 'دوست'} (اشتراک فعال شد)")
        return domain.REFERRAL_INVITER_REWARD

    async def referral_summary(self, user_id: str) -> dict:
        user = await self.pb.get("users", user_id, admin=True)
        paid = await self.pb.count("users", f"referred_by = {lit(user_id)} && referral_paid = true")
        return {"pending": int(user.get("referral_pending") or 0), "paid": paid}

    async def apply_referral(self, new_user_id: str, code: str, ip: str) -> dict:
        clean = normalize_code(code)
        inviter = await self.pb.first("users", f"ref_code = {lit(clean)}", admin=True) if len(clean) == 6 else None
        if inviter is None:
            raise WalletError("invalid")
        if inviter["id"] == new_user_id:
            raise WalletError("self")
        day = domain.tehran_day(self.now())
        key = (ip, day)
        if self._signup_ips[key] >= domain.REFERRAL_SIGNUPS_PER_IP_PER_DAY:
            raise WalletError("limited")
        self._signup_ips[key] += 1
        await self.pb.update("users", new_user_id, {"referred_by": inviter["id"]})
        await self.pb.update(
            "users", inviter["id"], {"referral_pending": int(inviter.get("referral_pending") or 0) + 1}
        )
        return {"inviter": inviter.get("name") or "دوست"}

    # ---- transfers ----

    async def send(self, sender_id: str, to_identifier: str, amount: int) -> dict:
        target = await self.find_user(to_identifier)
        if target is None:
            raise WalletError("no_user")
        async with self.pb.user_lock(sender_id):
            balance = await self.balance(sender_id)
            check = domain.check_transfer(amount, balance, is_self=target["id"] == sender_id)
            if not check.ok:
                raise WalletError(check.reason)
            sender = await self.pb.get("users", sender_id, admin=True)
            await self.post(sender_id, -amount, f"هدیه به {target.get('name') or 'دوست'}")
            await self.post(target["id"], amount, f"هدیه از {sender.get('name') or 'دوست'}")
        return {"balance": balance - amount, "to": target.get("name") or ""}

    # ---- prize wheel ----

    async def spin(self, user_id: str, streak: int) -> dict:
        now = self.now()
        last = await self.pb.list_records("spins", filter=f"user = {lit(user_id)}", sort="-created", admin=True)
        last_at = parse_time(last[0]["created"]) if last else None
        if streak < domain.SPIN_STREAK_DAYS:
            raise WalletError("streak", streak=streak)
        if not domain.can_spin(last_at, now, streak):
            raise WalletError("wait", next_at=format_time(domain.next_spin_at(last_at)))
        index = domain.spin(random.SystemRandom())
        slot = domain.WHEEL[index]
        await self.pb.create("spins", {"user": user_id, "slot": slot["label"], "percent": slot["percent"]})
        coupon = None
        if slot["percent"] > 0:
            expires = now + timedelta(days=domain.COUPON_DAYS)
            row = await self.pb.create(
                "coupons",
                {"user": user_id, "percent": slot["percent"], "used": False, "expires": format_time(expires)},
            )
            coupon = {"id": row["id"], "percent": slot["percent"], "expires": format_time(expires)}
        return {"slot": index, "label": slot["label"], "percent": slot["percent"], "coupon": coupon, "next_at": format_time(now + domain.SPIN_INTERVAL)}

    async def last_spin_at(self, user_id: str) -> datetime | None:
        rows = await self.pb.list_records("spins", filter=f"user = {lit(user_id)}", sort="-created", admin=True)
        return parse_time(rows[0]["created"]) if rows else None


def plan_list() -> dict:
    return {k: {"days": v["days"], "price": v["price"]} for k, v in domain.PLANS.items()}
