from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="ICFES Saber 11 API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


def _mount_routers():
    from backend.routers import kpis, filtros, tendencias, geografia
    from backend.routers import instituciones, areas, equidad, modelo, exportar
    app.include_router(kpis.router, prefix="/api")
    app.include_router(filtros.router, prefix="/api")
    app.include_router(tendencias.router, prefix="/api")
    app.include_router(geografia.router, prefix="/api")
    app.include_router(instituciones.router, prefix="/api")
    app.include_router(areas.router, prefix="/api")
    app.include_router(equidad.router, prefix="/api")
    app.include_router(modelo.router, prefix="/api")
    app.include_router(exportar.router, prefix="/api")


_mount_routers()

# Serve React build for production demo (only if dist/ exists)
_dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if _dist.exists():
    app.mount("/", StaticFiles(directory=str(_dist), html=True), name="static")
