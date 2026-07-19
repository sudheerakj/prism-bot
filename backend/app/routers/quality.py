from fastapi import APIRouter, HTTPException
from .. import analysis
from ..store import store

router = APIRouter()


def _get_run(run_id: str) -> dict:
    run = store.get(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found — it may have expired or the run ID is wrong. Re-run analysis.")
    return run


@router.get("/runs/{run_id}/quality")
def get_quality_summary(run_id: str):
    run = _get_run(run_id)
    return analysis.build_quality_summary(run["calls_by_id"], run["taxonomy"])


@router.get("/runs/{run_id}/coaching-triggers")
def get_coaching_triggers(run_id: str):
    run = _get_run(run_id)
    return analysis.get_coaching_triggers(run["calls_by_id"], run["taxonomy"])
