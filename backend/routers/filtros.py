from fastapi import APIRouter
from pydantic import BaseModel
from backend.db import get_conn, PARQUET

router = APIRouter()


class FiltrosOpciones(BaseModel):
    departments: list[str]
    municipalities: list[str]
    strata: list[str]
    zones: list[str]
    school_types: list[str]
    genders: list[str]
    years: list[int]


@router.get("/filtros/opciones", response_model=FiltrosOpciones)
def get_filtros_opciones():
    conn = get_conn()

    def unique(col: str) -> list:
        rows = conn.execute(
            f"SELECT DISTINCT {col} FROM '{PARQUET}' WHERE {col} IS NOT NULL ORDER BY {col}"
        ).fetchall()
        return [r[0] for r in rows]

    return FiltrosOpciones(
        departments=unique("departamento"),
        municipalities=unique("municipio"),
        strata=unique("estrato"),
        zones=unique("zona"),
        school_types=unique("tipo_colegio"),
        genders=unique("genero"),
        years=[r[0] for r in conn.execute(
            f"SELECT DISTINCT anio FROM '{PARQUET}' WHERE anio IS NOT NULL ORDER BY anio"
        ).fetchall()],
    )
