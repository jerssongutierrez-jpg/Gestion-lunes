from fastapi import APIRouter, Depends
from backend.db import get_conn, PARQUET
from backend.deps import FilterParams

router = APIRouter()


@router.get("/geografia/departamentos")
def geografia_departamentos(f: FilterParams = Depends()):
    where = f.to_where()
    conn = get_conn()
    rows = conn.execute(f"""
        SELECT
            departamento,
            AVG(puntaje_global) as promedio,
            COUNT(*) as n_estudiantes
        FROM '{PARQUET}'
        WHERE {where} AND puntaje_global IS NOT NULL AND anio >= 2014
        GROUP BY departamento
        ORDER BY promedio DESC
    """).fetchall()
    return [
        {
            "departamento": r[0],
            "promedio": round(r[1], 2),
            "n_estudiantes": r[2],
        }
        for r in rows
    ]
