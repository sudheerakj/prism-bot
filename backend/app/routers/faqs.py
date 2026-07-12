import csv
import io
import re
from datetime import datetime
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from ..models import FaqGenerate, FaqUpdate, SourceAdd
from ..faq_gen import generate_faq
from ..snippets import make_snippet
from ..store import store

router = APIRouter()


def _get_run(run_id: str) -> dict:
    run = store.get(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found — it may have expired or the run ID is wrong. Re-run analysis.")
    return run


def _public_faq(faq: dict) -> dict:
    return {k: v for k, v in faq.items() if k != "_snippets"}


@router.post("/runs/{run_id}/faqs/generate")
def generate_faqs(run_id: str, body: FaqGenerate):
    run = _get_run(run_id)
    intent_ids = body.intent_ids or [t["id"] for t in run["taxonomy"][:5]]  # fallback: top 5 by volume

    created = []
    for iid in intent_ids:
        intent = store.find_intent(run, iid)
        if not intent:
            continue
        run["faq_seq"] += 1
        faq_id = f"faq-{run['faq_seq']}"
        faq = generate_faq(intent, run["calls_by_id"], faq_id)
        run["faqs"][faq_id] = faq
        created.append(_public_faq(faq))
    store.save(run)
    return created


@router.get("/runs/{run_id}/faqs")
def list_faqs(run_id: str):
    run = _get_run(run_id)
    return [_public_faq(f) for f in run["faqs"].values()]


@router.put("/runs/{run_id}/faqs/{faq_id}")
def update_faq(run_id: str, faq_id: str, body: FaqUpdate):
    run = _get_run(run_id)
    faq = run["faqs"].get(faq_id)
    if not faq:
        raise HTTPException(status_code=404, detail="FAQ not found")

    changed = False
    for field in ("question", "internal", "customer"):
        val = getattr(body, field)
        if val is not None and val != faq[field]:
            faq[field] = val
            changed = True

    if changed:
        faq["status"] = "draft"

    if body.mark_reviewed:
        faq["status"] = "reviewed"
        faq["savedAt"] = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")

    store.save(run)
    return _public_faq(faq)


@router.get("/runs/{run_id}/faqs/{faq_id}/candidate-sources")
def candidate_sources(run_id: str, faq_id: str):
    run = _get_run(run_id)
    faq = run["faqs"].get(faq_id)
    if not faq:
        raise HTTPException(status_code=404, detail="FAQ not found")
    top_id = faq["intentId"].split(".")[0]
    intent = run["taxonomy_by_id"].get(top_id)
    if not intent:
        return []
    attached = {s["snippetId"] for s in faq["sources"]}
    candidates = [cid for cid in intent["call_ids"] if cid not in attached]
    return [make_snippet(run["calls_by_id"][cid]) for cid in candidates if cid in run["calls_by_id"]]


@router.post("/runs/{run_id}/faqs/{faq_id}/sources")
def add_source(run_id: str, faq_id: str, body: SourceAdd):
    run = _get_run(run_id)
    faq = run["faqs"].get(faq_id)
    if not faq:
        raise HTTPException(status_code=404, detail="FAQ not found")
    call = run["calls_by_id"].get(body.call_id)
    if not call:
        raise HTTPException(status_code=404, detail="Call not found")
    top_id = faq["intentId"].split(".")[0]
    faq["sources"].append({"intentId": top_id, "subId": faq["intentId"], "snippetId": body.call_id})
    store.save(run)
    return _public_faq(faq)


@router.delete("/runs/{run_id}/faqs/{faq_id}/sources/{snippet_id}")
def remove_source(run_id: str, faq_id: str, snippet_id: str):
    run = _get_run(run_id)
    faq = run["faqs"].get(faq_id)
    if not faq:
        raise HTTPException(status_code=404, detail="FAQ not found")
    faq["sources"] = [s for s in faq["sources"] if s["snippetId"] != snippet_id]
    store.save(run)
    return _public_faq(faq)


@router.get("/runs/{run_id}/faqs/{faq_id}/sources/{snippet_id}")
def get_source_snippet(run_id: str, faq_id: str, snippet_id: str):
    run = _get_run(run_id)
    faq = run["faqs"].get(faq_id)
    if not faq or not any(s["snippetId"] == snippet_id for s in faq["sources"]):
        raise HTTPException(status_code=404, detail="Source not found")
    call = run["calls_by_id"].get(snippet_id)
    if not call:
        raise HTTPException(status_code=404, detail="Call not found in this run")
    return make_snippet(call)


def _strip_html(html: str) -> str:
    return re.sub(r"<[^>]+>", " ", html or "").strip()


@router.get("/runs/{run_id}/export/faqs.csv")
def export_faqs_csv(run_id: str):
    run = _get_run(run_id)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["question", "internal_guidance", "customer_facing_answer", "status", "saved_at", "source_call_ids"])
    for faq in run["faqs"].values():
        w.writerow([
            faq["question"],
            _strip_html(faq["internal"]),
            _strip_html(faq["customer"]),
            faq["status"],
            faq["savedAt"] or "",
            ";".join(s["snippetId"] for s in faq["sources"]),
        ])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=faqs_{run_id}.csv"},
    )
