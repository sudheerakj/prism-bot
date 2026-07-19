# Prism Bot

Call-transcript intent analysis: turns JSON call transcripts into a browsable intent taxonomy,
related-intent co-occurrence, and editable/traceable FAQ drafts.

Full behavior spec: see the original product spec you provided — this implements it against a
real (if intentionally simple) backend, with **no data embedded in the app**. All call/customer
data comes from JSON files you drop into `backend/data/`.

## Architecture

```
backend/   FastAPI. Reads JSON call data from a data folder or Supabase Storage, does intent
           taxonomy rollup, co-occurrence, extractive/LLM FAQ drafting, PII masking. Persists
           run/FAQ state in-memory (local dev) or Supabase Postgres (deployed) — see "Deploying"
           below for when you need which.
frontend/  React (Vite). Setup screen -> Workspace (tabs: Intent Discovery, Related Intents,
           FAQs, Quality, Coaching Triggers, + 1 "soon" placeholder tab) -> transcript drawer,
           modals, toasts.
```

## Run it

**Backend**
```bash
cd backend
python3 -m venv venv && source venv/bin/activate   # optional but recommended
pip install -r requirements.txt
cp .env.example .env   # edit PRISM_DATA_DIR if you want data somewhere other than ./data
uvicorn app.main:app --reload --port 8811
```

**Frontend** (separate terminal)
```bash
cd frontend
npm install
cp .env.example .env   # VITE_API_BASE should point at the backend above
npm run dev
```

Open http://localhost:5173.

## Feeding it your own data

Drop files into `backend/data/` (or wherever `PRISM_DATA_DIR` points, or your Supabase Storage
bucket if deployed — see "Deploying" below):
- `customers.json` — the customer/tenant picker
- one or more `calls*.json` — your call transcripts + metadata

Full field-by-field schema, PII-masking behavior, the two intent-labeling modes (pre-labeled vs.
auto-clustered/LLM fallback), and the optional `quality` field (for QM-system scores, which power
the Quality and Coaching Triggers tabs) are documented in **`backend/data/SCHEMA.md`** — read
that before generating your own files. Two working example sets are included so the app runs out
of the box:
- `calls_acme_sample.json` / `calls_globex_sample.json` — generic SaaS support, no quality data.
- `calls_meridian_bank.json` — a banking customer (retail + credit cards: disputes, wires,
  overdrafts, fraud, card management), 400 calls, ~64% carrying a simulated QM `quality` block
  (compliance/resolution/soft-skills categories, pass/fail, auto-fails, coaching flags) so Quality
  and Coaching Triggers have real data to show.

Both `backend/data/gen_sample.py` and `backend/data/gen_banking_sample.py` show how these were
generated, if useful as a reference for shaping your own generator — dates in both are computed
relative to today (always the last 90 days), not hardcoded, so they stay usable whenever you run
them.

There's no file watcher wired up yet (the spec asked for "point to JSON files," which this
does — see `PRISM_DATA_DIR`); each **Run analysis** click re-reads the folder fresh, so new/edited
files are picked up on the next run without restarting the backend.

## Deploying (Vercel + Supabase, free tier)

This is the recommended path for a hobby deployment — two Vercel projects (frontend + backend)
from this one repo, backed by one Supabase project (Postgres for run/FAQ state, Storage for
your call JSON files). Local-file/in-memory mode (above) still works for local dev without
touching Supabase at all — nothing here is required until you actually want to deploy.

### 1. Create the Supabase project

1. supabase.com → New project (free tier).
2. **SQL Editor** → New query → paste `backend/supabase/schema.sql` → Run. This creates the
   `runs` table (one row per analysis run — see the comment in `backend/app/store.py` for why
   it's a single JSONB blob rather than a normalized schema: it matches how the app actually
   reads/writes, and keeps this whole layer simple for a hobby project).
3. **Project Settings → API** → copy the **Project URL** and the **service_role** secret key
   (not the anon key — the backend needs to bypass Row Level Security).

### 2. Get your data into Supabase Storage

Either:
- **Dashboard**: Storage → New bucket → name it `prism-data`, private → upload `customers.json`
  and your `calls*.json` files directly.
- **Script**: from `backend/`, with `.env` filled in (see below), run
  `python supabase/upload_sample_data.py` — creates the bucket if needed and uploads the
  included sample dataset, so you have something to click through immediately.

### 3. Configure the backend locally and confirm Supabase mode works

```bash
cd backend
cp .env.example .env
# fill in SUPABASE_URL, SUPABASE_SERVICE_KEY, and ANTHROPIC_API_KEY
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8811
curl localhost:8811/api/customers   # should return your uploaded customers.json
```
If both `SUPABASE_URL` and `SUPABASE_SERVICE_KEY` are set, the app automatically switches from
local-file/in-memory mode to Supabase for everything — no other flag needed.

### 4. Deploy the backend to Vercel

- New Project → import this repo → **Root Directory: `backend`**.
- Vercel auto-detects `backend/api/index.py` as a Python serverless function (config already in
  `backend/vercel.json`).
- Add environment variables (Project Settings → Environment Variables): `SUPABASE_URL`,
  `SUPABASE_SERVICE_KEY`, `SUPABASE_BUCKET`, `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`.
- Deploy. Note the resulting URL (e.g. `https://prism-bot-backend.vercel.app`) — your API base
  is that URL + `/api`.
- **Note**: `requirements.txt` deliberately excludes scikit-learn/numpy to keep the function
  small — this means the offline clustering fallback isn't available on Vercel. Keep
  `ANTHROPIC_API_KEY` set so unlabeled calls are classified by Claude instead (see
  `requirements-dev.txt` if you want the offline fallback back for local dev).

### 5. Deploy the frontend to Vercel

- New Project → import this repo again → **Root Directory: `frontend`** (Vercel auto-detects
  Vite).
- Add environment variable `VITE_API_BASE` = your backend URL + `/api` from step 4.
- Deploy.

### Free-tier notes

- Supabase free tier pauses a project after a week with no API activity — the next request just
  wakes it back up (a few seconds' delay), no data loss.
- Vercel's free (Hobby) tier is fine for this — serverless functions, generous request limits
  for personal use.
- Nothing here costs money except Anthropic API usage (Haiku 4.5 is inexpensive — this workload
  is well within a few dollars/month for light personal use).

## LLM wiring (Claude via the Anthropic API)

Both intent classification and FAQ drafting call Claude Haiku 4.5 when `ANTHROPIC_API_KEY` is
set, and fall back to offline logic otherwise (or if a call fails for any reason — network error,
bad JSON back from the model, etc. — logged to the console, not a hard failure).

**Get a key**: console.anthropic.com → Settings → API Keys. This is a separate product/billing
from any claude.ai Pro/Max subscription — a Pro login does not work here, and API usage is
billed per-token, separately.

**Wire it up**:
```bash
cd backend
cp .env.example .env
# edit .env, set ANTHROPIC_API_KEY=sk-ant-... (and make sure billing is set up in Console)
```
That's it — `.env` is loaded automatically on startup (via `python-dotenv`), no restart-proofing
needed beyond restarting the backend once after you add the key.

- **Intent classification** (`backend/app/analysis.py::llm_classify_calls`): calls with no
  `intents` array are batched to Claude, which is given the existing labeled taxonomy and asked
  to reuse those paths where genuinely applicable, or propose new ones. Falls back to
  TF-IDF/KMeans clustering (`cluster_unlabeled`) if the key isn't set or the call fails.
- **FAQ drafting** (`backend/app/faq_gen.py::llm_generate_faq`): grounds the draft strictly in
  the evidencing call excerpts, produces a question + internal guidance + customer-facing answer
  as JSON, instructed to prefer prose over forced bullet lists and to flag when the excerpts
  don't fully resolve the policy. Falls back to the extractive/templated generator on failure.

Model is set via `ANTHROPIC_MODEL` in `.env` (defaults to `claude-haiku-4-5-20251001`).

Everything else — the data model, taxonomy rollup, co-occurrence math, PII masking, traceability
linking, draft/reviewed workflow, CSV export — is real logic, not mocked, independent of the LLM.

## Known simplifications (flagged, not hidden)

- **In-memory run store only in local-file mode.** Runs live in process memory and vanish on
  backend restart when `SUPABASE_URL`/`SUPABASE_SERVICE_KEY` aren't set — expected for local
  dev, and resolved by switching to Supabase mode (see "Deploying"), which is required anyway
  once you're on Vercel.
- **"Push to IVA" / "Feed into knowledge management"** are still coming-soon modals, per spec —
  they need real integrations into your IVA and KM systems, which weren't specified here.
- **PII masking** (`backend/app/pii.py`) is regex-based (digit runs, date-shaped strings, a
  couple of name-intro patterns) — good enough for a prototype, not a substitute for a real
  NER-based redaction pass before anything customer-sensitive goes further downstream.
- **Auto-clustering fallback** (unlabeled calls) is intentionally rough — see above.

## Notes on the two "spec vs. build" decisions I made

1. You asked for JSON-file-driven data with nothing embedded in the app — done via
   `PRISM_DATA_DIR` + `backend/data/SCHEMA.md`. The one seed file included
   (`calls_acme_sample.json`) is there purely so the app has something to show on first run;
   delete/replace it whenever you're ready to point at real data.
2. Rich text editing in the FAQ cards uses `contentEditable` + `document.execCommand`
   (bold/bullet/numbered list) — it's deprecated but still broadly supported and is the
   simplest way to get inline rich text without pulling in an editor library; happy to swap
   for something like TipTap if you want more robust behavior (undo stacks, paste-cleanup, etc.)
   later.
