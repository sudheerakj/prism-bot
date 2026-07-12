"""
Supabase client (Postgres + Storage). Only initialized when config.USE_SUPABASE is true —
callers must check that first (ingest.py and store.py both do) since this stays None otherwise,
letting local dev run with no Supabase project at all.
"""
from . import config

supabase = None
if config.USE_SUPABASE:
    from supabase import create_client
    supabase = create_client(config.SUPABASE_URL, config.SUPABASE_SERVICE_KEY)
