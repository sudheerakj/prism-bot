# Data folder contract

**Two ways to supply this data**, same JSON shape either way:
- **Local file mode** (no Supabase project): drop files into this folder, or point
  `PRISM_DATA_DIR` at another folder — see `backend/.env.example`.
- **Supabase Storage mode** (required for the Vercel deployment): upload the same files to your
  `prism-data` bucket instead — see the "Deploying" section in the top-level README. Everything
  below describes the file *contents*, which are identical in both modes.

Nothing is embedded in the app itself either way.

## Quality scores (optional, from your QM system)

If a call already has a quality evaluation from an external QM system (Verint, NICE, etc.), attach
it as an optional `quality` block — this is treated as **input data**, not something Prism Bot
computes itself:

```json
"quality": {
  "overall_score": 87.5,
  "pass_fail": "pass",
  "auto_fail": false,
  "auto_fail_reason": null,
  "categories": {
    "compliance": { "score": 95.0, "weight": 0.3 },
    "resolution": { "score": 85.0, "weight": 0.4 },
    "soft_skills": { "score": 82.0, "weight": 0.3 }
  },
  "flags": [],
  "evaluation_type": "auto",
  "evaluator": "QM-AutoEval-3",
  "evaluated_at": "2026-05-03"
}
```

Notes:
- Omit the whole `quality` block for calls that weren't evaluated — real QM systems don't score
  every call, and the Quality tab's rollups only average over calls that actually have one.
- `pass_fail` follows your QM system's own threshold; `auto_fail` is a separate hard-fail flag
  for a critical miss (e.g. skipped ID verification) that should surface regardless of the
  overall score — set `auto_fail_reason` when true.
- `categories` keys are free-form (use whatever your QM system's rubric calls them); the Quality
  tab reports on whatever keys are actually present rather than expecting fixed ones.
- `flags` is an optional list of specific issue codes (e.g. `"missed_disclosure"`) surfaced
  verbatim on the Coaching Triggers tab alongside the category/pass-fail reasons.

## Required files

### `customers.json`
```json
[
  { "id": "acme", "name": "Acme Corp" },
  { "id": "globex", "name": "Globex Inc" }
]
```

### One or more call files
Any filename matching `calls*.json`. Each is a JSON array of call objects. You can split calls across
as many files as you like (e.g. `calls_acme_2026-01.json`, `calls_acme_2026-02.json`) — they're merged
on load, keyed by `call_id`.

```json
[
  {
    "call_id": "C-10231",
    "customer_id": "acme",
    "date": "2026-04-02",
    "time": "09:14",
    "duration_seconds": 402,
    "turns": [
      { "speaker": "Agent", "text": "Thanks for calling Acme support, can I get your name and date of birth to verify your account?" },
      { "speaker": "Customer", "text": "Sure, it's Jane Doe, DOB 03/14/1985." },
      { "speaker": "Agent", "text": "Great, verified. How can I help today?" },
      { "speaker": "Customer", "text": "I was charged twice for my subscription this month." },
      { "speaker": "Agent", "text": "Let me pull that up, one moment." },
      { "speaker": "Agent", "text": "I see the duplicate charge, I'll refund it now, 3-5 business days." },
      { "speaker": "Customer", "text": "Great, thanks. Also, while I have you, how do I update my card on file?" },
      { "speaker": "Agent", "text": "You can do that in Settings > Billing, or I can walk you through it." },
      { "speaker": "Customer", "text": "I've got it, thanks. That's all." },
      { "speaker": "Agent", "text": "Great, have a good day, goodbye." }
    ],

    // OPTIONAL — see "Intent labeling modes" below
    "intents": [
      { "path": "billing.duplicate_charge" },
      { "path": "account.update_payment_method" }
    ]
  }
]
```

Field notes:
- `call_id`, `customer_id`, `date`, `time`, `duration_seconds`, `turns` are required.
- `turns[].speaker` must be `"Agent"` or `"Customer"`.
- PII: send raw text, the backend masks name/DOB/account-number-shaped patterns before anything
  is ever returned to the frontend. Don't pre-mask — masking is centralized so it's consistent.

## Intent labeling modes

The backend supports two modes, auto-detected per call:

1. **Labeled mode** — the call JSON includes an `intents` array of `{ "path": "top.sub" }` objects
   (dot-separated top-level.sub-intent, e.g. `"billing.duplicate_charge"`). Use this once you have
   real intents from your own classifier/LLM step upstream. This is the recommended path for
   production-quality taxonomy.
2. **Unlabeled fallback** — if a call has no `intents` field, the backend TF-IDF/KMeans-clusters
   its transcript text against the rest of the unlabeled pool in the same run and assigns it a
   generated cluster label (`"Cluster 3"` etc.) under a synthetic top-level bucket `"Unclassified"`.
   This keeps the pipeline functional with zero labeling, but real intent names/taxonomy quality
   will be far better once you feed labeled data (from your own LLM intent-classification step —
   see `backend/app/analysis.py::classify_call` for the swap-in point).

Co-occurrence (Related Intents) is computed directly from calls whose `intents` array has 2+ entries.

## Where FAQ generation gets its grounding

FAQ drafts are generated per selected intent from the evidencing calls' turns (extractive: pulls the
customer's core ask + agent's resolution as sources, then lightly templated). This is a placeholder
generator — swap `backend/app/faq_gen.py::generate_faq` for a call to your LLM of choice for real
production copy; the extractive version keeps the app fully functional offline.
