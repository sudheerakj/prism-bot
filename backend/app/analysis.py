"""
Intent detection & clustering.

Pre-labeled calls (an `intents` array already on the call JSON, from your own upstream
classification) are used as-is — always the most reliable path. Unlabeled calls are classified
by Claude (Anthropic API) when ANTHROPIC_API_KEY is set — see config.py and llm_classify_calls —
falling back to offline TF-IDF/KMeans clustering (cluster_unlabeled) when it isn't set or the
API call fails.
"""
from collections import defaultdict
from itertools import combinations
from . import config, llm


def humanize(slug: str) -> str:
    return slug.replace("_", " ").replace(".", " / ").strip().title()


def get_call_intents(call: dict) -> list[str]:
    """Returns list of 'top.sub' dotted paths for a call, using labeled data if present."""
    labeled = call.get("intents")
    if labeled:
        return [i["path"] for i in labeled if i.get("path")]
    return []  # unlabeled — filled in by cluster_unlabeled


def cluster_unlabeled(calls: list[dict]) -> dict[str, list[str]]:
    """TF-IDF + KMeans fallback clustering for calls with no `intents` label.
    Returns {call_id: ['Unclassified.Cluster N']}.
    Requires scikit-learn/numpy — see requirements-dev.txt. Not installed on the lean Vercel
    deploy by default (kept out for function size limits); if you hit this without the LLM
    enabled and without those packages installed, you'll get a clear ImportError telling you so."""
    unlabeled = [c for c in calls if not c.get("intents")]
    if not unlabeled:
        return {}
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.cluster import KMeans
        import numpy as np
    except ImportError as e:
        raise RuntimeError(
            "No ANTHROPIC_API_KEY set, and scikit-learn/numpy aren't installed for the offline "
            "clustering fallback. Either set ANTHROPIC_API_KEY, or `pip install -r requirements-dev.txt` "
            "locally. This fallback is intentionally excluded from the Vercel deploy for size reasons."
        ) from e

    texts = [
        " ".join(t["text"] for t in c["turns"] if t["speaker"] == "Customer")
        for c in unlabeled
    ]
    texts = [t if t.strip() else "general inquiry" for t in texts]

    if len(unlabeled) < 2:
        return {unlabeled[0]["call_id"]: ["Unclassified.Cluster 1"]}

    vec = TfidfVectorizer(max_features=500, stop_words="english", min_df=1)
    X = vec.fit_transform(texts)
    k = max(1, min(8, len(unlabeled) // 3 or 1))
    km = KMeans(n_clusters=k, n_init=10, random_state=42)
    labels = km.fit_predict(X.toarray())

    # name each cluster by its top TF-IDF terms
    terms = np.array(vec.get_feature_names_out())
    result = {}
    for cluster_id in range(k):
        idxs = [i for i, l in enumerate(labels) if l == cluster_id]
        if not idxs:
            continue
        centroid = np.asarray(X[idxs].mean(axis=0)).ravel()
        top_terms = terms[np.argsort(centroid)[::-1][:2]]
        name = " ".join(t.title() for t in top_terms) or f"Cluster {cluster_id + 1}"
        for i in idxs:
            result[unlabeled[i]["call_id"]] = [f"Unclassified.{name}"]
    return result


def _call_excerpt(call: dict, max_turns: int = 6) -> str:
    lines = [f"{t['speaker']}: {t['text']}" for t in call["turns"][:max_turns]]
    return "\n".join(lines)


def llm_classify_calls(unlabeled: list[dict], known_paths: set[str]) -> dict[str, list[str]]:
    """Batches unlabeled calls to Claude for intent classification. Raises llm.LLMError on failure
    (caller falls back to cluster_unlabeled)."""
    system = (
        "You are an intent classifier for contact-center call transcripts. For each call, assign one "
        "or more intents as dotted paths 'top_level.sub_intent' (snake_case, e.g. 'billing.duplicate_charge'). "
        "Prefer reusing an existing intent path from the provided list if the call genuinely matches one. "
        "Only invent a new path if nothing existing fits. A call can have more than one intent if the "
        "customer raises more than one topic. Respond with ONLY a JSON array, no prose, no markdown fences: "
        '[{"call_id": "...", "paths": ["top.sub", ...]}, ...]'
    )
    result: dict[str, list[str]] = {}
    batch_size = 15
    for i in range(0, len(unlabeled), batch_size):
        batch = unlabeled[i:i + batch_size]
        known_list = "\n".join(sorted(known_paths)) or "(none yet — you're defining the taxonomy)"
        user = (
            f"Existing intent paths (reuse where genuinely applicable):\n{known_list}\n\n"
            f"Calls to classify:\n\n" +
            "\n---\n".join(f"call_id: {c['call_id']}\n{_call_excerpt(c)}" for c in batch)
        )
        parsed = llm.call_json(system, user, max_tokens=2000)
        for item in parsed:
            cid, paths = item.get("call_id"), item.get("paths") or []
            if cid and paths:
                result[cid] = paths
                known_paths.update(paths)
    return result


def resolve_call_intents(calls: list[dict]) -> dict[str, list[str]]:
    """Returns {call_id: [dotted intent paths]} for every call. Pre-labeled calls are used as-is.
    Unlabeled calls go to the LLM classifier if ANTHROPIC_API_KEY is set, else fall back to
    TF-IDF/KMeans clustering."""
    out: dict[str, list[str]] = {}
    known_paths: set[str] = set()
    for c in calls:
        paths = get_call_intents(c)
        if paths:
            out[c["call_id"]] = paths
            known_paths.update(paths)

    unlabeled = [c for c in calls if c["call_id"] not in out]
    if not unlabeled:
        return out

    if config.LLM_ENABLED:
        try:
            out.update(llm_classify_calls(unlabeled, known_paths))
            still_missing = [c for c in unlabeled if c["call_id"] not in out]
            if still_missing:
                out.update(cluster_unlabeled(calls))
            return out
        except llm.LLMError as e:
            print(f"[analysis] LLM classification failed, falling back to clustering: {e}")

    out.update(cluster_unlabeled(calls))
    return out


def build_taxonomy(total_calls: int, call_intents: dict[str, list[str]]) -> list[dict]:
    """Rolls calls up into top-level intents with sub-intents, sorted by volume."""
    total = total_calls or 1
    top_calls: dict[str, set] = defaultdict(set)
    sub_calls: dict[tuple, set] = defaultdict(set)

    for call_id, paths in call_intents.items():
        for path in paths:
            top, _, sub = path.partition(".")
            top_calls[top].add(call_id)
            if sub:
                sub_calls[(top, sub)].add(call_id)

    taxonomy = []
    for top, ids in top_calls.items():
        subs = []
        for (t, sub), sub_ids in sub_calls.items():
            if t != top:
                continue
            subs.append({
                "id": f"{top}.{sub}",
                "name": humanize(sub),
                "pct": round(100 * len(sub_ids) / total, 1),
                "calls": len(sub_ids),
                "call_ids": sorted(sub_ids),
            })
        subs.sort(key=lambda s: -s["calls"])
        taxonomy.append({
            "id": top,
            "name": humanize(top),
            "pct": round(100 * len(ids) / total, 1),
            "calls": len(ids),
            "call_ids": sorted(ids),
            "sub": subs,
        })
    taxonomy.sort(key=lambda t: -t["calls"])
    return taxonomy


def build_cooccurrence(call_intents: dict[str, list[str]]) -> dict[str, list[dict]]:
    """For each top-level intent, which other top-level intents co-occur in the same call, and how often."""
    pair_counts: dict[tuple, int] = defaultdict(int)
    top_call_count: dict[str, int] = defaultdict(int)

    for call_id, paths in call_intents.items():
        tops = sorted({p.partition(".")[0] for p in paths})
        for t in tops:
            top_call_count[t] += 1
        for a, b in combinations(tops, 2):
            pair_counts[(a, b)] += 1

    related: dict[str, list[dict]] = defaultdict(list)
    for (a, b), n in pair_counts.items():
        if top_call_count[a]:
            related[a].append({"id": b, "name": humanize(b), "pct": round(100 * n / top_call_count[a], 1)})
        if top_call_count[b]:
            related[b].append({"id": a, "name": humanize(a), "pct": round(100 * n / top_call_count[b], 1)})

    for k in related:
        related[k].sort(key=lambda r: -r["pct"])
    return related


# ---------- Quality (from an external QM system, via the "quality" field on each call) ----------
# This is INPUT data, not something Prism Bot computes — a real QM system (Verint, NICE, etc.)
# scores calls and that score rides along on the call JSON. Everything below just rolls those
# scores up by intent and flags calls worth a coaching look. See SCHEMA.md for the field shape.

PASS_THRESHOLD = 80.0
CATEGORY_FLAG_THRESHOLD = 65.0


def _quality_calls(calls_by_id: dict, call_ids: list[str]) -> list[dict]:
    """Calls in this set that actually have a quality block (real QM systems don't evaluate 100%)."""
    out = []
    for cid in call_ids:
        c = calls_by_id.get(cid)
        if c and c.get("quality"):
            out.append(c)
    return out


def _avg(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 1) if values else None


def _summarize_calls(evaluated: list[dict]) -> dict:
    scores = [c["quality"]["overall_score"] for c in evaluated]
    passes = [c for c in evaluated if c["quality"].get("pass_fail") == "pass"]
    auto_fails = [c for c in evaluated if c["quality"].get("auto_fail")]

    category_scores: dict[str, list[float]] = defaultdict(list)
    for c in evaluated:
        for cat, detail in (c["quality"].get("categories") or {}).items():
            if "score" in detail:
                category_scores[cat].append(detail["score"])

    return {
        "evaluated_count": len(evaluated),
        "avg_score": _avg(scores),
        "pass_rate": round(100 * len(passes) / len(evaluated), 1) if evaluated else None,
        "auto_fail_count": len(auto_fails),
        "category_avgs": {cat: _avg(vals) for cat, vals in category_scores.items()},
    }


def build_quality_summary(calls_by_id: dict, taxonomy: list[dict]) -> dict:
    """Overall + per-top-level-intent quality rollup, worst-scoring intents first."""
    all_evaluated = [c for c in calls_by_id.values() if c.get("quality")]
    overall = _summarize_calls(all_evaluated)
    overall["total_calls"] = len(calls_by_id)

    by_intent = []
    for intent in taxonomy:
        evaluated = _quality_calls(calls_by_id, intent["call_ids"])
        if not evaluated:
            continue
        summary = _summarize_calls(evaluated)
        summary["id"] = intent["id"]
        summary["name"] = intent["name"]
        summary["total_calls"] = intent["calls"]
        cat_avgs = summary["category_avgs"]
        summary["worst_category"] = min(cat_avgs, key=cat_avgs.get) if cat_avgs else None
        by_intent.append(summary)

    by_intent.sort(key=lambda s: (s["avg_score"] is None, s["avg_score"] or 0))
    return {"overall": overall, "by_intent": by_intent}


def get_coaching_triggers(calls_by_id: dict, taxonomy: list[dict]) -> list[dict]:
    """Calls worth a coaching look: auto-failed, below the pass threshold, or a weak category —
    worst first. Reasons are derived straight from the QM data, not invented."""
    intent_name_by_call: dict[str, str] = {}
    for intent in taxonomy:
        for cid in intent["call_ids"]:
            intent_name_by_call.setdefault(cid, intent["name"])

    triggers = []
    for call_id, call in calls_by_id.items():
        q = call.get("quality")
        if not q:
            continue
        reasons = []
        if q.get("auto_fail"):
            reasons.append(q.get("auto_fail_reason") or "Auto-fail")
        elif q.get("pass_fail") == "fail":
            reasons.append(f"Below pass threshold ({q['overall_score']}%)")
        for cat, detail in (q.get("categories") or {}).items():
            score = detail.get("score")
            if score is not None and score < CATEGORY_FLAG_THRESHOLD:
                reasons.append(f"{humanize(cat)} score low ({score}%)")
        for flag in q.get("flags", []):
            reasons.append(humanize(flag))

        if not reasons:
            continue
        triggers.append({
            "call_id": call_id,
            "date": call["date"],
            "time": call["time"],
            "intent_name": intent_name_by_call.get(call_id, "Unclassified"),
            "overall_score": q["overall_score"],
            "pass_fail": q.get("pass_fail"),
            "evaluation_type": q.get("evaluation_type"),
            "reasons": reasons,
        })

    triggers.sort(key=lambda t: t["overall_score"])
    return triggers
