import json
from datetime import date
from pathlib import Path
from . import config, db

DATA_DIR = config.DATA_DIR


class IngestError(Exception):
    pass


def _validate_customers(data: list[dict]):
    for c in data:
        if "id" not in c or "name" not in c:
            raise IngestError(f"customers.json entry missing id/name: {c}")


def _validate_call(c: dict, source: str):
    required = ["call_id", "customer_id", "date", "time", "duration_seconds", "turns"]
    missing = [k for k in required if k not in c]
    if missing:
        raise IngestError(f"{source}: call missing fields {missing}: {c.get('call_id', '?')}")


# ---------- Supabase Storage backend ----------

def _storage_load_customers() -> list[dict]:
    try:
        raw = db.supabase.storage.from_(config.SUPABASE_BUCKET).download("customers.json")
    except Exception as e:
        raise IngestError(
            f"Couldn't read customers.json from Supabase Storage bucket '{config.SUPABASE_BUCKET}': {e}. "
            "See backend/data/SCHEMA.md and upload it via the Supabase dashboard or supabase-py."
        )
    data = json.loads(raw)
    _validate_customers(data)
    return data


def _storage_load_all_calls() -> list[dict]:
    try:
        files = db.supabase.storage.from_(config.SUPABASE_BUCKET).list()
    except Exception as e:
        raise IngestError(f"Couldn't list Supabase Storage bucket '{config.SUPABASE_BUCKET}': {e}")

    call_files = [f["name"] for f in files if f["name"].startswith("calls") and f["name"].endswith(".json")]
    if not call_files:
        raise IngestError(
            f"No calls*.json files found in Supabase Storage bucket '{config.SUPABASE_BUCKET}'. "
            "See backend/data/SCHEMA.md."
        )

    calls_by_id: dict[str, dict] = {}
    for name in call_files:
        raw = db.supabase.storage.from_(config.SUPABASE_BUCKET).download(name)
        try:
            calls = json.loads(raw)
        except json.JSONDecodeError as e:
            raise IngestError(f"{name}: invalid JSON ({e})")
        for c in calls:
            _validate_call(c, name)
            calls_by_id[c["call_id"]] = c
    return list(calls_by_id.values())


def _storage_list_files() -> list[str]:
    try:
        return sorted(f["name"] for f in db.supabase.storage.from_(config.SUPABASE_BUCKET).list())
    except Exception:
        return []


# ---------- Local filesystem backend (dev fallback, no Supabase project needed) ----------

def _local_load_customers() -> list[dict]:
    path = DATA_DIR / "customers.json"
    if not path.exists():
        raise IngestError(f"customers.json not found in {DATA_DIR}. See backend/data/SCHEMA.md.")
    with open(path) as f:
        data = json.load(f)
    _validate_customers(data)
    return data


def _local_load_all_calls() -> list[dict]:
    calls_by_id: dict[str, dict] = {}
    files = sorted(DATA_DIR.glob("calls*.json"))
    if not files:
        raise IngestError(f"No calls*.json files found in {DATA_DIR}. See backend/data/SCHEMA.md.")
    for path in files:
        try:
            with open(path) as f:
                calls = json.load(f)
        except json.JSONDecodeError as e:
            raise IngestError(f"{path.name}: invalid JSON ({e})")
        for c in calls:
            _validate_call(c, path.name)
            calls_by_id[c["call_id"]] = c
    return list(calls_by_id.values())


def _local_list_files() -> list[str]:
    if not DATA_DIR.exists():
        return []
    return sorted(p.name for p in DATA_DIR.glob("*.json"))


# ---------- Public API — dispatches to whichever backend is configured ----------

def load_customers() -> list[dict]:
    return _storage_load_customers() if config.USE_SUPABASE else _local_load_customers()


def load_all_calls() -> list[dict]:
    return _storage_load_all_calls() if config.USE_SUPABASE else _local_load_all_calls()


def list_data_files() -> list[str]:
    return _storage_list_files() if config.USE_SUPABASE else _local_list_files()


def filter_calls(calls: list[dict], customer_id: str, date_from: str, date_to: str) -> list[dict]:
    d_from = date.fromisoformat(date_from)
    d_to = date.fromisoformat(date_to)
    out = []
    for c in calls:
        if c["customer_id"] != customer_id:
            continue
        try:
            d = date.fromisoformat(c["date"])
        except ValueError:
            continue
        if d_from <= d <= d_to:
            out.append(c)
    return out
