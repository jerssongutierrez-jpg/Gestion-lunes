# Analítica de Resultados ICFES Saber 11 (2010–2022)

**Asignatura:** Herramientas para la Gestión de Proyectos de TI — Universidad del Valle, Seccional Tuluá  
**Docente:** Ing. Luis Adrian Lasso C, M.Sc.  
**Metodología:** SCRUM + CRISP-DM · 4 sprints · 30 historias de usuario

## Equipo

| Nombre | Código | Rol |
|--------|--------|-----|
| Jersson Gutierrez Gonzalez | 2060071 | Product Owner |
| Kevin Alexander Marín | 2160364 | Desarrollador Principal |
| Andres Felipe Rojas | 2160328 | SCRUM Master |

## Descripción

Dashboard interactivo para analizar 5.72 millones de resultados de la prueba Saber 11 del ICFES entre 2010 y 2022. Permite a rectores, docentes y analistas explorar tendencias de puntaje, brechas socioeconómicas y geográficas, y proyecciones estadísticas a futuro.

## Stack tecnológico

| Capa | Tecnología |
|------|-----------|
| ETL | Python 3.13 · pandas · numpy · SQLAlchemy · psycopg2 |
| Almacenamiento analítico | PostgreSQL 17 (star schema, fuente oficial) |
| Almacenamiento runtime | Parquet (DuckDB lo lee directamente) |
| Backend API | FastAPI · DuckDB · scikit-learn |
| Frontend | React 19 · TypeScript · Vite · Tailwind CSS v4 |
| Gráficas | Plotly.js · react-plotly.js |
| Estado del cliente | TanStack Query v5 · Zustand |
| Diseño | Sistema Stitch — Geist Sans + Geist Mono, paleta teal dark |
| Tests backend | pytest · FastAPI TestClient |
| Tests frontend | Vitest · Testing Library |

## Inicio rápido

```bash
# 1. Instalar dependencias Python
py -m pip install -r requirements.txt

# 2. Ejecutar el ETL (genera Parquet + carga PostgreSQL)
py etl_runner.py

# 3. Iniciar el backend API (terminal 1)
py -m uvicorn backend.main:app --reload

# 4. Iniciar el frontend (terminal 2)
cd frontend
npm install
npm run dev
```

- Backend API: `http://localhost:8000` — docs en `http://localhost:8000/docs`
- Frontend: `http://localhost:5173`

## Estado del proyecto

| Componente | Estado |
|------------|--------|
| ETL completo (extracción, transformación, carga) | Completado |
| Star schema PostgreSQL (5 tablas) | Completado |
| Dataset procesado — 5,720,733 registros | Completado |
| Parquet optimizado para API | Completado |
| Backend FastAPI — 16 endpoints, 9 routers | Completado |
| Frontend React — 8 páginas, 30 HUs | Completado |
| Sistema de diseño Stitch (dark + Plotly theme) | Completado |
| Tests backend (pytest) | Completado |
| Tests frontend (Vitest) | Completado |

## Estructura del proyecto

```
Gestion-lunes/
├── ETL_Saber11.ipynb              # Notebook ETL completo (EDA + pipeline)
├── etl_runner.py                  # Script ETL ejecutable sin Jupyter
├── backend/
│   ├── main.py                    # FastAPI app + CORS + montaje de routers
│   ├── db.py                      # DuckDB connection + build_where()
│   ├── deps.py                    # FilterParams (query params compartidos)
│   ├── modeling.py                # ML: LinearRegression, Ridge, Random Forest
│   └── routers/
│       ├── kpis.py                # GET /api/kpis
│       ├── filtros.py             # GET /api/filtros/opciones
│       ├── tendencias.py          # GET /api/tendencias/global|por-area
│       ├── geografia.py           # GET /api/geografia/departamentos
│       ├── instituciones.py       # GET /api/instituciones/ranking|comparar|mejora
│       ├── areas.py               # GET /api/areas/promedios|varianza
│       ├── equidad.py             # GET /api/equidad/genero|internet|educacion-padre
│       ├── modelo.py              # GET /api/modelo/proyeccion, POST /api/modelo/random-forest
│       └── exportar.py            # GET /api/exportar/csv|excel|pdf
├── frontend/
│   ├── src/
│   │   ├── App.tsx                # Router React con 8 rutas
│   │   ├── pages/                 # 8 páginas del dashboard
│   │   ├── components/            # UI: KpiGrid, Badge, Banner, DataTable, PlotlyChart…
│   │   ├── hooks/                 # useApi, useFilters
│   │   └── lib/                   # api.ts (axios), types.ts
│   └── dist/                      # Build de producción (servido por FastAPI)
├── data/
│   ├── raw/                       # CSVs crudos ICFES (gitignored)
│   └── processed/
│       ├── dataset_consolidado.csv      # Salida ETL (gitignored)
│       └── dataset_consolidado.parquet # Usado por el backend API (gitignored)
├── tests/
│   ├── test_backend.py            # 18 tests de integración FastAPI
│   ├── test_build_where.py        # Tests de build_where() SQL
│   └── test_backend_extra.py      # Tests adicionales de backend
├── docs/
│   ├── stitch/                    # Diseños HTML/PNG (referencia visual)
│   ├── arquitectura.md
│   ├── etl.md
│   ├── guia-setup.md
│   ├── historias-usuario.md
│   └── diccionario-datos.md
└── sql/
    └── crear_base_icfes.sql       # DDL para icfes_db en PostgreSQL
```

## Dataset

| Dato | Valor |
|------|-------|
| Archivo fuente | `Resultados_únicos_Saber_11_20260529.csv` |
| Filas brutas | 7,109,704 |
| Filas únicas (post-dedup) | 5,720,733 |
| Columnas en crudo | 51 |
| Columnas usadas | 17 |
| Periodos | 2010–2022 |
| Promedio global 2014+ | 253.36 puntos |

> **Nota:** Los registros 2010–2013 corresponden al formato ICFES antiguo y tienen `PUNT_GLOBAL = NaN`. El análisis de puntaje global es confiable solo desde 2014.

## API REST — Endpoints disponibles

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/health` | Estado del servidor |
| GET | `/api/kpis` | KPIs generales con filtros |
| GET | `/api/filtros/opciones` | Opciones disponibles para filtros |
| GET | `/api/tendencias/global` | Tendencia promedio por año (2014+) |
| GET | `/api/tendencias/por-area` | Tendencia por área evaluada |
| GET | `/api/geografia/departamentos` | Promedios ordenados por departamento |
| GET | `/api/instituciones/ranking` | Ranking top N instituciones |
| GET | `/api/instituciones/comparar/{nombre}` | Comparar institución vs. promedio |
| GET | `/api/instituciones/mejora` | Instituciones con mayor mejora en rango |
| GET | `/api/areas/promedios` | Promedio por área evaluada |
| GET | `/api/areas/varianza` | Varianza institucional por área |
| GET | `/api/equidad/genero` | Brecha de género por año |
| GET | `/api/equidad/internet` | Distribución por acceso a internet |
| GET | `/api/equidad/educacion-padre` | Puntaje por nivel educativo del padre |
| GET | `/api/modelo/proyeccion` | Proyección lineal 2023–2026 con bandas |
| POST | `/api/modelo/random-forest` | Métricas RF + feature importance |
| GET | `/api/exportar/csv` | Descarga CSV con filtros |
| GET | `/api/exportar/excel` | Descarga Excel con filtros |
| GET | `/api/exportar/pdf` | Descarga PDF con resumen |

Todos los endpoints aceptan filtros como query params: `year_start`, `year_end`, `departments`, `municipalities`, `genders`, `zones`, `strata`, `school_types`.

## Rendimiento del backend

| Métrica | Valor |
|---------|-------|
| Tecnología de consulta | DuckDB sobre Parquet (~snappy) |
| Tiempo por endpoint (sin filtros) | < 200 ms |
| RAM proceso backend | ~200–400 MB |
| Parquet en disco | ~450 MB |
