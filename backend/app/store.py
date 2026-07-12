"""
Run persistence. A "run" (one customer + date-range analysis, including its taxonomy,
co-occurrence map, and generated FAQs) is stored as a single JSONB blob per row — simplest
schema that survives serverless functions having no state between invocations, and matches
this app's actual access pattern (always load/save the whole run at once).

Postgres (via Supabase) when config.USE_SUPABASE — required for Vercel, since each request
may hit a cold function with nothing in memory. Falls back to a plain in-memory dict for local
dev without a Supabase project (fine there since uvicorn --reload keeps one long-lived process).

IMPORTANT for callers: get() returns a fresh copy of the run. Any in-place mutation (routers do
this — e.g. run["faqs"][id] = ...) must be followed by an explicit save(run) call, or the
mutation is lost on the next request when running against Postgres.
"""
import uuid
from typing import Optional
from . import config, db

TABLE = "runs"


class RunStore:
    def __init__(self):
        self._local: dict[str, dict] = {}  # used only when USE_SUPABASE is False

    def create(self, customer_id: str, date_from: str, date_to: str, calls: list[dict],
               call_intents: dict, taxonomy: list[dict], related: dict) -> dict:
        run_id = str(uuid.uuid4())[:8]
        run = {
            "id": run_id,
            "customer_id": customer_id,
            "date_from": date_from,
            "date_to": date_to,
            "calls_by_id": {c["call_id"]: c for c in calls},
            "call_intents": call_intents,
            "taxonomy": taxonomy,
            "taxonomy_by_id": {t["id"]: t for t in taxonomy},
            "related": related,
            "faqs": {},
            "faq_seq": 0,
        }
        if config.USE_SUPABASE:
            db.supabase.table(TABLE).insert({
                "id": run_id,
                "customer_id": customer_id,
                "date_from": date_from,
                "date_to": date_to,
                "data": run,
            }).execute()
        else:
            self._local[run_id] = run
        return run

    def get(self, run_id: str) -> Optional[dict]:
        if config.USE_SUPABASE:
            res = db.supabase.table(TABLE).select("data").eq("id", run_id).execute()
            if not res.data:
                return None
            return res.data[0]["data"]
        return self._local.get(run_id)

    def save(self, run: dict) -> None:
        """Persists in-place mutations made to a run dict returned by get()."""
        if config.USE_SUPABASE:
            db.supabase.table(TABLE).update({"data": run}).eq("id", run["id"]).execute()
        else:
            self._local[run["id"]] = run

    def find_intent(self, run: dict, intent_id: str) -> Optional[dict]:
        if "." in intent_id:
            top_id, _, sub_id = intent_id.partition(".")
            top = run["taxonomy_by_id"].get(top_id)
            if not top:
                return None
            return next((s for s in top["sub"] if s["id"] == intent_id), None)
        return run["taxonomy_by_id"].get(intent_id)


store = RunStore()
