import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
DATA_DIR = Path(os.environ.get("PRISM_DATA_DIR", BASE_DIR / "data")).resolve()
FRONTEND_ORIGIN = os.environ.get("PRISM_FRONTEND_ORIGIN", "http://localhost:5173")

# LLM wiring (Anthropic API — separate product/billing from any claude.ai Pro subscription;
# needs a console.anthropic.com API key with billing set up). If unset, the app falls back
# to the offline extractive/clustering logic — see analysis.py and faq_gen.py.
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-4-5-20251001")
LLM_ENABLED = bool(ANTHROPIC_API_KEY)

# Supabase wiring — Postgres (run/FAQ persistence, since serverless functions have no local
# state between invocations) + Storage (source of truth for customers.json / calls*.json,
# replacing the local data/ folder). Get these from your Supabase project settings:
# Project Settings -> API -> Project URL, and the SERVICE ROLE key (not the anon key — this
# runs server-side only and needs to bypass Row Level Security to read/write freely).
# If unset, the app runs in local-file/in-memory mode instead (see ingest.py, store.py) —
# this is what lets you keep developing locally without a Supabase project.
SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_SERVICE_KEY = os.environ.get("SUPABASE_SERVICE_KEY", "")
SUPABASE_BUCKET = os.environ.get("SUPABASE_BUCKET", "prism-data")
USE_SUPABASE = bool(SUPABASE_URL and SUPABASE_SERVICE_KEY)
