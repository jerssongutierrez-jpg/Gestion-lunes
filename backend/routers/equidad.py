from fastapi import APIRouter, Depends
from backend.db import get_conn, PARQUET
from backend.deps import FilterParams

router = APIRouter()


@router.get("/equidad/genero")
def equidad_genero(f: FilterParams = Depends()):
    where = f.to_where()
    conn = get_conn()
    rows = conn.execute(f"""
        SELECT anio, genero, AVG(puntaje_global) as promedio
        FROM '{PARQUET}'
        WHERE {where} AND anio >= 2014 AND puntaje_global IS NOT NULL AND genero IS NOT NULL
        GROUP BY anio, genero
        ORDER BY anio, genero
    """).fetchall()
    return [{"anio": r[0], "genero": r[1], "promedio": round(r[2], 2)} for r in rows]


@router.get("/equidad/internet")
def equidad_internet(f: FilterParams = Depends()):
    where = f.to_where()
    conn = get_conn()
    rows = conn.execute(f"""
        SELECT
            acceso_internet,
            PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY puntaje_global) as q1,
            PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY puntaje_global) as mediana,
            PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY puntaje_global) as q3,
            AVG(puntaje_global) as media,
            PERCENTILE_CONT(0.05) WITHIN GROUP (ORDER BY puntaje_global) as whisker_low,
            PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY puntaje_global) as whisker_high
        FROM '{PARQUET}'
        WHERE {where} AND puntaje_global IS NOT NULL AND anio >= 2014
        GROUP BY acceso_internet
    """).fetchall()
    return [
        {
            "acceso_internet": r[0],
            "q1": round(r[1], 2),
            "mediana": round(r[2], 2),
            "q3": round(r[3], 2),
            "media": round(r[4], 2),
            "whisker_low": round(r[5], 2),
            "whisker_high": round(r[6], 2),
        }
        for r in rows
    ]


@router.get("/equidad/educacion-padre")
def equidad_educacion_padre(f: FilterParams = Depends()):
    where = f.to_where()
    conn = get_conn()
    rows = conn.execute(f"""
        SELECT
            nivel_educ_padre,
            AVG(puntaje_global) as promedio,
            COUNT(*) as n
        FROM '{PARQUET}'
        WHERE {where} AND anio >= 2014 AND puntaje_global IS NOT NULL
          AND nivel_educ_padre IS NOT NULL
        GROUP BY nivel_educ_padre
        ORDER BY n DESC
        LIMIT 12
    """).fetchall()
    return [
        {"nivel": r[0], "promedio": round(r[1], 2), "n": r[2]}
        for r in rows
    ]
