# Guía de Instalación y Configuración

## Requisitos del sistema

| Requisito | Mínimo | Recomendado |
|-----------|--------|-------------|
| Python | 3.10+ | 3.13 |
| Node.js | 18+ | 22 LTS |
| RAM | 8 GB | 16 GB |
| Disco libre | 10 GB | 20 GB |
| SO | Windows 10+, macOS 11+, Ubuntu 20.04+ | Windows 11 |
| PostgreSQL | 14+ (solo para ETL) | 17 |

## 1. Clonar el repositorio

```bash
git clone <repo-url>
cd Gestion-lunes
```

## 2. Instalar dependencias Python

```bash
py -m pip install -r requirements.txt
```

Las dependencias clave son: `fastapi`, `uvicorn`, `duckdb`, `pandas`, `numpy`, `scikit-learn`, `pyarrow`, `openpyxl`, `fpdf2`, `sqlalchemy`, `psycopg2-binary`.

## 3. Descargar los datos

Descargar los archivos CSV de microdatos ICFES desde el portal oficial:
- **URL**: [datos.gov.co](https://www.datos.gov.co) → buscar "Saber 11 microdatos"
- **Periodos**: 2010-1 al 2022-2
- **Destino**: colocar en `data/raw/`

El archivo real usado en este proyecto: `Resultados_únicos_Saber_11_20260529.csv` (~3.5 GB, 7.1M filas).

> **Importante**: Los archivos ICFES usan separador coma (`,`). Si el archivo usa punto y coma (`;`), la carga producirá un DataFrame con solo 2 columnas.

## 4. Ejecutar el ETL

```bash
py etl_runner.py
```

Esto ejecuta el pipeline completo:
1. Lee el CSV de `data/raw/`
2. Análisis exploratorio (EDA — CRISP-DM Fase 2)
3. Transforma y limpia los datos
4. Guarda `data/processed/dataset_consolidado.parquet` (usado por el backend API)
5. Guarda `data/processed/dataset_consolidado.csv` (legible en Excel)
6. Carga el star schema en PostgreSQL (requiere que PostgreSQL esté corriendo)

Output esperado al final:
```
*** CARGA FINALIZADA ***
hechos_resultados: 5,720,733 registros
Promedio global 2014+: 253.36
```

### Si PostgreSQL no está disponible

El ETL genera el Parquet igualmente. El backend API puede funcionar solo con el Parquet (sin PostgreSQL).

## 5. Iniciar PostgreSQL (Windows, solo para ETL)

El servicio se llama `postgresql-x64-17`. Si no arranca automáticamente:

```powershell
# En PowerShell como Administrador:
Start-Service postgresql-x64-17
```

O desde `services.msc` → buscar `postgresql-x64-17` → Iniciar.

## 6. Iniciar el backend API

```bash
py -m uvicorn backend.main:app --reload
```

El backend se inicia en `http://localhost:8000`.
- Documentación automática: `http://localhost:8000/docs`
- Salud: `http://localhost:8000/health`

## 7. Instalar dependencias del frontend

```bash
cd frontend
npm install
```

## 8. Iniciar el frontend (modo desarrollo)

```bash
# Dentro de frontend/
npm run dev
```

El frontend se abre en `http://localhost:5173`. Requiere que el backend esté corriendo en `localhost:8000` (el proxy de Vite redirige `/api/*` automáticamente).

## Flujo completo (desarrollo)

```
Terminal 1:  py -m uvicorn backend.main:app --reload
Terminal 2:  cd frontend && npm run dev
Navegador:   http://localhost:5173
```

## Modo producción (build estático)

```bash
# Compilar el frontend
cd frontend
npm run build   # genera frontend/dist/

# Iniciar FastAPI (sirve el frontend desde dist/)
cd ..
py -m uvicorn backend.main:app
```

El backend sirve la app React desde `frontend/dist/` y la API desde `/api/*`. Solo se necesita un proceso.

## Ejecutar los tests

```bash
# Tests de backend (requiere que el Parquet exista en data/processed/)
pytest tests/ -v

# Tests de frontend
cd frontend
npm test
```

Los tests de backend cubren los 18 endpoints principales con FastAPI TestClient (no requieren servidor corriendo).

## Configuración de credenciales

**PostgreSQL** — crear un archivo `.env` en la raíz o editar directamente en `etl_runner.py`:
```
POSTGRES_USER=postgres
POSTGRES_PASSWORD=tu_contraseña
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=icfes_db
```

## Troubleshooting

| Problema | Causa | Solución |
|----------|-------|----------|
| `ModuleNotFoundError: duckdb` | Dependencias no instaladas | `py -m pip install duckdb` |
| Backend devuelve 500 en todos los endpoints | Parquet no generado | Ejecutar `py etl_runner.py` primero |
| Frontend no conecta al backend | CORS o proxy mal configurado | Verificar que el backend esté en `localhost:8000` |
| CSV se carga con 2 columnas | Separador `;` en vez de `,` | Verificar separador del archivo ICFES |
| `Connection refused` PostgreSQL | Servicio apagado | Iniciar `postgresql-x64-17` como Administrador |
| `MemoryError` en carga PostgreSQL | Join many-to-many en hechos | Usar `etl_runner.py` (ya tiene el fix con `ngroup()`) |
| Tests fallan con `FileNotFoundError` | Parquet no existe | Ejecutar ETL o usar datos de prueba mock |
| Frontend build falla | TypeScript errors | `cd frontend && npm run lint` para ver errores |
| Tab Instituciones muestra "Error al cargar datos" | `top_n=500` supera el límite `le=200` del endpoint → 422 | Ver BUG-03 en `docs/bugs.md`. Ya corregido: límite subido a `le=1000` |
| Gráficas Plotly se superponen al cambiar filtros | `height: '100%'` + `useResizeHandler` colapsa SVG | Ver BUG-01 en `docs/bugs.md`. Ya corregido en `PlotlyChart.tsx` |
| Tab Modelo: "Maximum update depth exceeded" | `useFilters((s) => s.toQueryParams())` devuelve objeto nuevo en cada render | Ver BUG-02 en `docs/bugs.md`. Ya corregido en `ModeloProyeccion.tsx` |
| Procesos backend/frontend se cierran al salir del script (Windows) | `bash &` no persiste procesos en Windows | Usar `Start-Process` de PowerShell; ver BUG-04 en `docs/bugs.md` |

## Notas sobre rendimiento del backend

| Optimización | Impacto |
|---|---|
| DuckDB lee Parquet columnarmente | < 200 ms por endpoint sin caché |
| Parquet snappy (~450 MB) vs CSV (~1.8 GB) | 4× menos disco, 10-50× más rápido de leer |
| TanStack Query staleTime = 5 min | Los mismos filtros no re-consultan el backend por 5 min |
| FilterParams como Depends() | Un solo parse de query params reutilizado en 9 routers |
