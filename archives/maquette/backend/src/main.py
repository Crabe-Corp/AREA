from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.about.about import router as about_router
from src.workflows.workflows import router as workflows_router

app = FastAPI(
    title="AREA Maquette — Application Server (FastAPI)",
    description=(
        "Mini-application AREA (Milestone 1 — Exploration de code).\n"
        "Expose /about.json, /api/workflows et OpenAPI v3 (/docs)."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(about_router)
app.include_router(workflows_router)


@app.get("/", summary="Root Health Endpoint")
def read_root():
    return {
        "status": "ok",
        "message": "AREA Maquette FastAPI is running",
        "docs": "/docs",
        "about": "/about.json",
        "workflows": "/api/workflows",
    }
