"""Creates demo accounts for trying the app. Safe to run twice.

    python3 scripts/seed_dev.py --pb http://127.0.0.1:8090 \
        --email admin@example.com --password '...'

Accounts (all passwords are in DEMO_PASSWORD below):
  admin@demo.local    admin role, 5,000,000 toman in the wallet
  learner@demo.local  member, 2,000,000 toman, invited by friend@demo.local
  friend@demo.local   member, no balance
Demo accounts are for local testing only; never seed them on a real instance.
"""

import argparse
import sys

import httpx

DEMO_PASSWORD = "demo-pass-123"
ACCOUNTS = [
    {"email": "admin@demo.local", "name": "Demo Admin", "role": "admin", "balance": 5_000_000},
    {"email": "friend@demo.local", "name": "Demo Friend", "role": "user", "balance": 0},
    {"email": "learner@demo.local", "name": "Demo Learner", "role": "user", "balance": 2_000_000},
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pb", default="http://127.0.0.1:8090")
    ap.add_argument("--email", required=True)
    ap.add_argument("--password", required=True)
    args = ap.parse_args()

    pb = httpx.Client(base_url=args.pb, timeout=30)
    r = pb.post("/api/collections/_superusers/auth-with-password", json={"identity": args.email, "password": args.password})
    r.raise_for_status()
    su = {"Authorization": r.json()["token"]}

    ids = {}
    for acc in ACCOUNTS:
        found = pb.get("/api/collections/users/records", headers=su, params={"filter": f'email = "{acc["email"]}"'}).json()["items"]
        if found:
            ids[acc["email"]] = found[0]["id"]
            print(f"exists: {acc['email']}")
            continue
        body = {"email": acc["email"], "password": DEMO_PASSWORD, "passwordConfirm": DEMO_PASSWORD,
                "name": acc["name"], "verified": True, "role": acc["role"]}
        rec = pb.post("/api/collections/users/records", headers=su, json=body)
        rec.raise_for_status()
        ids[acc["email"]] = rec.json()["id"]
        print(f"created: {acc['email']} ({acc['role']})")

    # Learner was invited by the friend: the friend's code goes on the learner's record.
    friend = pb.get(f"/api/collections/users/records/{ids['friend@demo.local']}", headers=su).json()
    if not friend.get("ref_code"):
        pb.patch(f"/api/collections/users/records/{ids['friend@demo.local']}", headers=su, json={"ref_code": "FRND42"}).raise_for_status()
    learner = pb.get(f"/api/collections/users/records/{ids['learner@demo.local']}", headers=su).json()
    if not learner.get("referred_by"):
        pb.patch(f"/api/collections/users/records/{ids['learner@demo.local']}", headers=su,
                 json={"referred_by": ids["friend@demo.local"]}).raise_for_status()

    # Starting balances, only added once per account.
    for acc in ACCOUNTS:
        if acc["balance"] == 0:
            continue
        uid = ids[acc["email"]]
        existing = pb.get("/api/collections/wallet_entries/records", headers=su,
                          params={"filter": f'user = "{uid}" && reason = "موجودی اولیهٔ نمونه"'}).json()["items"]
        if not existing:
            pb.post("/api/collections/wallet_entries/records", headers=su,
                    json={"user": uid, "amount": acc["balance"], "reason": "موجودی اولیهٔ نمونه"}).raise_for_status()
            print(f"credited {acc['balance']:,} to {acc['email']}")
    print("done. password for every demo account:", DEMO_PASSWORD)
    return 0


if __name__ == "__main__":
    sys.exit(main())
