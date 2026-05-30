from fastapi import APIRouter, Depends
from backend.db import get_conn, PARQUET
from backend.deps import FilterParams
from backend.modeling import varianza_entre_instituciones_por_area

router = APIRouter()

AREAS_COLS = {
    "matematicas": "puntaje_matematicas",
    "lectura": "puntaje_lectura",
    "ingles": "puntaje_ingles",
    "sociales": "puntaje_sociales",
    "naturales": "puntaje_naturales",
    "global": "puntaje_global",
}


@router.get("/areas/promedios")
def areas_promedios(f: FilterParams = Depends()):
    where = f.to_where()
    conn = get_conn()
    result = []
    for area_label, col in AREAS_COLS.items():
        extra = " AND anio >= 2014" if col == "puntaje_global" else ""
        row = conn.execute(f"""
            SELECT AVG({col})
            FROM '{PARQUET}'
            WHERE {where} AND {col} IS NOT NULL{extra}
        """).fetchone()
        result.append({
            "area": area_label,
            "promedio": round(row[0], 2) if row[0] is not None else None,
        })
    return result


@router.get("/areas/varianza")
def areas_varianza(f: FilterParams = Depends()):
    where = f.to_where()
    conn = get_conn()
    cols = list(AREAS_COLS.values()) + ["nombre_inst", "anio"]
    select_cols = ", ".join(cols)
    df = conn.execute(f"""
        SELECT {select_cols}
        FROM '{PARQUET}'
        WHERE {where}
        LIMIT 200000
    """).df()
    result_df = varianza_entre_instituciones_por_area(df)
    return result_df.to_dict(orient="records")


@router.get("/areas/tendencias")
def areas_tendencias(f: FilterParams = Depends()):
    where = f.to_where()
    conn = get_conn()
    areas_for_trends = {k: v for k, v in AREAS_COLS.items() if k != "global"}
    result = []
    for area_label, col in areas_for_trends.items():
        rows = conn.execute(f"""
            SELECT anio, AVG({col}) as promedio
            FROM '{PARQUET}'
            WHERE {where} AND {col} IS NOT NULL
            GROUP BY anio ORDER BY anio
        """).fetchall()
        for r in rows:
            result.append({"anio": r[0], "area": area_label, "promedio": round(r[1], 2)})
    return result
