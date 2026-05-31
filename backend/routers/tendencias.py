from fastapi import APIRouter, Depends
from backend.db import get_conn, PARQUET
from backend.deps import FilterParams

router = APIRouter()


@router.get("/tendencias/global")
def tendencias_global(f: FilterParams = Depends()):
    where = f.to_where()
    conn = get_conn()
    rows = conn.execute(f"""
        SELECT anio, AVG(puntaje_global) as promedio, COUNT(*) as n_estudiantes
        FROM '{PARQUET}'
        WHERE {where} AND anio >= 2014 AND puntaje_global IS NOT NULL
        GROUP BY anio
        ORDER BY anio
    """).fetchall()
    return [{"anio": r[0], "promedio": round(r[1], 2), "n_estudiantes": r[2]} for r in rows]


@router.get("/tendencias/ingles")
def tendencias_ingles(f: FilterParams = Depends()):
    where = f.to_where()
    conn = get_conn()
    rows = conn.execute(f"""
        SELECT anio, AVG(puntaje_ingles) as promedio
        FROM '{PARQUET}'
        WHERE {where} AND puntaje_ingles IS NOT NULL
        GROUP BY anio
        ORDER BY anio
    """).fetchall()
    return [{"anio": r[0], "promedio": round(r[1], 2)} for r in rows]


@router.get("/tendencias/por-area")
def tendencias_por_area(f: FilterParams = Depends()):
    where = f.to_where()
    conn = get_conn()
    areas = {
        "matematicas": "puntaje_matematicas",
        "lectura": "puntaje_lectura",
        "ingles": "puntaje_ingles",
        "sociales": "puntaje_sociales",
        "naturales": "puntaje_naturales",
    }
    result = []
    for area_label, col in areas.items():
        rows = conn.execute(f"""
            SELECT anio, AVG({col}) as promedio
            FROM '{PARQUET}'
            WHERE {where} AND {col} IS NOT NULL
            GROUP BY anio
            ORDER BY anio
        """).fetchall()
        for r in rows:
            result.append({"anio": r[0], "area": area_label, "promedio": round(r[1], 2)})
    return result
