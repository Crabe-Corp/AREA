from fastapi import FastAPI
from src.about.about import router as about_router
from src.workflows.workflows import router as workflows_router

app = FastAPI(
    title="AREA Application Server API (POC FastAPI)",
    description=(
        "Spécification OpenAPI v3 pour le moteur AREA Tek3.\n"
        "Valide les hypothèses : Contrat OpenAPI, Service Discovery /about.json, "
        "Validation structurelle, Moteur linéaire/conditionnel (≥ 4 REActions) "
        "et Interpolation sécurisée."
    ),
    version="1.0.0",
)

# Branchement des routeurs
app.include_router(about_router)
app.include_router(workflows_router)


@app.get("/", summary="Root Health Endpoint")
def read_root():
    return {
        "status": "ok",
        "message": "AREA FastAPI POC is running",
        "docs": "/docs",
        "redoc": "/redoc",
        "about": "/about.json",
        "workflows": "/api/workflows",
    }
