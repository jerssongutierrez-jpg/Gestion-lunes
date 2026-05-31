from fastapi import APIRouter, Depends, HTTPException, Query
from urllib.parse import unquote
from backend.db import get_conn, PARQUET
from backend.deps import FilterParams

router = APIRouter()


@router.get("/instituciones/ranking")
def instituciones_ranking(
    top_n: int = Query(default=20, ge=1, le=1000),
    f: FilterParams = Depends(),
):
    where = f.to_where()
    conn = get_conn()
    rows = conn.execute(f"""
        SELECT
            nombre_inst,
            AVG(puntaje_global) as promedio,
            tipo_colegio,
            municipio,
            COUNT(*) as n_estudiantes
        FROM '{PARQUET}'
        WHERE {where} AND puntaje_global IS NOT NULL AND anio >= 2014
        GROUP BY nombre_inst, tipo_colegio, municipio
        ORDER BY promedio DESC
        LIMIT {top_n}
    """).fetchall()
    return [
        {
            "nombre": r[0],
            "promedio": round(r[1], 2),
            "tipo_colegio": r[2],
            "municipio": r[3],
            "n_estudiantes": r[4],
        }
        for r in rows
    ]


@router.get("/instituciones/comparar/{nombre}")
def instituciones_comparar(nombre: str, f: FilterParams = Depends()):
    nombre = unquote(nombre)
    conn = get_conn()

    esc_nombre = nombre.replace("'", "''")
    where_inst = f"nombre_inst = '{esc_nombre}' AND puntaje_global IS NOT NULL AND anio >= 2014"
    inst_rows = conn.execute(f"""
        SELECT anio, AVG(puntaje_global) as promedio
        FROM '{PARQUET}'
        WHERE {where_inst}
        GROUP BY anio ORDER BY anio
    """).fetchall()

    if not inst_rows:
        raise HTTPException(status_code=404, detail=f"Institución '{nombre}' no encontrada")

    where_nac = "puntaje_global IS NOT NULL AND anio >= 2014"
    nac_rows = conn.execute(f"""
        SELECT anio, AVG(puntaje_global) as promedio
        FROM '{PARQUET}'
        WHERE {where_nac}
        GROUP BY anio ORDER BY anio
    """).fetchall()

    return {
        "institucion": [{"anio": r[0], "promedio": round(r[1], 2)} for r in inst_rows],
        "nacional": [{"anio": r[0], "promedio": round(r[1], 2)} for r in nac_rows],
    }


@router.get("/instituciones/mejora")
def instituciones_mejora(
    year_from: int = Query(default=2014, ge=2014, le=2022),
    year_to: int = Query(default=2022, ge=2014, le=2022),
    f: FilterParams = Depends(),
):
    where = f.to_where()
    conn = get_conn()
    rows = conn.execute(f"""
        WITH base AS (
            SELECT
                nombre_inst,
                AVG(CASE WHEN anio = {year_from} THEN puntaje_global END) as avg_from,
                AVG(CASE WHEN anio = {year_to} THEN puntaje_global END) as avg_to
            FROM '{PARQUET}'
            WHERE {where} AND puntaje_global IS NOT NULL AND anio >= 2014
              AND anio IN ({year_from}, {year_to})
            GROUP BY nombre_inst
        )
        SELECT nombre_inst, avg_to - avg_from as delta
        FROM base
        WHERE avg_from IS NOT NULL AND avg_to IS NOT NULL
        ORDER BY delta DESC
        LIMIT 20
    """).fetchall()
    return [{"nombre": r[0], "delta": round(r[1], 2)} for r in rows]
