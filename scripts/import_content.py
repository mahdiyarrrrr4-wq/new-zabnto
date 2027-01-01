"""Load the output of export_content.js into PocketBase.

    node scripts/export_content.js /path/to/zabanto content.json
    python scripts/import_content.py content.json \
        --pb http://127.0.0.1:8090 --email admin@example.com --password '...' [--replace]

Without --replace the import stops if content already exists. With --replace the
content collections are emptied first, so the import can be run again after a fix.
Personal collections (progress, wallet, purchases, ...) are never touched.
"""

import argparse
import json
import sys
from pathlib import Path

import httpx

CONTENT_COLLECTIONS = ["exam_sets", "podcasts", "stories", "exercise_banks", "lessons", "units", "languages"]


class Pb:
    def __init__(self, url: str, email: str, password: str):
        self.http = httpx.Client(base_url=url, timeout=60)
        r = self.http.post(
            "/api/collections/_superusers/auth-with-password",
            json={"identity": email, "password": password},
        )
        r.raise_for_status()
        self.http.headers["Authorization"] = r.json()["token"]

    def create(self, collection: str, body: dict) -> dict:
        r = self.http.post(f"/api/collections/{collection}/records", json=body)
        if r.status_code >= 400:
            raise RuntimeError(f"{collection}: {r.status_code} {r.text[:300]}")
        return r.json()

    def count(self, collection: str) -> int:
        r = self.http.get(f"/api/collections/{collection}/records", params={"perPage": 1})
        r.raise_for_status()
        return r.json()["totalItems"]

    def clear(self, collection: str) -> None:
        while True:
            r = self.http.get(f"/api/collections/{collection}/records", params={"perPage": 200, "fields": "id"})
            r.raise_for_status()
            items = r.json()["items"]
            if not items:
                return
            for item in items:
                self.http.delete(f"/api/collections/{collection}/records/{item['id']}").raise_for_status()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("content", type=Path)
    parser.add_argument("--pb", default="http://127.0.0.1:8090")
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--replace", action="store_true")
    args = parser.parse_args()

    data = json.loads(args.content.read_text(encoding="utf-8"))
    pb = Pb(args.pb, args.email, args.password)

    existing = {c: pb.count(c) for c in CONTENT_COLLECTIONS}
    if any(existing.values()) and not args.replace:
        print(f"content already present: {existing}. Use --replace to reload.", file=sys.stderr)
        return 1
    if args.replace:
        for c in CONTENT_COLLECTIONS:
            pb.clear(c)
        print("cleared existing content")

    totals = {"lessons": 0, "units": 0, "banks": 0, "stories": 0, "exams": 0, "podcasts": 0}
    for lang in data["languages"]:
        language = pb.create(
            "languages",
            {"code": lang["code"], "name": lang["name"], "word_count": lang["word_count"], "course_key": lang["course_key"]},
        )
        lang_id = language["id"]

        unit_ids = []
        for u in lang["units"]:
            rec = pb.create(
                "units",
                {
                    "language": lang_id,
                    "level": u["level"],
                    "title": u["title"],
                    "position": u["position"],
                    "lesson_count": u["lesson_count"],
                },
            )
            unit_ids.append(rec["id"])
            totals["units"] += 1

        for les in lang["lessons"]:
            pb.create(
                "lessons",
                {
                    "language": lang_id,
                    "unit": unit_ids[les["unit_index"]],
                    "position": les["position"],
                    "level": les["level"],
                    "title": les["title"],
                    "title_fa": les["title_fa"],
                    "body": les["body"],
                },
            )
            totals["lessons"] += 1

        for bank in lang["banks"]:
            pb.create(
                "exercise_banks",
                {"language": lang_id, "key": bank["key"], "kind": bank["kind"], "data": bank["data"]},
            )
            totals["banks"] += 1

        for st in lang["stories"]:
            pb.create(
                "stories",
                {
                    "language": lang_id,
                    "position": st["position"],
                    "level": st["level"],
                    "title": st["title"],
                    "title_fa": st["title_fa"],
                    "sentences": {"lines": st["sentences"], "questions": st["questions"]} if st["sentences"] else None,
                },
            )
            totals["stories"] += 1

        for ex in lang["exams"]:
            pb.create(
                "exam_sets",
                {
                    "language": lang_id,
                    "exam": ex["exam"],
                    "level": ex["level"],
                    "name": ex["name"],
                    "minutes": ex["minutes"],
                    "sections": ex["sections"],
                },
            )
            totals["exams"] += 1

    for pod in data.get("podcasts", []):
        lang_rec = next(iter(pb.http.get("/api/collections/languages/records", params={"filter": f'code = "{pod["language"]}"'}).json()["items"]), None)
        if lang_rec is None:
            continue
        pb.create(
            "podcasts",
            {
                "language": lang_rec["id"],
                "episode": pod["episode"],
                "level": pod["level"],
                "title": pod["title"],
                "title_fa": pod["title_fa"],
                "data": pod["data"],
            },
        )
        totals["podcasts"] += 1

    print("imported:", json.dumps(totals))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
