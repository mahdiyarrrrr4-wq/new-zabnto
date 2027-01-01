"""Import the topic lists of the old ZabanTo site into PocketBase.

Reads web/data/<lang>.json from the old repository. Each file has a "T" list of
[title, level] pairs in lesson order. Run once against an empty `topics` table:

    python scripts/import_topics.py /path/to/zabanto/web/data \
        --pb http://127.0.0.1:8090 --email admin@example.com --password '...'

Only the topic list is imported here. Lesson bodies still need their own import.
"""

import argparse
import json
import sys
from pathlib import Path

import httpx

LANGS = ["de", "en", "tr", "fr", "es", "ru", "ar"]


def load_topics(data_dir: Path, lang: str) -> list[tuple[str, str]]:
    raw = json.loads((data_dir / f"{lang}.json").read_text(encoding="utf-8"))
    return [(title, level) for title, level in raw["T"]]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("data_dir", type=Path)
    parser.add_argument("--pb", default="http://127.0.0.1:8090")
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    plan = {lang: load_topics(args.data_dir, lang) for lang in LANGS if (args.data_dir / f"{lang}.json").exists()}
    for lang, topics in plan.items():
        print(f"{lang}: {len(topics)} topics")
    if args.dry_run:
        return 0

    with httpx.Client(base_url=args.pb, timeout=15) as client:
        r = client.post(
            "/api/collections/_superusers/auth-with-password",
            json={"identity": args.email, "password": args.password},
        )
        r.raise_for_status()
        client.headers["Authorization"] = r.json()["token"]

        created = 0
        for lang, topics in plan.items():
            for position, (title, level) in enumerate(topics):
                r = client.post(
                    "/api/collections/topics/records",
                    json={"lang": lang, "level": level, "title": title, "position": position},
                )
                if r.status_code >= 400:
                    print(f"failed {lang} #{position}: {r.text[:200]}", file=sys.stderr)
                    return 1
                created += 1
        print(f"created {created} topics")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
