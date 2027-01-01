# new-zabnto

ZabanTo, rewritten on a new stack:

- **Frontend:** SvelteKit (Svelte 5) and Tailwind CSS v4 (`frontend/`)
- **API:** FastAPI (`backend/`). All money, subscription, and referral rules live here.
- **Database and accounts:** PocketBase (`pocketbase/`)

The old app is the `zabanto` repository. Its content is loaded by an exporter and an importer (see below).

## Layout

```
backend/            FastAPI: content, progress, wallet, race, speech, admin
  app/domain.py     pricing, prize wheel, streak, referral and transfer rules (pure, tested)
  app/race.py       speed-race timing (pure, tested with a fake clock)
  app/services/     wallet (ledger, codes, subscriptions, referrals) and speech stub
  app/routers/      HTTP routes
frontend/           SvelteKit app: home, courses, lessons, stories, exams, race, wallet, admin, sign-in
pocketbase/         schema migration and Dockerfile
scripts/
  export_content.js reads the old repository and writes content.json
  import_content.py loads content.json into PocketBase
  mock_content.py   writes invented mock content in the same format
  seed_dev.py       creates the demo accounts
  dev.sh            runs everything locally with mock data
  smoke_test.py     end-to-end check of the money, referral, race and content flows
docker-compose.yml
```

## Quick start with mock data

This runs the whole app on one machine with invented course content and demo accounts.
You need Python 3.11+, Node 22+, and the PocketBase binary (0.30+) from
<https://github.com/pocketbase/pocketbase/releases>.

```bash
PB_BIN=/path/to/pocketbase ./scripts/dev.sh
```

The script starts PocketBase, the API and the web app, and loads the mock content and
demo accounts the first time. Then open <http://localhost:5173>.

| Account | Password | Role |
| --- | --- | --- |
| `admin@demo.local` | `demo-pass-123` | admin (admin panel at `/admin`), 5,000,000 toman |
| `learner@demo.local` | `demo-pass-123` | member, 2,000,000 toman |
| `friend@demo.local` | `demo-pass-123` | member, referral code `FRND42` |

Press Ctrl-C to stop. Data is kept in `.dev/`; delete that folder to start from scratch.
The mock content is two languages with a few lessons, one story, and one exam. It is
invented and is not course material. The real course is loaded with the steps below.

Manual steps (what the script does) are in the next section.

## Run it locally (manual steps)

You need Node 22+, Python 3.11+, and PocketBase 0.30+.

1. **Start PocketBase with the schema** and create a superuser (the admin account):

   ```bash
   ./pocketbase superuser upsert admin@example.com 'change-me-now'
   ./pocketbase serve --migrationsDir ./pocketbase/pb_migrations
   ```

2. **Load the course content** (run once, or with `--replace` after a fix):

   ```bash
   node scripts/export_content.js /path/to/zabanto content.json
   python3 scripts/import_content.py content.json \
     --email admin@example.com --password 'change-me-now'
   ```

3. **Start the API:**

   ```bash
   cd backend
   python3 -m venv .venv && . .venv/bin/activate
   pip install -e ".[dev]"
   export POCKETBASE_ADMIN_EMAIL=admin@example.com
   export POCKETBASE_ADMIN_PASSWORD='change-me-now'
   uvicorn app.main:app --reload --port 8000
   ```

4. **Start the frontend:**

   ```bash
   cd frontend
   cp .env.example .env
   npm install
   npm run dev
   ```

   Open <http://localhost:5173>.

5. **Make yourself an admin.** Set your user's `role` to `admin` in the PocketBase dashboard. Only a superuser can change that field.

## Tests

```bash
cd backend && . .venv/bin/activate && pytest        # unit and route tests (27)
cd frontend && npm run check && npm run build       # types and production build

# with PocketBase and the API running (add --real-content for the full course):
python3 scripts/smoke_test.py --admin-email admin@example.com --admin-password 'change-me-now'
```

The smoke test creates throwaway accounts. Run it only against a test instance.

## Business rules

These carry over from the old app. Amounts are in toman.

| Rule | Value |
| --- | --- |
| Monthly plan | 1,499,000, 30 days |
| Yearly plan | 12,999,000, 365 days |
| Monthly discount from prize wheel | 5 to 50 percent, valid 30 days, monthly plans only |
| Prize wheel | once per 7 days, needs a 7-day learning streak |
| Referral reward | 500,000 to the inviter and 500,000 to the friend, paid on the friend's first plan purchase |
| Invitations per IP per day | 3 |
| Minimum transfer | 10,000 |
| Subscriptions | stack: a new plan starts when the current one ends |

Every money change is a row in `wallet_entries`. The balance is the sum of those rows.

## Endpoints

- Public content: `/api/languages`, `/api/languages/{lang}/units|lessons|stories|exams|podcasts`, `/api/languages/{lang}/lessons/{position}`, `/api/stories/{id}`, `/api/exams/{id}`, `/api/podcasts/{id}`
- Learner: `/api/me`, `/api/progress` (GET, PUT), `/api/activity`, `/api/stats`
- Wallet: `/api/wallet`, `/api/wallet/redeem|buy|send|spin|card-request`, `/api/referrals/claim`
- Race: `/api/race` (POST create), `/api/race/{code}` (GET), `.../join`, `.../start`, `.../answer`
- Speech: `/api/speech/status`, `/api/speech` (POST, 503 until an engine is installed)
- Admin (role `admin` only): `/api/admin/overview|purchases|users|wallet|codes|card-requests`

## Configuration

| Variable | Where | Purpose |
| --- | --- | --- |
| `POCKETBASE_URL` | API | PocketBase address seen by the API |
| `POCKETBASE_ADMIN_EMAIL` / `POCKETBASE_ADMIN_PASSWORD` | API | Superuser for trusted writes |
| `CORS_ORIGINS` | API | JSON list of allowed browser origins |
| `TTS_MODEL_DIR` | API | Speech model folder (empty means speech is off) |
| `PUBLIC_API_URL` | Frontend | API address the browser calls |
| `PUBLIC_POCKETBASE_URL` | Frontend | PocketBase address the browser calls (sign-in) |

Never commit `.env` files or the PocketBase data folder.

## What is not finished

**Content.** The source has less than the topic counts suggest:

- Full lesson bodies (vocabulary, phrases, and a quiz) exist for 5 lessons per language.
- Stories have full text for 1 per language (2 for Russian). The others are titles only.
- Exam sets exist for English (3) and Russian (3). The other languages have none.
- Exercise banks (grammar practice, examples, word lists) exist only for English.
- Podcast episodes are imported for German (18), but there is no player yet.

The rest of the lessons and stories need their content written or supplied.

**Features not ported yet:**

- **Speech.** The old app used a local neural voice (sherpa-onnx). `backend/app/services/tts.py` is the place for it, and the API returns 503 until it is wired. The UI doesn't show audio buttons yet.
- **Podcast player.**
- **Marketing site.** The old landing pages in `web/` are not rebuilt.
- **Interface translations.** The old `app/zi18n.json` has UI strings. The new app uses Persian only.
- **Old patch layers.** Offline downloads, reminders, terms consent at sign-up, and the design patches in `app/zfix*.js` are not carried over.

**Known limits:**

- The per-IP referral limit is kept in memory, so a restart resets it.
- Money operations are serialised per user within one API process. Running several API instances would need a database-level lock.
- Race rooms are in memory, so they are lost on restart.
- Google sign-in needs the Google provider enabled in the PocketBase dashboard.
