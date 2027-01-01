"""End-to-end check of the money, referral, race and content flows against a running
PocketBase and API. Creates throwaway accounts; run it only on a test instance.

    python scripts/smoke_test.py --api http://127.0.0.1:8000 --pb http://127.0.0.1:8090 \
        --admin-email admin@example.com --admin-password '...'

Exits with status 1 if any check fails.
"""

import argparse
import secrets
import sys
import time
from datetime import datetime, timedelta, timezone

import httpx

results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--api", default="http://127.0.0.1:8000")
    ap.add_argument("--pb", default="http://127.0.0.1:8090")
    ap.add_argument("--admin-email", required=True)
    ap.add_argument("--admin-password", required=True)
    ap.add_argument("--real-content", action="store_true", help="expect the full course, not the mock data")
    args = ap.parse_args()

    api = httpx.Client(base_url=args.api, timeout=30)
    pb = httpx.Client(base_url=args.pb, timeout=30)

    # superuser for setup and checks
    su = pb.post("/api/collections/_superusers/auth-with-password", json={"identity": args.admin_email, "password": args.admin_password})
    su.raise_for_status()
    su_auth = {"Authorization": su.json()["token"]}

    tag = secrets.token_hex(3)

    def make_user(label: str) -> dict:
        email = f"{label}-{tag}@test.local"
        password = "SmokePass123!"
        pb.post("/api/collections/users/records", json={"email": email, "password": password, "passwordConfirm": password, "name": label.title()}).raise_for_status()
        token = pb.post("/api/collections/users/auth-with-password", json={"identity": email, "password": password}).json()["token"]
        return {"email": email, "token": token, "h": {"Authorization": f"Bearer {token}"}, "label": label}

    alice, bob, carol = make_user("alice"), make_user("bob"), make_user("carol")

    # alice becomes the admin (role is only settable by a superuser)
    uid = lambda u: api.get("/api/me", headers=u["h"]).json()["id"]
    alice["id"], bob["id"], carol["id"] = uid(alice), uid(bob), uid(carol)
    pb.patch(f"/api/collections/users/records/{alice['id']}", headers=su_auth, json={"role": "admin"}).raise_for_status()

    # --- content ---
    langs = api.get("/api/languages").json()
    expected_langs = 7 if args.real_content else 2
    check(f"languages list has {expected_langs} entries", len(langs) == expected_langs, str(len(langs)))
    lesson0 = api.get("/api/languages/de/lessons/0").json()
    check("de lesson 0 has a body with vocabulary", bool(lesson0.get("body") and lesson0["body"].get("w")))
    # Practice banks: the real course has them on lesson 22; the mock data on lesson 1.
    bank_lesson = 22 if args.real_content else 1
    lesson_bank = api.get(f"/api/languages/en/lessons/{bank_lesson}").json()
    check(f"en lesson {bank_lesson} has grammar practice", "gp" in lesson_bank.get("practice", {}).get(str(bank_lesson), {}))
    if args.real_content:
        check("lesson 24 does not pull in banks for 124", all(k.startswith("24") for k in api.get("/api/languages/en/lessons/24").json().get("practice", {})))
    story_list = api.get("/api/languages/en/stories").json()
    check("stories are listed", len(story_list) > 0)

    # --- activity and streak ---
    today = datetime.now(timezone.utc)
    for back in range(1, 8):
        day = (today - timedelta(days=back)).date().isoformat()
        pb.post("/api/collections/activity/records", headers=su_auth, json={"user": alice["id"], "day": day, "points": 5}).raise_for_status()
    api.post("/api/activity", headers=alice["h"], json={"points": 10}).raise_for_status()
    stats = api.get("/api/stats", headers=alice["h"]).json()
    check("streak counts seven seeded days plus today", stats["streak"] >= 8, str(stats))

    # --- wallet: admin top-up, wallet purchase ---
    r = api.post("/api/admin/wallet", headers=alice["h"], json={"user": bob["email"], "amount": 2_000_000, "reason": "smoke"})
    check("admin can top up a member", r.status_code == 200 and r.json()["balance"] == 2_000_000, r.text)

    w = api.get("/api/wallet", headers=bob["h"]).json()
    check("wallet shows the top-up", w["balance"] == 2_000_000, str(w["balance"]))
    ref_bob = w["referral"]["code"]

    # --- referral: carol joins through bob's code, then buys ---
    r = api.post("/api/referrals/claim", headers=carol["h"], json={"code": ref_bob})
    check("carol can claim bob's referral code", r.status_code == 200, r.text)
    r2 = api.post("/api/referrals/claim", headers=carol["h"], json={"code": ref_bob})
    check("a second claim is refused", r2.status_code == 409, r2.text)

    api.post("/api/admin/wallet", headers=alice["h"], json={"user": carol["email"], "amount": 2_000_000, "reason": "smoke"}).raise_for_status()
    r = api.post("/api/wallet/buy", headers=carol["h"], json={"plan": "m"})
    check("carol buys a monthly plan from her wallet", r.status_code == 200 and r.json()["paid"] == 1_499_000, r.text)
    check("carol gets the invitee reward", r.json().get("referral_reward") == 500_000, r.text)

    carol_w = api.get("/api/wallet", headers=carol["h"]).json()
    check("carol's balance: 2,000,000 - 1,499,000 + 500,000", carol_w["balance"] == 1_001_000, str(carol_w["balance"]))
    check("carol has an active plan", carol_w["subscription"]["active"] is True)
    bob_w = api.get("/api/wallet", headers=bob["h"]).json()
    check("bob's balance includes the inviter reward", bob_w["balance"] == 2_000_000 + 500_000, str(bob_w["balance"]))
    check("bob's referral count is one paid", bob_w["referral"]["paid"] == 1, str(bob_w["referral"]))

    r = api.post("/api/wallet/buy", headers=bob["h"], json={"plan": "y"})
    check("a yearly plan is refused without enough money", r.status_code == 400 and r.json()["detail"]["code"] == "low", r.text)
    api.post("/api/admin/wallet", headers=alice["h"], json={"user": bob["email"], "amount": 11_000_000, "reason": "smoke"}).raise_for_status()
    r = api.post("/api/wallet/buy", headers=bob["h"], json={"plan": "y"})
    check("bob buys a yearly plan", r.status_code == 200 and r.json()["paid"] == 12_999_000, r.text)
    bob_w = api.get("/api/wallet", headers=bob["h"]).json()
    check("yearly purchase leaves 2,500,000 + 11,000,000 - 12,999,000", bob_w["balance"] == 501_000, str(bob_w["balance"]))

    # --- charge codes ---
    codes = api.post("/api/admin/codes", headers=alice["h"], json={"amount": 100_000, "count": 1, "note": "smoke"}).json()["codes"]
    r = api.post("/api/wallet/redeem", headers=carol["h"], json={"code": codes[0]})
    check("carol redeems a charge code", r.status_code == 200 and r.json()["added"] == 100_000, r.text)
    r = api.post("/api/wallet/redeem", headers=bob["h"], json={"code": codes[0]})
    check("a used code is refused", r.status_code == 409, r.text)

    # --- transfers ---
    r = api.post("/api/wallet/send", headers=carol["h"], json={"to": bob["email"], "amount": 5000})
    check("transfers under the minimum are refused", r.status_code == 400, r.text)
    r = api.post("/api/wallet/send", headers=carol["h"], json={"to": bob["email"], "amount": 20_000})
    check("carol sends bob 20,000", r.status_code == 200, r.text)

    # --- prize wheel (alice has the streak) ---
    r = api.post("/api/wallet/spin", headers=alice["h"])
    check("alice spins the wheel after a seven-day streak", r.status_code == 200, r.text)
    r2 = api.post("/api/wallet/spin", headers=alice["h"])
    check("the second spin in the same week is refused", r2.status_code == 400, r2.text)
    r = api.post("/api/wallet/spin", headers=carol["h"])
    check("carol cannot spin without a streak", r.status_code == 400, r.text)

    # --- card payment ---
    req = api.post("/api/wallet/card-request", headers=carol["h"], json={"plan": "y"}).json()
    r = api.post(f"/api/admin/card-requests/{req['id']}", headers=alice["h"], json={"approve": True})
    check("admin approves a card payment", r.status_code == 200 and r.json()["status"] == "approved", r.text)
    r = api.post(f"/api/admin/card-requests/{req['id']}", headers=alice["h"], json={"approve": True})
    check("a decided card request cannot be decided again", r.status_code == 409, r.text)

    # --- every admin read works for an admin (these failed before: superuser-only collections) ---
    for path in ["/api/admin/overview", "/api/admin/purchases", f"/api/admin/users?q={bob['email']}",
                 "/api/admin/users", "/api/admin/codes", "/api/admin/card-requests"]:
        r = api.get(path, headers=alice["h"])
        check(f"admin can read {path.split('?')[0]}", r.status_code == 200, f"{r.status_code} {r.text[:120]}")

    # --- members cannot reach admin ---
    r = api.get("/api/admin/overview", headers=bob["h"])
    check("members get 403 on admin routes", r.status_code == 403, r.text)

    # --- race ---
    r = api.post("/api/race", headers=bob["h"], json={"language": "de", "questions": 3})
    check("bob creates a race from German vocabulary", r.status_code == 200, r.text)
    code = r.json()["code"]
    r = api.post(f"/api/race/{code}/join", headers=carol["h"])
    check("carol joins the race", r.status_code == 200, r.text)
    r = api.post(f"/api/race/{code}/start", headers=carol["h"])
    check("only the host can start", r.status_code == 403, r.text)
    r = api.post(f"/api/race/{code}/start", headers=bob["h"])
    check("host starts the race", r.status_code == 200 and r.json()["status"] == "running", r.text)
    time.sleep(4.3)
    state = api.get(f"/api/race/{code}", headers=carol["h"]).json()
    check("first question is open and hides its answer", state["current"] is not None and state["current"]["answer"] is None, str(state["current"]))
    r = api.post(f"/api/race/{code}/answer", headers=carol["h"], json={"index": 0, "choice": 0})
    check("carol can answer", r.status_code == 200, r.text)

    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
