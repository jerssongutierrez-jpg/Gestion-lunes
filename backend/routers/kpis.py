from fastapi import APIRouter, Depends
from pydantic import BaseModel
from backend.db import get_conn, PARQUET
from backend.deps import FilterParams

router = APIRouter()


class KpisResponse(BaseModel):
    total_estudiantes: int
    promedio_global: float | None
    anio_min: int
    anio_max: int
    total_instituciones: int


@router.get("/kpis", response_model=KpisResponse)
def get_kpis(f: FilterParams = Depends()):
    where = f.to_where()
    conn = get_conn()
    row = conn.execute(f"""
        SELECT
            COUNT(*) as total_estudiantes,
            AVG(puntaje_global) as promedio_global,
            MIN(anio) as anio_min,
            MAX(anio) as anio_max,
            COUNT(DISTINCT nombre_inst) as total_instituciones
        FROM '{PARQUET}'
        WHERE {where}
    """).fetchone()
    return KpisResponse(
        total_estudiantes=row[0],
        promedio_global=round(row[1], 2) if row[1] is not None else None,
        anio_min=row[2],
        anio_max=row[3],
        total_instituciones=row[4],
    )
