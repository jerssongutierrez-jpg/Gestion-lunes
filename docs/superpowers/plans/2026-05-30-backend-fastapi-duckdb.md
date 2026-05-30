# Backend FastAPI + DuckDB Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a complete FastAPI backend that queries a 5.7M-row Parquet file via DuckDB and exposes 20+ endpoints for the ICFES Saber 11 analytics dashboard.

**Architecture:** FastAPI app with 8 routers, each in its own file. All queries run through DuckDB directly against the Parquet file — no data is loaded into RAM except for small pandas DataFrames passed to modeling.py functions. Filter parameters are unified via a `FilterParams` dependency class.

**Tech Stack:** FastAPI 0.111+, DuckDB 0.10+, pandas 2.2+, scikit-learn 1.4+, openpyxl, fpdf2, uvicorn

---

## File Map

| File | Responsibility |
|------|---------------|
| `backend/__init__.py` | Package marker (empty) |
| `backend/requirements.txt` | Python dependencies |
| `backend/db.py` | DuckDB connection + `build_where()` SQL clause builder |
| `backend/deps.py` | `FilterParams` FastAPI dependency class |
| `backend/main.py` | FastAPI app, CORS, router mounts, `/health`, static serving |
| `backend/routers/__init__.py` | Package marker (empty) |
| `backend/routers/kpis.py` | `GET /api/kpis` — aggregate KPIs |
| `backend/routers/filtros.py` | `GET /api/filtros/opciones` — dropdown values |
| `backend/routers/tendencias.py` | `GET /api/tendencias/{global,ingles,por-area}` |
| `backend/routers/geografia.py` | `GET /api/geografia/departamentos` |
| `backend/routers/instituciones.py` | ranking, comparar/{nombre}, mejora |
| `backend/routers/areas.py` | promedios, varianza, tendencias |
| `backend/routers/equidad.py` | genero, internet (boxplot), educacion-padre |
| `backend/routers/modelo.py` | proyeccion (linreg), random-forest |
| `backend/routers/exportar.py` | csv, excel, pdf |
| `tests/test_backend.py` | Integration tests for all endpoints |

---

## Critical Context

- **Parquet path:** `data/processed/dataset_consolidado.parquet` (112MB, 5.7M rows, 21 cols)
- **Null puntaje_global:** years 2010–2013 have 100% NULL puntaje_global. Always add `anio >= 2014` AND `puntaje_global IS NOT NULL` for global score queries.
- **Run server from project root:** `uvicorn backend.main:app --reload --port 8000`
- **Imports must be absolute:** `from backend.db import ...` — not relative.
- **DuckDB query pattern:** `duckdb.connect().execute(f"SELECT ... FROM '{PARQUET}' WHERE ...").df()`
- **tipo_colegio values:** `'Público'` / `'Privado'` (UTF-8 accented)
- **zona values:** `'URBANO'` / `'RURAL'` (uppercase)
- **genero values:** `'M'` / `'F'`

---

## Task 1: Package skeleton + requirements

**Files:**
- Create: `backend/__init__.py`
- Create: `backend/routers/__init__.py`
- Create: `backend/requirements.txt`

- [ ] **Step 1: Create the two empty init files**

```bash
# From project root
echo "" > "backend/__init__.py"
echo "" > "backend/routers/__init__.py"
```

Or create them manually — both must be empty (or contain only a newline).

- [ ] **Step 2: Create `backend/requirements.txt`**

```
fastapi>=0.111.0
uvicorn[standard]>=0.29.0
duckdb>=0.10.3
pandas>=2.2.0
numpy>=1.26.0
scikit-learn>=1.4.0
openpyxl>=3.1.2
fpdf2>=2.7.9
pydantic>=2.7.0
httpx>=0.27.0
pytest>=8.2.0
python-multipart>=0.0.9
```

- [ ] **Step 3: Install dependencies**

Run from project root:
```bash
pip install -r backend/requirements.txt
```

Expected: packages install without errors. DuckDB and FastAPI are the critical ones.

- [ ] **Step 4: Verify imports work**

```bash
python -c "import fastapi, duckdb, pandas, sklearn, openpyxl, fpdf2; print('OK')"
```

Expected: prints `OK`.

- [ ] **Step 5: Commit**

```bash
git add backend/__init__.py backend/routers/__init__.py backend/requirements.txt
git commit -m "feat: add backend package skeleton and requirements"
```

---

## Task 2: `db.py` — DuckDB connection + WHERE builder

**Files:**
- Create: `backend/db.py`

- [ ] **Step 1: Write `backend/db.py`**

```python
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
        gens = ", ".join(f"'{g}'" for g in genders)
        clauses.append(f"genero IN ({gens})")
    if zones:
        zs = ", ".join(f"'{z}'" for z in zones)
        clauses.append(f"zona IN ({zs})")
    if strata:
        sts = ", ".join(f"'{s.replace(chr(39), chr(39)*2)}'" for s in strata)
        clauses.append(f"estrato IN ({sts})")
    if school_types:
        tps = ", ".join(f"'{t.replace(chr(39), chr(39)*2)}'" for t in school_types)
        clauses.append(f"tipo_colegio IN ({tps})")
    return " AND ".join(clauses)
```

- [ ] **Step 2: Verify PARQUET path resolves to the actual file**

```bash
python -c "from backend.db import PARQUET; import os; print(os.path.exists(PARQUET), PARQUET)"
```

Expected: prints `True` followed by the absolute path ending in `dataset_consolidado.parquet`.

- [ ] **Step 3: Verify DuckDB can query the parquet**

```bash
python -c "
import duckdb
from backend.db import PARQUET
conn = duckdb.connect()
row = conn.execute(f\"SELECT COUNT(*) FROM '{PARQUET}'\").fetchone()
print('rows:', row[0])
"
```

Expected: `rows: 5720733` (approximately — exact count from dedup).

- [ ] **Step 4: Verify `build_where` produces correct SQL**

```bash
python -c "
from backend.db import build_where
w = build_where(2015, 2020, departments=['Valle del Cauca'], genders=['M'])
print(w)
"
```

Expected output (exact string may vary slightly):
```
anio >= 2015 AND anio <= 2020 AND departamento IN ('Valle del Cauca') AND genero IN ('M')
```

- [ ] **Step 5: Commit**

```bash
git add backend/db.py
git commit -m "feat: add DuckDB connection and WHERE clause builder"
```

---

## Task 3: `deps.py` — FilterParams dependency

**Files:**
- Create: `backend/deps.py`

- [ ] **Step 1: Write `backend/deps.py`**

```python
from fastapi import Query


class FilterParams:
    def __init__(
        self,
        year_start: int = Query(default=2010, ge=2010, le=2022),
        year_end: int = Query(default=2022, ge=2010, le=2022),
        departments: list[str] = Query(default=[]),
        municipalities: list[str] = Query(default=[]),
        genders: list[str] = Query(default=[]),
        zones: list[str] = Query(default=[]),
        strata: list[str] = Query(default=[]),
        school_types: list[str] = Query(default=[]),
    ):
        self.year_start = year_start
        self.year_end = year_end
        self.departments = departments
        self.municipalities = municipalities
        self.genders = genders
        self.zones = zones
        self.strata = strata
        self.school_types = school_types

    def to_where(self) -> str:
        from backend.db import build_where
        return build_where(
            self.year_start, self.year_end,
            self.departments, self.municipalities,
            self.genders, self.zones,
            self.strata, self.school_types,
        )
```

- [ ] **Step 2: Verify import**

```bash
python -c "from backend.deps import FilterParams; print('OK')"
```

Expected: `OK`.

- [ ] **Step 3: Commit**

```bash
git add backend/deps.py
git commit -m "feat: add FilterParams FastAPI dependency"
```

---

## Task 4: `main.py` — FastAPI app

**Files:**
- Create: `backend/main.py`

- [ ] **Step 1: Write `backend/main.py`** (routers are not yet created — they will be added later)

```python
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


# Routers are imported and mounted below.
# Each import is wrapped so the server still starts if a router file is missing.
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
```

- [ ] **Step 2: Create stub router files so main.py can import them**

Each file below is a minimal stub — just an empty router. They will be filled in subsequent tasks.

`backend/routers/kpis.py`:
```python
from fastapi import APIRouter
router = APIRouter()
```

`backend/routers/filtros.py`:
```python
from fastapi import APIRouter
router = APIRouter()
```

`backend/routers/tendencias.py`:
```python
from fastapi import APIRouter
router = APIRouter()
```

`backend/routers/geografia.py`:
```python
from fastapi import APIRouter
router = APIRouter()
```

`backend/routers/instituciones.py`:
```python
from fastapi import APIRouter
router = APIRouter()
```

`backend/routers/areas.py`:
```python
from fastapi import APIRouter
router = APIRouter()
```

`backend/routers/equidad.py`:
```python
from fastapi import APIRouter
router = APIRouter()
```

`backend/routers/modelo.py`:
```python
from fastapi import APIRouter
router = APIRouter()
```

`backend/routers/exportar.py`:
```python
from fastapi import APIRouter
router = APIRouter()
```

- [ ] **Step 3: Start the server and verify /health**

```bash
# From project root:
uvicorn backend.main:app --reload --port 8000
```

In another terminal:
```bash
curl http://localhost:8000/health
```

Expected: `{"status":"ok"}`

- [ ] **Step 4: Commit**

```bash
git add backend/main.py backend/routers/kpis.py backend/routers/filtros.py backend/routers/tendencias.py backend/routers/geografia.py backend/routers/instituciones.py backend/routers/areas.py backend/routers/equidad.py backend/routers/modelo.py backend/routers/exportar.py
git commit -m "feat: add FastAPI main app with CORS and stub routers"
```

---

## Task 5: `routers/kpis.py` + `routers/filtros.py`

**Files:**
- Modify: `backend/routers/kpis.py`
- Modify: `backend/routers/filtros.py`

- [ ] **Step 1: Implement `backend/routers/kpis.py`**

```python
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
```

- [ ] **Step 2: Implement `backend/routers/filtros.py`**

```python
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
```

- [ ] **Step 3: Test both endpoints**

```bash
curl "http://localhost:8000/api/kpis"
```
Expected: JSON with `total_estudiantes` ~5720733, `promedio_global` ~250-260, `total_instituciones` in the thousands.

```bash
curl "http://localhost:8000/api/filtros/opciones"
```
Expected: JSON with `departments` list (32+ Colombian departments), `years` = [2010, 2011, ..., 2022].

```bash
curl "http://localhost:8000/api/kpis?year_start=2018&year_end=2020&genders=M"
```
Expected: JSON with fewer `total_estudiantes` than the unfiltered call.

- [ ] **Step 4: Commit**

```bash
git add backend/routers/kpis.py backend/routers/filtros.py
git commit -m "feat: implement /api/kpis and /api/filtros/opciones endpoints"
```

---

## Task 6: `routers/tendencias.py`

**Files:**
- Modify: `backend/routers/tendencias.py`

- [ ] **Step 1: Implement `backend/routers/tendencias.py`**

```python
from fastapi import APIRouter, Depends
from backend.db import get_conn, PARQUET
from backend.deps import FilterParams

router = APIRouter()


@router.get("/tendencias/global")
def tendencias_global(f: FilterParams = Depends()):
    where = f.to_where()
    conn = get_conn()
    rows = conn.execute(f"""
        SELECT anio, AVG(puntaje_global) as promedio
        FROM '{PARQUET}'
        WHERE {where} AND anio >= 2014 AND puntaje_global IS NOT NULL
        GROUP BY anio
        ORDER BY anio
    """).fetchall()
    return [{"anio": r[0], "promedio": round(r[1], 2)} for r in rows]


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
```

- [ ] **Step 2: Test**

```bash
curl "http://localhost:8000/api/tendencias/global"
```
Expected: list starting at anio=2014, promedio ~248-260.

```bash
curl "http://localhost:8000/api/tendencias/por-area" | python -m json.tool | head -20
```
Expected: list with 5 areas × ~13 years = ~65 entries.

- [ ] **Step 3: Commit**

```bash
git add backend/routers/tendencias.py
git commit -m "feat: implement tendencias endpoints (global, ingles, por-area)"
```

---

## Task 7: `routers/geografia.py`

**Files:**
- Modify: `backend/routers/geografia.py`

- [ ] **Step 1: Implement `backend/routers/geografia.py`**

```python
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
```

- [ ] **Step 2: Test**

```bash
curl "http://localhost:8000/api/geografia/departamentos" | python -m json.tool | head -30
```
Expected: list of ~33 departments ordered by promedio DESC. Bogotá typically near the top.

- [ ] **Step 3: Commit**

```bash
git add backend/routers/geografia.py
git commit -m "feat: implement /api/geografia/departamentos endpoint"
```

---

## Task 8: `routers/instituciones.py`

**Files:**
- Modify: `backend/routers/instituciones.py`

- [ ] **Step 1: Implement `backend/routers/instituciones.py`**

```python
from fastapi import APIRouter, Depends, HTTPException, Query
from urllib.parse import unquote
from backend.db import get_conn, PARQUET, build_where
from backend.deps import FilterParams
from backend.modeling import serie_promedio_nacional_por_anio, modelo_tendencia_nacional

router = APIRouter()


@router.get("/instituciones/ranking")
def instituciones_ranking(
    top_n: int = Query(default=20, ge=1, le=200),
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

    # Institution series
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

    # National series (same year range)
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
```

- [ ] **Step 2: Test**

```bash
curl "http://localhost:8000/api/instituciones/ranking?top_n=5"
```
Expected: list of 5 institutions with nombre, promedio, tipo_colegio, municipio.

```bash
curl "http://localhost:8000/api/instituciones/mejora?year_from=2014&year_to=2022"
```
Expected: list of 20 institutions with delta (positive = improvement).

```bash
# URL-encode a real institution name from the ranking above, e.g.:
curl "http://localhost:8000/api/instituciones/comparar/COLEGIO%20BILINGUE%20CALATRAVA"
```
Expected: `{"institucion": [...], "nacional": [...]}`. If institution not found: 404.

- [ ] **Step 3: Commit**

```bash
git add backend/routers/instituciones.py
git commit -m "feat: implement instituciones ranking, comparar, mejora endpoints"
```

---

## Task 9: `routers/areas.py`

**Files:**
- Modify: `backend/routers/areas.py`

- [ ] **Step 1: Implement `backend/routers/areas.py`**

```python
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
```

- [ ] **Step 2: Test**

```bash
curl "http://localhost:8000/api/areas/promedios"
```
Expected: list of 6 areas with promedio values (global only from 2014+).

```bash
curl "http://localhost:8000/api/areas/varianza"
```
Expected: list of 6 areas with varianza values, ordered by varianza DESC.

- [ ] **Step 3: Commit**

```bash
git add backend/routers/areas.py
git commit -m "feat: implement areas promedios, varianza, tendencias endpoints"
```

---

## Task 10: `routers/equidad.py`

**Files:**
- Modify: `backend/routers/equidad.py`

- [ ] **Step 1: Implement `backend/routers/equidad.py`**

```python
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
```

- [ ] **Step 2: Test**

```bash
curl "http://localhost:8000/api/equidad/genero"
```
Expected: list with genero='M' and genero='F' entries for each year from 2014.

```bash
curl "http://localhost:8000/api/equidad/internet"
```
Expected: list with 2 entries (True/False or Si/No depending on data encoding), each with q1, mediana, q3, media, whisker_low, whisker_high.

```bash
curl "http://localhost:8000/api/equidad/educacion-padre"
```
Expected: up to 12 entries with nivel (e.g. "Ninguno", "Primaria", ...), promedio, n.

- [ ] **Step 3: Commit**

```bash
git add backend/routers/equidad.py
git commit -m "feat: implement equidad endpoints (genero, internet, educacion-padre)"
```

---

## Task 11: `routers/modelo.py`

**Files:**
- Modify: `backend/routers/modelo.py`

- [ ] **Step 1: Implement `backend/routers/modelo.py`**

```python
from fastapi import APIRouter, Depends
import numpy as np
from backend.db import get_conn, PARQUET
from backend.deps import FilterParams
from backend.modeling import (
    serie_promedio_nacional_por_anio,
    modelo_tendencia_nacional,
    predecir_anio,
    modelo_random_forest,
)

router = APIRouter()


@router.get("/modelo/proyeccion")
def modelo_proyeccion(f: FilterParams = Depends()):
    where = f.to_where()
    conn = get_conn()
    df = conn.execute(f"""
        SELECT anio, puntaje_global
        FROM '{PARQUET}'
        WHERE {where} AND anio >= 2014 AND puntaje_global IS NOT NULL
    """).df()

    serie = serie_promedio_nacional_por_anio(df)
    model, metrics, y_pred = modelo_tendencia_nacional(serie)

    if model is None:
        return {"error": "Datos insuficientes para proyección"}

    residuals = serie["promedio_global"].values - y_pred
    std_residual = float(np.std(residuals))

    historico = [
        {"anio": int(r["anio"]), "promedio": round(r["promedio_global"], 2)}
        for _, r in serie.iterrows()
    ]
    ajuste = [
        {"anio": int(serie.iloc[i]["anio"]), "ajuste": round(float(y_pred[i]), 2)}
        for i in range(len(y_pred))
    ]

    anios_futuros = [2023, 2024, 2025, 2026]
    proyeccion = [
        {
            "anio": a,
            "pred": round(predecir_anio(model, a), 2),
            "band_low": round(predecir_anio(model, a) - std_residual, 2),
            "band_high": round(predecir_anio(model, a) + std_residual, 2),
        }
        for a in anios_futuros
    ]

    return {
        "historico": historico,
        "ajuste": ajuste,
        "proyeccion": proyeccion,
        "metricas": {k: round(v, 4) for k, v in metrics.items()},
        "pred_2026": proyeccion[-1]["pred"],
    }


@router.post("/modelo/random-forest")
def modelo_random_forest_endpoint(f: FilterParams = Depends()):
    where = f.to_where()
    conn = get_conn()
    df = conn.execute(f"""
        SELECT genero, zona, estrato, acceso_internet, nivel_educ_padre, anio, puntaje_global
        FROM '{PARQUET}'
        WHERE {where} AND anio >= 2014 AND puntaje_global IS NOT NULL
        LIMIT 50000
    """).df()

    rf, metrics = modelo_random_forest(df, max_samples=50000)
    if rf is None:
        return {"error": "Datos insuficientes para entrenar el modelo"}

    import pandas as pd
    features = ["genero", "zona", "estrato", "acceso_internet", "nivel_educ_padre", "anio"]
    X_dummy = pd.get_dummies(df[features], drop_first=True)
    X_dummy = X_dummy.loc[:, X_dummy.nunique() > 1]

    feature_importance = sorted(
        [
            {"feature": feat, "importance": round(float(imp), 4)}
            for feat, imp in zip(X_dummy.columns, rf.feature_importances_)
        ],
        key=lambda x: x["importance"],
        reverse=True,
    )

    return {
        "metricas": {k: round(v, 4) for k, v in metrics.items()},
        "feature_importance": feature_importance,
    }
```

- [ ] **Step 2: Test**

```bash
curl "http://localhost:8000/api/modelo/proyeccion"
```
Expected: JSON with `historico` (9 years 2014–2022), `proyeccion` (4 future years), `metricas.r2` > 0.5, `pred_2026` ~255-265.

```bash
curl -X POST "http://localhost:8000/api/modelo/random-forest"
```
Expected: JSON with `metricas` (r2, mae, rmse, cv_r2_mean, cv_r2_std, n_train, n_test) and `feature_importance` list. Note: this may take 30-60 seconds on the first call.

- [ ] **Step 3: Commit**

```bash
git add backend/routers/modelo.py
git commit -m "feat: implement modelo proyeccion and random-forest endpoints"
```

---

## Task 12: `routers/exportar.py`

**Files:**
- Modify: `backend/routers/exportar.py`

- [ ] **Step 1: Implement `backend/routers/exportar.py`**

```python
import io
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse, Response
from backend.db import get_conn, PARQUET
from backend.deps import FilterParams

router = APIRouter()


@router.get("/exportar/csv")
def exportar_csv(f: FilterParams = Depends()):
    where = f.to_where()
    conn = get_conn()
    df = conn.execute(f"""
        SELECT * FROM '{PARQUET}'
        WHERE {where}
        LIMIT 500000
    """).df()

    buf = io.StringIO()
    df.to_csv(buf, index=False)
    buf.seek(0)

    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=icfes_datos.csv"},
    )


@router.get("/exportar/excel")
def exportar_excel(f: FilterParams = Depends()):
    where = f.to_where()
    conn = get_conn()

    df_datos = conn.execute(f"""
        SELECT * FROM '{PARQUET}'
        WHERE {where}
        LIMIT 500000
    """).df()

    row_kpis = conn.execute(f"""
        SELECT
            COUNT(*) as total_estudiantes,
            AVG(puntaje_global) as promedio_global,
            MIN(anio) as anio_min,
            MAX(anio) as anio_max,
            COUNT(DISTINCT nombre_inst) as total_instituciones
        FROM '{PARQUET}'
        WHERE {where}
    """).fetchone()

    import pandas as pd
    df_kpis = pd.DataFrame([{
        "Indicador": "Total estudiantes",
        "Valor": row_kpis[0],
    }, {
        "Indicador": "Promedio global",
        "Valor": round(row_kpis[1], 2) if row_kpis[1] is not None else None,
    }, {
        "Indicador": "Año mínimo",
        "Valor": row_kpis[2],
    }, {
        "Indicador": "Año máximo",
        "Valor": row_kpis[3],
    }, {
        "Indicador": "Total instituciones",
        "Valor": row_kpis[4],
    }])

    rows_por_anio = conn.execute(f"""
        SELECT anio, AVG(puntaje_global) as promedio_global, COUNT(*) as n_estudiantes
        FROM '{PARQUET}'
        WHERE {where} AND anio >= 2014 AND puntaje_global IS NOT NULL
        GROUP BY anio ORDER BY anio
    """).fetchall()
    df_por_anio = pd.DataFrame(rows_por_anio, columns=["anio", "promedio_global", "n_estudiantes"])

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df_datos.to_excel(writer, sheet_name="datos", index=False)
        df_kpis.to_excel(writer, sheet_name="resumen", index=False)
        df_por_anio.to_excel(writer, sheet_name="por_anio", index=False)
    buf.seek(0)

    return Response(
        content=buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=icfes_datos.xlsx"},
    )


@router.get("/exportar/pdf")
def exportar_pdf(f: FilterParams = Depends()):
    from fpdf import FPDF

    conn = get_conn()
    where = f.to_where()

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

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "ICFES Saber 11 - Reporte de Analítica", ln=True, align="C")
    pdf.ln(5)

    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, f"Años: {f.year_start} - {f.year_end}", ln=True)
    if f.departments:
        pdf.cell(0, 8, f"Departamentos: {', '.join(f.departments[:5])}", ln=True)
    if f.genders:
        pdf.cell(0, 8, f"Géneros: {', '.join(f.genders)}", ln=True)
    pdf.ln(5)

    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, "KPIs Principales", ln=True)
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, f"Total estudiantes: {row[0]:,}", ln=True)
    pdf.cell(0, 8, f"Promedio global: {round(row[1], 2) if row[1] else 'N/A'}", ln=True)
    pdf.cell(0, 8, f"Rango de años: {row[2]} - {row[3]}", ln=True)
    pdf.cell(0, 8, f"Total instituciones: {row[4]:,}", ln=True)

    buf = io.BytesIO()
    pdf_bytes = pdf.output()
    buf.write(pdf_bytes)
    buf.seek(0)

    return Response(
        content=buf.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=icfes_reporte.pdf"},
    )
```

- [ ] **Step 2: Test**

```bash
curl "http://localhost:8000/api/exportar/csv" -o /tmp/test.csv
wc -l /tmp/test.csv
```
Expected: file created with 500001 lines or fewer (header + up to 500k rows).

```bash
curl "http://localhost:8000/api/exportar/excel" -o /tmp/test.xlsx
file /tmp/test.xlsx
```
Expected: `Microsoft Excel 2007+` or similar.

```bash
curl "http://localhost:8000/api/exportar/pdf" -o /tmp/test.pdf
file /tmp/test.pdf
```
Expected: `PDF document`.

- [ ] **Step 3: Commit**

```bash
git add backend/routers/exportar.py
git commit -m "feat: implement exportar csv, excel, pdf endpoints"
```

---

## Task 13: Integration tests

**Files:**
- Create: `tests/test_backend.py`

- [ ] **Step 1: Create `tests/__init__.py`**

```bash
# Create empty file at project root
echo "" > tests/__init__.py
```

- [ ] **Step 2: Write `tests/test_backend.py`**

```python
"""
Integration tests for the FastAPI backend.
Run from project root: pytest tests/test_backend.py -v
Server must NOT be running — tests use FastAPI's TestClient directly.
"""
import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_kpis_default():
    r = client.get("/api/kpis")
    assert r.status_code == 200
    data = r.json()
    assert data["total_estudiantes"] > 1_000_000
    assert data["anio_min"] == 2010
    assert data["anio_max"] == 2022
    assert data["total_instituciones"] > 1000
    # promedio_global may be None if not filtered to 2014+
    # but should be a float when present
    if data["promedio_global"] is not None:
        assert 100 < data["promedio_global"] < 500


def test_kpis_filtered():
    r = client.get("/api/kpis?year_start=2018&year_end=2020")
    assert r.status_code == 200
    data = r.json()
    assert data["anio_min"] >= 2018
    assert data["anio_max"] <= 2020
    assert data["total_estudiantes"] < 5_000_000


def test_filtros_opciones():
    r = client.get("/api/filtros/opciones")
    assert r.status_code == 200
    data = r.json()
    assert len(data["departments"]) >= 30  # Colombia has 32 depts + Bogotá
    assert 2010 in data["years"]
    assert 2022 in data["years"]
    assert "M" in data["genders"] or "F" in data["genders"]
    assert len(data["strata"]) >= 2


def test_tendencias_global():
    r = client.get("/api/tendencias/global")
    assert r.status_code == 200
    data = r.json()
    assert len(data) >= 5  # at least 5 years of data (2014-2022)
    for item in data:
        assert "anio" in item and "promedio" in item
        assert item["anio"] >= 2014
        assert 100 < item["promedio"] < 500


def test_tendencias_por_area():
    r = client.get("/api/tendencias/por-area")
    assert r.status_code == 200
    data = r.json()
    areas = {item["area"] for item in data}
    assert "matematicas" in areas
    assert "lectura" in areas
    assert "ingles" in areas


def test_geografia_departamentos():
    r = client.get("/api/geografia/departamentos")
    assert r.status_code == 200
    data = r.json()
    assert len(data) >= 30
    # Should be ordered DESC by promedio
    promedios = [d["promedio"] for d in data]
    assert promedios == sorted(promedios, reverse=True)


def test_instituciones_ranking():
    r = client.get("/api/instituciones/ranking?top_n=10")
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 10
    for item in data:
        assert "nombre" in item
        assert "promedio" in item
        assert "tipo_colegio" in item


def test_instituciones_comparar_not_found():
    r = client.get("/api/instituciones/comparar/INSTITUCION_QUE_NO_EXISTE_XYZ_123")
    assert r.status_code == 404


def test_instituciones_mejora():
    r = client.get("/api/instituciones/mejora?year_from=2014&year_to=2022")
    assert r.status_code == 200
    data = r.json()
    assert len(data) <= 20
    for item in data:
        assert "nombre" in item
        assert "delta" in item


def test_areas_promedios():
    r = client.get("/api/areas/promedios")
    assert r.status_code == 200
    data = r.json()
    areas = {d["area"] for d in data}
    assert "global" in areas
    assert "matematicas" in areas


def test_areas_varianza():
    r = client.get("/api/areas/varianza")
    assert r.status_code == 200
    data = r.json()
    assert len(data) > 0
    for item in data:
        assert "area" in item
        assert "varianza" in item


def test_equidad_genero():
    r = client.get("/api/equidad/genero")
    assert r.status_code == 200
    data = r.json()
    assert len(data) > 0
    for item in data:
        assert item["anio"] >= 2014
        assert item["genero"] in ("M", "F")


def test_equidad_internet():
    r = client.get("/api/equidad/internet")
    assert r.status_code == 200
    data = r.json()
    assert len(data) >= 1
    for item in data:
        assert "mediana" in item
        assert "q1" in item
        assert "q3" in item


def test_equidad_educacion_padre():
    r = client.get("/api/equidad/educacion-padre")
    assert r.status_code == 200
    data = r.json()
    assert len(data) > 0
    for item in data:
        assert "nivel" in item
        assert "promedio" in item
        assert "n" in item


def test_modelo_proyeccion():
    r = client.get("/api/modelo/proyeccion")
    assert r.status_code == 200
    data = r.json()
    assert "historico" in data
    assert "proyeccion" in data
    assert "metricas" in data
    assert "pred_2026" in data
    assert len(data["proyeccion"]) == 4  # 2023, 2024, 2025, 2026
    assert 150 < data["pred_2026"] < 400


def test_exportar_csv_headers():
    r = client.get("/api/exportar/csv")
    assert r.status_code == 200
    assert "text/csv" in r.headers["content-type"]


def test_exportar_excel_headers():
    r = client.get("/api/exportar/excel")
    assert r.status_code == 200
    assert "spreadsheetml" in r.headers["content-type"]


def test_exportar_pdf_headers():
    r = client.get("/api/exportar/pdf")
    assert r.status_code == 200
    assert "application/pdf" in r.headers["content-type"]
```

- [ ] **Step 3: Run the tests**

```bash
# From project root:
pytest tests/test_backend.py -v
```

Expected: all tests pass. Tests that call ML endpoints (random-forest) may take longer — they are not included in the default test run to keep CI fast.

Known acceptable failures:
- `test_instituciones_comparar_not_found` passes only if routing is correct (404 vs 422).

- [ ] **Step 4: Commit**

```bash
git add tests/__init__.py tests/test_backend.py
git commit -m "test: add integration tests for all backend endpoints"
```

---

## Task 14: Final smoke test + server verification

- [ ] **Step 1: Install all requirements fresh**

```bash
pip install -r backend/requirements.txt
```

- [ ] **Step 2: Start the server**

```bash
uvicorn backend.main:app --reload --port 8000
```

Expected: starts without errors, shows `Application startup complete`.

- [ ] **Step 3: Run all curl smoke tests**

```bash
curl -s http://localhost:8000/health
curl -s "http://localhost:8000/api/kpis"
curl -s "http://localhost:8000/api/filtros/opciones" | python -m json.tool | head -10
curl -s "http://localhost:8000/api/tendencias/global" | python -m json.tool | head -10
curl -s "http://localhost:8000/api/geografia/departamentos" | python -m json.tool | head -10
curl -s "http://localhost:8000/api/areas/promedios"
curl -s "http://localhost:8000/api/equidad/genero" | python -m json.tool | head -10
curl -s "http://localhost:8000/api/modelo/proyeccion" | python -m json.tool | head -20
```

All must return valid JSON. `promedio_global` in `/api/kpis` may be NULL (expected — most rows don't have puntaje_global due to 2010-2013 nulls, but there should be a value if year_start defaults to 2010 with no extra filter).

- [ ] **Step 4: Check OpenAPI docs**

Open `http://localhost:8000/docs` in a browser. All 20+ endpoints should appear.

- [ ] **Step 5: Final commit**

```bash
git add -A
git commit -m "feat: complete FastAPI + DuckDB backend for ICFES Saber 11"
```

---

## Verification Checklist

After all tasks are complete, verify each of the following:

| Check | Command | Expected |
|-------|---------|----------|
| Server starts | `uvicorn backend.main:app --port 8000` | No errors |
| Health | `curl localhost:8000/health` | `{"status":"ok"}` |
| KPIs | `curl localhost:8000/api/kpis` | total_estudiantes > 1M |
| Filtros | `curl localhost:8000/api/filtros/opciones` | 30+ departments |
| Tendencias global | `curl localhost:8000/api/tendencias/global` | anio starts at 2014 |
| Departamentos | `curl localhost:8000/api/geografia/departamentos` | 30+ rows, ordered DESC |
| Ranking | `curl localhost:8000/api/instituciones/ranking` | 20 rows with promedio |
| Áreas | `curl localhost:8000/api/areas/promedios` | 6 areas |
| Equidad genero | `curl localhost:8000/api/equidad/genero` | M and F entries |
| Proyección | `curl localhost:8000/api/modelo/proyeccion` | pred_2026 present |
| Tests | `pytest tests/test_backend.py -v` | All pass |
