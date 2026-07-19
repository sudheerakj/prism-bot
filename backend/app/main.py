from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routers import meta, runs, faqs, quality

app = FastAPI(title="Prism Bot API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten to PRISM_FRONTEND_ORIGIN before any real deployment
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(meta.router, prefix="/api")
app.include_router(runs.router, prefix="/api")
app.include_router(faqs.router, prefix="/api")
app.include_router(quality.router, prefix="/api")


@app.get("/api/health")
def health():
    return {"status": "ok"}
