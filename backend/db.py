from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parent.parent
PARQUET = str(ROOT / "data" / "processed" / "dataset_consolidado.parquet")


def get_conn() -> duckdb.DuckDBPyConnection:
    return duckdb.connect()


def build_where(
    year_start: int = 2010,
    year_end: int = 2022,
    departments: list[str] = [],
    municipalities: list[str] = [],
    genders: list[str] = [],
    zones: list[str] = [],
    strata: list[str] = [],
    school_types: list[str] = [],
) -> str:
    clauses = [f"anio >= {year_start}", f"anio <= {year_end}"]
    if departments:
        deps = ", ".join(f"'{d.replace(chr(39), chr(39)*2)}'" for d in departments)
        clauses.append(f"departamento IN ({deps})")
    if municipalities:
        munis = ", ".join(f"'{m.replace(chr(39), chr(39)*2)}'" for m in municipalities)
        clauses.append(f"municipio IN ({munis})")
    if genders:
        gens = ", ".join(f"'{g.replace(chr(39), chr(39)*2)}'" for g in genders)
        clauses.append(f"genero IN ({gens})")
    if zones:
        zs = ", ".join(f"'{z.replace(chr(39), chr(39)*2)}'" for z in zones)
        clauses.append(f"zona IN ({zs})")
    if strata:
        sts = ", ".join(f"'{s.replace(chr(39), chr(39)*2)}'" for s in strata)
        clauses.append(f"estrato IN ({sts})")
    if school_types:
        tps = ", ".join(f"'{t.replace(chr(39), chr(39)*2)}'" for t in school_types)
        clauses.append(f"tipo_colegio IN ({tps})")
    return " AND ".join(clauses)
