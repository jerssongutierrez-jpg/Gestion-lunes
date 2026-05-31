# Arquitectura del Sistema — ICFES Saber 11

## Visión general

Pipeline de tres capas: **ETL → Parquet/PostgreSQL → FastAPI + React**.

```
data/raw/*.csv
      │
      ▼
ETL_Saber11.ipynb / etl_runner.py   ←── extracción, transformación, carga
      │
      ├──► PostgreSQL 17 (icfes_db)   ←── star schema (fuente analítica oficial)
      │         ├── dim_tiempo        (23 registros)
      │         ├── dim_area          (6 registros)
      │         ├── dim_institucion   (18,932 registros)
      │         ├── dim_estudiante    (5,720,733 registros)
      │         └── hechos_resultados (5,720,733 registros)
      │
      └──► data/processed/
               └── dataset_consolidado.parquet   ←── leído directamente por DuckDB
                             │
                             ▼
                     backend/                     ←── FastAPI + DuckDB
                     ├── main.py                  ←── app FastAPI, CORS, routers
                     ├── db.py                    ←── DuckDB get_conn() + build_where()
                     ├── deps.py                  ←── FilterParams (query params)
                     ├── modeling.py              ←── LinearRegression, Ridge, Random Forest
                     └── routers/                 ←── 9 routers, 16 endpoints
                             │
                             ▼ HTTP/JSON
                     frontend/src/               ←── React 19 + TypeScript + Vite
                     ├── App.tsx                 ←── BrowserRouter + 8 rutas
                     ├── pages/                  ←── 8 páginas del dashboard
                     ├── components/             ←── KpiGrid, Badge, Banner, DataTable…
                     └── hooks/                  ←── useApi, useFilters
```

## Capas

### 1. Extracción (data/raw/)
- Lee todos los `.csv` de `data/raw/` (archivos ICFES descargados manualmente).
- Concatena múltiples archivos en un único DataFrame.
- Columnas crudas con nombres originales ICFES (ej. `PUNT_GLOBAL`, `ESTU_GENERO`).

### 2. Transformación (ETL_Saber11.ipynb / etl_runner.py)
- Renombrado de columnas según `MAPEO_COLUMNAS` (17 columnas seleccionadas de 51).
- Deduplicación por `id_estudiante_icfes` (eliminó 1,388,971 duplicados).
- Imputación: mediana para puntajes 2014+ (pre-2014 queda NaN por diseño), "No reportado" para categóricas.
- Variables derivadas: `nivel_desempeno` (A/A-/B/C), `anio`, `semestre`, `tipo_colegio`.
- `acceso_internet` → booleano. `genero` → mayúsculas estandarizadas.

### 3. Carga
- **PostgreSQL** (`icfes_db`) — star schema completo con 5 tablas. FK `id_tiempo` en hechos.
- **Parquet** — `dataset_consolidado.parquet` (snappy) para uso en el backend API.

### 4. Backend (backend/)

| Archivo | Responsabilidad |
|---------|-----------------|
| `main.py` | App FastAPI, middleware CORS, registro de routers, sirve dist/ de React en producción |
| `db.py` | `get_conn()` (DuckDB en memoria), `PARQUET` path, `build_where()` con escape SQL |
| `deps.py` | `FilterParams` — query params compartidos por todos los routers |
| `modeling.py` | `serie_promedio_nacional_por_anio()`, `modelo_tendencia_nacional()`, `predecir_anio()`, `modelo_random_forest()` |
| `routers/kpis.py` | `GET /api/kpis` — total estudiantes, promedio, rango años, total instituciones |
| `routers/filtros.py` | `GET /api/filtros/opciones` — listas para dropdowns + `municipalities_by_department` (dict dept→[municipios]) |
| `routers/tendencias.py` | `GET /api/tendencias/global`, `GET /api/tendencias/por-area` |
| `routers/geografia.py` | `GET /api/geografia/departamentos` |
| `routers/instituciones.py` | `GET /api/instituciones/ranking` (top_n hasta 1000), `/comparar/{nombre}`, `/mejora` |
| `routers/areas.py` | `GET /api/areas/promedios`, `GET /api/areas/varianza` |
| `routers/equidad.py` | `GET /api/equidad/genero`, `/internet`, `/educacion-padre` |
| `routers/modelo.py` | `GET /api/modelo/proyeccion`, `POST /api/modelo/random-forest` |
| `routers/exportar.py` | `GET /api/exportar/csv|excel|pdf` |

### 5. Frontend (frontend/)

| Página | Ruta | HUs cubiertas |
|--------|------|---------------|
| `ResumenEjecutivo` | `/` | HU-01, HU-03, HU-05, HU-25 |
| `Tendencias` | `/tendencias` | HU-04, HU-07, HU-13, HU-24 |
| `Geografia` | `/geografia` | HU-02, HU-15 |
| `Instituciones` | `/instituciones` | HU-06, HU-08, HU-14, HU-23 |
| `DesempenoPorArea` | `/areas` | HU-09, HU-10, HU-11, HU-16 (flujo Docente) |
| `EquidadFactores` | `/equidad` | HU-12, HU-17, HU-18, HU-19, HU-20 |
| `ModeloProyeccion` | `/modelo` | HU-21, HU-22, HU-26 |
| `Exportar` | `/exportar` | HU-27, HU-28, HU-29 |

## Flujo de datos en runtime

```
React page
  │
  ▼ (useApi hook + TanStack Query)
axios GET /api/<endpoint>?year_start=…&year_end=…&…
  │
  ▼
FastAPI router
  │
  ├── FilterParams.to_where()  →  build_where()  →  SQL WHERE clause
  │
  └── DuckDB query
        SELECT … FROM '/path/to/dataset_consolidado.parquet'
        WHERE <WHERE clause>
        →  pandas DataFrame  →  Pydantic response model  →  JSON
```

## Sistema de diseño (Stitch)

El frontend implementa el sistema de diseño generado por Google Stitch:

| Token | Valor |
|-------|-------|
| Background | `#0e1515` |
| Surface container | `#1a2121` |
| Accent (primary) | `#55eff4` (teal) |
| Secondary | `#4edea3` (emerald) |
| Tertiary | `#ffd1a5` (amber) |
| Error | `#ffb4ab` (rose) |
| Font UI | Geist Sans |
| Font datos | Geist Mono |
| Plotly bg | `#1a2121` |
| Grid lines | `#3c494a` |

Diseños de referencia en `docs/stitch/` (8 pantallas HTML + PNG).

## Metodología de datos: CRISP-DM

| Fase | Implementación |
|------|---------------|
| 1. Business Understanding | 30 HUs para 3 tipos de usuario: Analista, Rector, Docente |
| 2. Data Understanding | EDA en `ETL_Saber11.ipynb` (distribuciones, nulos, duplicados, estadísticas) |
| 3. Data Preparation | ETL con pandas: limpieza, normalización, dedup, star schema PostgreSQL |
| 4. Modeling | LinearRegression (base), Ridge (curva de aprendizaje), RandomForestRegressor (individual) |
| 5. Evaluation | R², MAE, RMSE. Validación cruzada 3-fold. Feature importance. |
| 6. Deployment | FastAPI en `localhost:8000` + React en `localhost:5173` |

## Gestión del proyecto

- **Metodología:** SCRUM + CRISP-DM (4 sprints, 30 HUs)
- **Herramienta de gestión:** Jira — `correounivalle-team-povnksfr.atlassian.net`
- **Marcos de riesgo:** PMBOK Área 11 + COBIT APO12, DSS05, MEA02
- **Control de versiones:** Git — branch `Kevin` (desarrollo), `main` (producción)

## Decisiones de diseño clave

| Decisión | Razón |
|----------|-------|
| DuckDB + Parquet en vez de SQLAlchemy + PostgreSQL para el API | DuckDB lee Parquet columnarlmente en memoria; < 200 ms por endpoint sin servidor de BD |
| FastAPI en vez de Flask | Validación automática con Pydantic, async nativo, OpenAPI gratis |
| React + Vite en vez de Streamlit | Separación clara frontend/backend; permite build estático servido por FastAPI |
| TanStack Query v5 | Cache de datos del cliente, deduplicación de requests, staleTime = 5 min |
| FilterParams como clase en `deps.py` | Un solo Depends() comparte el sistema de filtros entre todos los routers |
| `build_where()` con escape de comillas simples | Previene SQL injection en las listas de filtros |
| `groupby().ngroup()` para id_institucion en ETL | Garantiza join 1-a-1 en hechos_resultados (evitó explosión a 14.7M filas) |
| Parquet snappy en vez de CSV | 10-50× más rápido de leer; dtypes preservados; 3-5× menos disco |
| `municipalities_by_department` en `/filtros/opciones` | Permite filtrado cascado departamento→municipio sin endpoint adicional |
| Checkboxes en sidebar en vez de `<select multiple>` | La selección múltiple nativa HTML requiere Ctrl+click; checkboxes son intuitivos |
| `useFilters.getState()` en mutationFn en vez de selector | Selector que retorna objeto nuevo cada render causa bucle infinito en Zustand + React 19 |

## Componentes del sidebar (filtros)

El componente `FilterSelect` en `Sidebar.tsx` usa checkboxes estilizados:
- Clic simple para seleccionar/deseleccionar cualquier opción
- Múltiples opciones seleccionadas simultáneamente sin Ctrl
- Badge "N selec. ×" en el header permite limpiar ese filtro individual
- Municipios se filtran automáticamente según departamentos seleccionados
