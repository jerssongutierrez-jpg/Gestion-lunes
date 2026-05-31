# Plan de Implementación: Dashboard ICFES — React + FastAPI

**Spec de referencia:** `docs/superpowers/specs/2026-05-30-react-fastapi-design.md`  
**Diseño visual:** `docs/stitch/` (8 HTML + 8 PNG — fuente de verdad visual)  
**Última actualización:** 2026-05-30 (post-auditoría integral)

---

## Estado general

| Fase | Agente | Estado |
|------|--------|--------|
| A — Backend FastAPI + DuckDB | backend-coder | ✅ Completo |
| B — Tests backend | backend-tester | ✅ Completo (con gaps menores) |
| C — Frontend scaffolding + componentes | frontend-coder | ✅ Completo |
| D — Frontend 8 páginas | frontend-coder | ✅ Completo |
| E — Tests frontend | frontend-tester | ⚠️ Parcial (páginas sin tests) |
| F — Revisión integral | reviewer | ✅ Ejecutado 2026-05-30 |
| G — Correcciones post-auditoría | backend-coder + frontend-coder | ✅ Aplicadas 2026-05-30 |

**Leyenda:** ⬜ Pendiente · 🔄 En progreso · ✅ Completo · ⚠️ Parcial · ❌ Bloqueado

---

## Contexto

Dashboard migrado de Streamlit a React + FastAPI con DuckDB. El backend expone endpoints que consumen el Parquet directamente con DuckDB sin cargar datos a RAM. El frontend React usa Tailwind CSS v4 con tokens Stitch exactos.

**Arranque dev:**
```
Terminal 1: py -m uvicorn backend.main:app --reload   (API en :8000)
Terminal 2: cd frontend && npm run dev                (Vite en :5173)
```

**Demo final (producción):**
```
cd frontend && npm run build
py -m uvicorn backend.main:app --port 8000
# → FastAPI sirve el build React desde frontend/dist/
```

---

## FASE A — Backend: FastAPI + DuckDB ✅

### A1 — Estructura base del paquete backend ✅
- [x] `backend/__init__.py`
- [x] `backend/routers/__init__.py`
- [x] `backend/db.py` — `get_conn()` (DuckDB), `PARQUET` path, `build_where()` con escape SQL
- [x] `backend/deps.py` — clase `FilterParams` con `Depends()`, `to_where()`
- [x] `backend/main.py` — FastAPI app, CORS `:5173`, monta 9 routers, sirve `frontend/dist/` en producción

### A2 — Router: kpis + filtros/opciones ✅
- [x] `backend/routers/kpis.py` — `GET /api/kpis` → `{total_estudiantes, promedio_global, anio_min, anio_max, total_instituciones}`
- [x] `backend/routers/filtros.py` — `GET /api/filtros/opciones` → `{departments, municipalities, strata, zones, school_types, genders, years}`

### A3 — Router: tendencias ✅
- [x] `GET /api/tendencias/global` → `[{anio, promedio, n_estudiantes}]` (solo 2014+) — *`n_estudiantes` agregado post-auditoría*
- [x] `GET /api/tendencias/ingles` → `[{anio, promedio}]`
- [x] `GET /api/tendencias/por-area` → `[{anio, area, promedio}]` (5 áreas)

### A4 — Router: geografía ✅
- [x] `GET /api/geografia/departamentos` → `[{departamento, promedio, n_estudiantes}]`

### A5 — Router: instituciones ✅
- [x] `GET /api/instituciones/ranking?top_n=20` — `top_n` validado (`ge=1, le=200`)
- [x] `GET /api/instituciones/comparar/{nombre}` — URL decode + 404 si no existe
- [x] `GET /api/instituciones/mejora?year_from&year_to`

### A6 — Router: áreas ✅
- [x] `GET /api/areas/promedios` → `[{area, promedio}]` (6 áreas)
- [x] `GET /api/areas/varianza` → `[{area, varianza}]`
- [x] `GET /api/areas/tendencias` → `[{anio, area, promedio}]` *(endpoint extra)*

### A7 — Router: equidad ✅
- [x] `GET /api/equidad/genero`
- [x] `GET /api/equidad/internet` — boxplot con percentiles DuckDB (`q1`, `mediana`, `q3`, `whisker_low`, `whisker_high`)
- [x] `GET /api/equidad/educacion-padre`

### A8 — Router: modelo ML ✅
- [x] `GET /api/modelo/proyeccion` — LinearRegression + banda de confianza σ residual, proyección 2023–2026
- [x] `POST /api/modelo/random-forest` — RF 100 estimadores, split 80/20, CV 3-fold, feature importance correcta — *fix aplicado post-auditoría: `modelo_random_forest()` retorna `(rf, metrics, feature_names)` como 3-tuple*

### A9 — Router: exportar ✅
- [x] `GET /api/exportar/csv` — StreamingResponse CSV con filtros
- [x] `GET /api/exportar/excel` — xlsx 3 hojas: `datos`, `resumen`, `por_anio`
- [x] `GET /api/exportar/pdf` — PDF con KPIs del filtro activo

### Correcciones post-auditoría aplicadas en A ✅
- [x] `backend/db.py` — escaping de apostrofes en `genders` y `zones` (consistencia con demás campos)
- [x] `backend/modeling.py` — retorna `(rf, metrics, feature_names)` para evitar mismatch en feature importance
- [x] `etl_runner.py` — credenciales PostgreSQL desde `os.getenv()` (ya no hardcodeadas)

---

## FASE B — Tests de backend ✅

> **Verificación:** `pytest tests/ -v` — todos pasan.

### B1 — Tests implementados ✅

| Archivo | Tests | Qué cubre |
|---------|-------|-----------|
| `tests/test_backend.py` | 18 | Todos los endpoints principales con DuckDB real |
| `tests/test_backend_extra.py` | 16 | Endpoints adicionales, filtros restrictivos, edge cases |
| `tests/test_build_where.py` | 12 | `build_where()` unitario — sin filtros, combinados, escape de apostrofes |

**Corrección post-auditoría:**
- [x] `tests/test_backend_extra.py:144` — corregido `'por_año'` → `'por_anio'` (falla de test confirmada)

### B2 — Gaps de cobertura (pendiente) ⬜

- [ ] `tests/test_modeling.py` — unit tests para las 5 funciones ML con DataFrames sintéticos:
  - `serie_promedio_nacional_por_anio()` — verifica agrupación por año
  - `modelo_tendencia_nacional()` — verifica que devuelve `(model, metrics, y_pred)` o `None` con < 2 puntos
  - `predecir_anio()` — verifica extrapolación
  - `modelo_random_forest()` — verifica `(rf, metrics, feature_names)` y `None` con < 200 filas
  - `learning_curve_puntaje_global()` — verifica estructura de salida
- [ ] `tests/test_etl_transform.py` — unit tests para la lógica de transformación de `etl_runner.py`:
  - deduplicación, `nivel_desempeno`, `semestre`, `tipo_colegio`, pre-2014 NaN

---

## FASE C — Frontend: Scaffolding y componentes base ✅

### C1 — Setup Vite + React + TypeScript ✅
- [x] React 19 + TypeScript + Vite 8 + Tailwind CSS v4
- [x] Dependencias: `react-router-dom v7`, `react-plotly.js`, `@tanstack/react-query v5`, `zustand v5`, `axios`
- [x] `vite.config.ts` con proxy `/api` → `http://localhost:8000`
- [x] `frontend/src/index.css` — tokens Stitch como variables CSS custom + tipografía Geist

### C2 — lib/ y hooks/ ✅
- [x] `frontend/src/lib/types.ts` — interfaces TypeScript completas para todas las respuestas de la API
- [x] `frontend/src/lib/api.ts` — axios instance con `baseURL: '/api'`
- [x] `frontend/src/hooks/useFilters.ts` — Zustand store con `setFilters`, `resetFilters`, `toQueryParams`
- [x] `frontend/src/hooks/useApi.ts` — 15 TanStack Query hooks, `filterSelector` con `useShallow`

### C3 — Componentes UI reutilizables ✅
- [x] `PlotlyChart.tsx` — wrapper con `STITCH_LAYOUT` aplicado, `layout` prop sobrescribe
- [x] `KpiGrid.tsx` — grid 4 cols con borders, valores en Geist Mono teal
- [x] `Banner.tsx` — variantes `info` (teal) y `warning` (amber)
- [x] `Badge.tsx` — niveles A/A-/B/C con colores emerald/teal/amber/rose
- [x] `DataTable.tsx` — header label-caps + hover row + estado vacío
- [x] `SectionHeader.tsx` — título + subtítulo opcional + divider

### C4 — Layout ✅
- [x] `TopNav.tsx` — logo + 8 NavLink, activo con `border-b-2 border-primary`, botón hamburger en móvil
- [x] `Sidebar.tsx` — filtros desde API, escribe a Zustand, colapsable en móvil — *fix HU-30 aplicado post-auditoría*
- [x] `Layout.tsx` — TopNav fijo + Sidebar fijo + overlay móvil + `<Outlet/>` con `md:ml-60` — *fix HU-30 aplicado post-auditoría*
- [x] `App.tsx` — QueryClientProvider + BrowserRouter + 8 rutas con Layout
- [x] `main.tsx` — entry point

---

## FASE D — Frontend: 8 páginas ✅

| Página | Ruta | Stitch ref | Estado |
|--------|------|-----------|--------|
| ResumenEjecutivo | `/` | `resumen-general.html` | ✅ |
| Tendencias | `/tendencias` | `resumen-general.html` | ✅ |
| Geografía | `/geografia` | `analisis-geografico.html` | ✅ |
| Instituciones | `/instituciones` | `analisis-institucional.html` | ✅ |
| Desempeño por área | `/areas` | `analisis-por-area.html` | ✅ |
| Equidad y factores | `/equidad` | `analisis-socioeconomico.html` + `analisis-genero.html` | ✅ |
| Modelo y proyección | `/modelo` | `proyecciones-ml.html` | ✅ |
| Exportar | `/exportar` | `exportar-datos.html` | ✅ |

### D1 — ResumenEjecutivo (`/`) ✅
- [x] Banner pre-2014 · KpiGrid 4 KPIs · LineChart tendencia + vrect COVID · BarChart estudiantes/año (HU-25 corregido post-auditoría: usa `n_estudiantes`, no promedio) · resumen texto automático · DataTable alertas instituciones bajo promedio

### D2 — Tendencias (`/tendencias`) ✅
- [x] LineChart global · LineChart inglés · comparador dos periodos con métricas delta

### D3 — Geografía (`/geografia`) ✅
- [x] Layout 2 cols: BarChart horizontal RdYlGn + Treemap departamentos · caption cobertura

### D4 — Instituciones (`/instituciones`) ✅
- [x] GroupedBar público/privado · Scatter tamaño vs score · DataTable ranking · LineChart institución vs promedio · DataTable mejora entre años

### D5 — Desempeño por área (`/areas`) ✅
- [x] RadarChart + KPI cards (mejor/peor/brecha) · Small multiples 5 líneas · DonutChart niveles + nota pre-2014 · BarChart varianza · Vista Docente: buscador + BarChart brechas por área

### D6 — Equidad y factores (`/equidad`) ✅
- [x] LineChart género · GroupedBar área×género · BoxPlot internet · Scatter educación padre

### D7 — Modelo y proyección (`/modelo`) ✅
- [x] LineChart histórico + proyección + confidence band · Panel métricas (R², MAE, RMSE) · Button RF → feature importance · Buscador institución · Toggle Linear/RF

### D8 — Exportar (`/exportar`) ✅
- [x] Banner filtros activos · 3 botones descarga (CSV/Excel/PDF) con query params del store

---

## FASE E — Tests de frontend ⚠️

> **Verificación:** `cd frontend && npm run test`

### E1 — Tests de componentes ✅

| Archivo | Tests | Estado |
|---------|-------|--------|
| `Badge.test.tsx` | 4 | ✅ |
| `Banner.test.tsx` | 2 | ✅ |
| `DataTable.test.tsx` | 4 | ✅ |
| `KpiGrid.test.tsx` | 4 | ✅ |
| `SectionHeader.test.tsx` | 3 | ✅ |

### E2 — Tests de hooks ✅

| Archivo | Tests | Estado |
|---------|-------|--------|
| `useFilters.test.ts` | 6 | ✅ |
| `useApi.test.ts` | 14 | ✅ — verifica que cada hook llama al endpoint correcto con params correctos |

### E3 — Tests pendientes ⬜

- [ ] `frontend/src/components/layout/__tests__/Sidebar.test.tsx` — renderizado, estado abierto/cerrado en móvil, propagación de filtros
- [ ] `frontend/src/components/layout/__tests__/TopNav.test.tsx` — NavLink activo, botón hamburger
- [ ] `frontend/src/components/charts/__tests__/PlotlyChart.test.tsx` — renderizado básico con datos
- [ ] `frontend/src/pages/__tests__/ResumenEjecutivo.test.tsx` — mock API, verifica KpiGrid y charts
- [ ] Tests para las demás 7 páginas (Tendencias, Geografía, Instituciones, DesempeñoPorArea, EquidadFactores, ModeloProyeccion, Exportar)

---

## FASE F — Revisión integral ✅

> Ejecutada el 2026-05-30. Resultado: **APROBADO CON OBSERVACIONES**.

### Criterios verificados

- [x] Todos los endpoints responden con datos reales (DuckDB + Parquet 5.72M filas)
- [x] Las 8 páginas renderizan con tema dark Stitch (`#0e1515`, Geist Sans/Mono, teal `#55eff4`)
- [x] Los filtros del sidebar se propagan a todos los endpoints vía `useFilters` + `useApi`
- [x] Los 3 perfiles de usuario cubiertos: Analista (filtros + métricas), Rector (resumen + proyección), Docente (Vista Docente en `/areas`)
- [x] Sin texto "HU-XX" visible en la UI
- [x] Export funciona: CSV + Excel (`datos`, `resumen`, `por_anio`) + PDF
- [x] `npm run build` → `uvicorn backend.main:app` sirve el build estático correctamente

### HUs verificadas (30 totales)

| Estado | HUs |
|--------|-----|
| ✅ Completas (27) | HU-01, 02, 03, 04, 05, 06, 07, 08, 09, 10, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 25, 26, 27, 29, 30 |
| ⚠️ Parciales (3) | HU-11 (nivel_desempeño sin agregación por institución en API), HU-24 (Lectura Crítica sin desglose por género), HU-28 (learning_curve sin endpoint REST expuesto) |

---

## FASE G — Correcciones post-auditoría ✅

Todos los bugs identificados en la revisión integral fueron corregidos el 2026-05-30:

| # | Severidad | Archivo(s) | Corrección |
|---|-----------|-----------|-----------|
| 1 | Falla de test | `tests/test_backend_extra.py:144` | `'por_año'` → `'por_anio'` |
| 2 | Advertencia SQL | `backend/db.py:30,33` | Escaping de apostrofes en `genders` y `zones` |
| 3 | Feature importance | `backend/modeling.py`, `routers/modelo.py` | `modelo_random_forest()` retorna `(rf, metrics, feature_names)` |
| 4 | HU-25 | `backend/routers/tendencias.py`, `frontend/...ResumenEjecutivo.tsx`, `types.ts` | `/tendencias/global` agrega `n_estudiantes`; bar chart muestra conteo real |
| 5 | Seguridad | `etl_runner.py` | Credenciales PostgreSQL desde `os.getenv()` |
| 6 | HU-30 mobile | `Layout.tsx`, `Sidebar.tsx`, `TopNav.tsx` | Sidebar colapsable + overlay + botón hamburger |

---

## Próximos pasos recomendados

1. **Tests prioritarios** — completar Fase E3 (especialmente `Sidebar.test.tsx` por el cambio responsivo)
2. **Tests de modeling** — completar Fase B2 (`test_modeling.py`, `test_etl_transform.py`)
3. **HU-11 completa** — agregar endpoint `GET /api/areas/niveles?nombre_inst=X` que filtre `nivel_desempeno` por institución
4. **HU-28 completa** — exponer `learning_curve_puntaje_global()` como `GET /api/modelo/learning-curve`
5. **PR a main** — merge del branch `Kevin` cuando tests pasen al 100%
