import csv
import io
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from .. import ingest, analysis
from ..models import RunCreate
from ..snippets import make_snippet, make_full_transcript
from ..store import store

router = APIRouter()


@router.post("/runs")
def create_run(body: RunCreate):
    try:
        all_calls = ingest.load_all_calls()
    except ingest.IngestError as e:
        raise HTTPException(status_code=404, detail=str(e))

    calls = ingest.filter_calls(all_calls, body.customer_id, body.date_from, body.date_to)
    if not calls:
        raise HTTPException(
            status_code=422,
            detail=f"No calls found for customer '{body.customer_id}' between {body.date_from} and {body.date_to}.",
        )

    call_intents = analysis.resolve_call_intents(calls)
    taxonomy = analysis.build_taxonomy(len(calls), call_intents)
    related = analysis.build_cooccurrence(call_intents)

    run = store.create(body.customer_id, body.date_from, body.date_to, calls, call_intents, taxonomy, related)
    return {
        "run_id": run["id"],
        "customer_id": run["customer_id"],
        "date_from": run["date_from"],
        "date_to": run["date_to"],
        "call_count": len(calls),
    }


def _get_run(run_id: str) -> dict:
    run = store.get(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found — it may have expired or the run ID is wrong. Re-run analysis.")
    return run


def _public_intent(intent: dict) -> dict:
    out = {k: v for k, v in intent.items() if k != "call_ids"}
    if "sub" in intent:
        out["sub"] = [{k: v for k, v in s.items() if k != "call_ids"} for s in intent["sub"]]
    return out


@router.get("/runs/{run_id}/intents")
def get_intents(run_id: str):
    run = _get_run(run_id)
    return [_public_intent(t) for t in run["taxonomy"]]


@router.get("/runs/{run_id}/intents/{intent_id}/calls")
def get_intent_calls(run_id: str, intent_id: str):
    run = _get_run(run_id)
    intent = store.find_intent(run, intent_id)
    if not intent:
        raise HTTPException(status_code=404, detail="Intent not found")
    calls = [run["calls_by_id"][cid] for cid in intent["call_ids"] if cid in run["calls_by_id"]]
    return {
        "id": intent["id"],
        "name": intent["name"],
        "count": len(calls),
        "snippets": [make_snippet(c) for c in calls],
    }


@router.get("/runs/{run_id}/calls/{call_id}")
def get_full_call(run_id: str, call_id: str):
    run = _get_run(run_id)
    call = run["calls_by_id"].get(call_id)
    if not call:
        raise HTTPException(status_code=404, detail="Call not found in this run")
    return make_full_transcript(call)


@router.get("/runs/{run_id}/related/{intent_id}")
def get_related(run_id: str, intent_id: str, exclude: str = ""):
    run = _get_run(run_id)
    intent = run["taxonomy_by_id"].get(intent_id)
    if not intent:
        raise HTTPException(status_code=404, detail="Top-level intent not found")
    excluded = set(exclude.split(",")) if exclude else set()
    rel = [r for r in run["related"].get(intent_id, []) if r["id"] not in excluded and r["id"] != intent_id]
    return {"id": intent_id, "name": intent["name"], "pct": intent["pct"], "related": rel}


@router.get("/runs/{run_id}/export/related.csv")
def export_related_csv(run_id: str, selected: str = ""):
    run = _get_run(run_id)
    selected_ids = selected.split(",") if selected else list(run["taxonomy_by_id"].keys())
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["customer_id", "date_from", "date_to", "selected_intent", "related_intent", "co_occurrence_pct"])
    for sid in selected_ids:
        intent = run["taxonomy_by_id"].get(sid)
        if not intent:
            continue
        for r in run["related"].get(sid, []):
            w.writerow([run["customer_id"], run["date_from"], run["date_to"], intent["name"], r["name"], r["pct"]])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=related_intents_{run_id}.csv"},
    )
