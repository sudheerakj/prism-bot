-- Run this in the Supabase SQL Editor (Project -> SQL Editor -> New query) once, before
-- first use. One row per analysis run; the whole run (taxonomy, co-occurrence, FAQs) lives
-- in the `data` JSONB column — see backend/app/store.py for why.

create table if not exists runs (
  id text primary key,
  customer_id text not null,
  date_from date not null,
  date_to date not null,
  data jsonb not null,
  created_at timestamptz not null default now()
);

create index if not exists runs_customer_id_idx on runs (customer_id);

-- Row Level Security: enabled, with no policies, so only the SERVICE ROLE key (used
-- server-side by the backend, and which bypasses RLS entirely) can read/write. The anon/public
-- key — if you ever use one client-side — gets nothing. This is deliberate: nothing in this
-- app should ever talk to Supabase directly from the browser.
alter table runs enable row level security;
