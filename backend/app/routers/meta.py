from fastapi import APIRouter, HTTPException
from .. import ingest

router = APIRouter()


@router.get("/customers")
def list_customers():
    try:
        return ingest.load_customers()
    except ingest.IngestError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/data-status")
def data_status():
    return {
        "data_dir": str(ingest.DATA_DIR),
        "files": ingest.list_data_files(),
    }
