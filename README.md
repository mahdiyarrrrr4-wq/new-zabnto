# new-zabnto

ZabanTo rewritten on a new stack:

- **Frontend:** SvelteKit (Svelte 5) + Tailwind CSS v4 (`frontend/`)
- **API:** FastAPI (`backend/`)
- **Database and auth:** PocketBase (`pocketbase/`)

The old app lives in the `zabanto` repository. Its topic lists are imported from
`web/data/*.json` by `scripts/import_topics.py`.

## Layout

```
backend/        FastAPI API (topics, progress, wallet)
frontend/       SvelteKit app (languages, topic lists, sign-in)
pocketbase/     PocketBase migrations (schema)
scripts/        One-off importers for the old site's data
docker-compose.yml
```

## Run it locally

You need Node 22+, Python 3.11+, and PocketBase 0.30+
(<https://pocketbase.io/docs/>).

1. Start PocketBase with the schema and create an admin account:

   ```bash
   ./pocketbase superuser upsert admin@example.com 'change-me-now'
   ./pocketbase serve --migrationsDir ./pocketbase/pb_migrations
   ```

2. Import the topic lists (run once):

   ```bash
   python scripts/import_topics.py /path/to/zabanto/web/data \
     --email admin@example.com --password 'change-me-now'
   ```

3. Start the API:

   ```bash
   cd backend
   python -m venv .venv && . .venv/bin/activate
   pip install -e ".[dev]"
   export POCKETBASE_ADMIN_EMAIL=admin@example.com
   export POCKETBASE_ADMIN_PASSWORD='change-me-now'
   uvicorn app.main:app --reload --port 8000
   ```

4. Start the frontend:

   ```bash
   cd frontend
   cp .env.example .env
   npm install
   npm run dev
   ```

   Open <http://localhost:5173>.

## Tests

```bash
cd backend && . .venv/bin/activate && pytest
cd frontend && npm run check && npm run build
```

## Configuration

| Variable | Where | Purpose |
| --- | --- | --- |
| `POCKETBASE_URL` | API | PocketBase address seen by the API |
| `POCKETBASE_ADMIN_EMAIL` / `POCKETBASE_ADMIN_PASSWORD` | API | Superuser for trusted writes |
| `CORS_ORIGINS` | API | JSON list of allowed browser origins |
| `PUBLIC_API_URL` | Frontend | API address the browser calls |
| `PUBLIC_POCKETBASE_URL` | Frontend | PocketBase address the browser calls (sign-in) |

Never commit `.env` files or the PocketBase data folder.

## Status

Done:

- Schema: topics, progress, wallet ledger (migration `1700000000_init_collections.js`)
- API: languages, topics (by language and level), progress (saved with "scores only go up"), wallet balance
- Frontend: language picker, topic lists with level filter, sign-in and registration
- Import of all 1,706 topic titles from the old site

Not yet ported from the old app:

- Lesson bodies, exercises, flashcards, and timed exams
- Speech (TTS) generation
- Live speed race
- Wallet actions: referral rewards, card and code purchases, prize wheel
- Admin panel and Google sign-in
- Persian UI translation strings (`app/zi18n.json`)
