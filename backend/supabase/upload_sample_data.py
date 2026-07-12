"""
One-off helper: uploads backend/data/customers.json and calls_acme_sample.json into your
Supabase Storage bucket, so you have something to run against without hand-uploading via
the dashboard. Requires SUPABASE_URL and SUPABASE_SERVICE_KEY in backend/.env (or the
environment) — same as the backend itself.

Usage (from backend/):
    python supabase/upload_sample_data.py
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import config  # noqa: E402

if not config.USE_SUPABASE:
    print("SUPABASE_URL / SUPABASE_SERVICE_KEY not set (check backend/.env) — nothing to do.")
    sys.exit(1)

from supabase import create_client  # noqa: E402

supabase = create_client(config.SUPABASE_URL, config.SUPABASE_SERVICE_KEY)
bucket = config.SUPABASE_BUCKET
data_dir = Path(__file__).resolve().parent.parent / "data"

# Create the bucket if it doesn't exist yet (private — service role only).
existing = [b.name for b in supabase.storage.list_buckets()]
if bucket not in existing:
    supabase.storage.create_bucket(bucket, options={"public": False})
    print(f"Created bucket '{bucket}'")

for filename in ["customers.json", "calls_acme_sample.json"]:
    path = data_dir / filename
    if not path.exists():
        print(f"Skipping {filename} (not found locally)")
        continue
    with open(path, "rb") as f:
        supabase.storage.from_(bucket).upload(
            filename, f, file_options={"content-type": "application/json", "upsert": "true"}
        )
    print(f"Uploaded {filename}")

print("Done. Files in bucket:", [f["name"] for f in supabase.storage.from_(bucket).list()])
