# Documentación del Pipeline ETL

## Estadísticas reales del dataset

| Dato | Valor |
|------|-------|
| Archivo fuente | `Resultados_únicos_Saber_11_20260529.csv` |
| Filas brutas | 7,109,704 |
| Filas únicas (post-dedup) | 5,720,733 |
| Duplicados eliminados | 1,388,971 |
| Columnas en CSV | 51 |
| Columnas usadas | 17 |
| Periodos | 20101 → 20224 |
| Años | 2010–2022 |
| Promedio global 2014+ | 253.36 puntos |

## Advertencia crítica: años 2010–2013 sin PUNT_GLOBAL

Los registros de 2010–2013 corresponden al formato ICFES antiguo y tienen `PUNT_GLOBAL = NaN` en el **100% de los casos** (2,300,006 registros). El ETL los conserva con NaN — imputarlos con mediana introduciría datos ficticios. Para análisis de puntaje global usar siempre `df[df['anio'] >= 2014]`.

## Cómo ejecutar el ETL

**Opción A — Script Python (recomendada, sin necesidad de Jupyter):**
```bash
py etl_runner.py
```

**Opción B — Notebook Jupyter:**
```bash
jupyter notebook ETL_Saber11.ipynb
# Ejecutar todas las celdas en orden
```

## Estructura de archivos

```
ETL_Saber11.ipynb              ← notebook ejecutable (pipeline + EDA interactivo)
etl_runner.py                  ← script Python equivalente (sin Jupyter)
backend/db.py                  ← lee el Parquet vía DuckDB en runtime
data/
  raw/                         ← CSVs crudos ICFES (gitignored)
  processed/
    dataset_consolidado.csv      ← salida legible del ETL (gitignored)
    dataset_consolidado.parquet  ← usado por el backend API (gitignored)
```

## Fase 1: Extracción

**Fuente**: `data/raw/*.csv`

**Lógica**:
1. Lista todos los `.csv` en `data/raw/`.
2. Lee cada archivo con `pd.read_csv(sep=',', low_memory=False)`.
3. Detecta columnas disponibles y selecciona solo las 17 del `MAPEO_COLUMNAS`.
4. Concatena todos los DataFrames.
5. Valida que las columnas críticas estén presentes.

**Gotcha crítico**: Los archivos ICFES usan separador `,` (coma). Si se abre con Excel y se guarda, puede cambiar a `;`, dejando el DataFrame con solo 2 columnas. Verificar con `head -1 archivo.csv`.

**Columnas seleccionadas (USECOLS):**

| Columna cruda ICFES | Columna renombrada |
|---------------------|-------------------|
| `ESTU_CONSECUTIVO` | `id_estudiante_icfes` |
| `ESTU_GENERO` | `genero` |
| `FAMI_ESTRATOVIVIENDA` | `estrato` |
| `FAMI_TIENEINTERNET` | `acceso_internet` |
| `FAMI_EDUCACIONPADRE` | `nivel_educ_padre` |
| `COLE_NOMBRE_ESTABLECIMIENTO` | `nombre_inst` |
| `COLE_MCPIO_UBICACION` | `municipio` |
| `COLE_DEPTO_UBICACION` | `departamento` |
| `COLE_AREA_UBICACION` | `zona` |
| `COLE_NATURALEZA` | `naturaleza` |
| `PUNT_GLOBAL` | `puntaje_global` |
| `PUNT_MATEMATICAS` | `puntaje_matematicas` |
| `PUNT_LECTURA_CRITICA` | `puntaje_lectura` |
| `PUNT_INGLES` | `puntaje_ingles` |
| `PUNT_SOCIALES_CIUDADANAS` | `puntaje_sociales` |
| `PUNT_C_NATURALES` | `puntaje_naturales` |
| `PERIODO` | `periodo` |

## Fase 2: Análisis Exploratorio (EDA — CRISP-DM Fase 2)

Ejecutado en `ETL_Saber11.ipynb` antes de la transformación:

- Shape del dataset crudo
- Distribución de registros por año
- Porcentaje de nulos en columnas de puntaje
- Estadísticas descriptivas de `PUNT_GLOBAL` (solo registros con valor)
- Conteo de duplicados por `ESTU_CONSECUTIVO`
- Distribución de variables categóricas clave

## Fase 3: Transformación

Implementada en `_transformar()` (`data_loader.py`) y `transformar_datos()` (`ETL_Saber11.ipynb`).

| Paso | Descripción |
|------|-------------|
| 1 | Renombrado de columnas (17 columnas) |
| 2 | Conversión de puntajes a numérico |
| 3 | Deduplicación por `id_estudiante_icfes` |
| 4 | Calcular `anio` desde `periodo` (primeros 4 dígitos) |
| 5 | Calcular `semestre` desde último dígito del periodo |
| 6 | Imputar puntajes con mediana — solo filas 2014+, solo NaN |
| 7 | Imputar categóricas con "No reportado" |
| 8 | `acceso_internet`: Si/S → True, No/N → False |
| 9 | `genero` → `.upper().strip()` |
| 10 | `nivel_desempeno` (None para pre-2014, C/B/A-/A para 2014+) |
| 11 | `tipo_colegio`: OFICIAL → Público, NO OFICIAL → Privado |

### Reglas de `nivel_desempeno`:

```
puntaje_global < 200        → "C"   (Deficiente)
200 ≤ puntaje_global < 250  → "B"   (Mínimo)
250 ≤ puntaje_global < 300  → "A-"  (Satisfactorio)
puntaje_global ≥ 300        → "A"   (Avanzado)
pre-2014 (NaN)              → None  (sin clasificar)
```

### Cálculo de semestre:

```
Último dígito del PERIODO:
  1 → semestre 1
  2 → semestre 2
  3 → semestre 1 (extraordinario)
  4 → semestre 2 (extraordinario)
```

## Fase 4: Carga

### A — Parquet (dashboard, generado automáticamente por etl_runner.py)

```python
df_procesado.to_parquet('data/processed/dataset_consolidado.parquet',
                        index=False, compression='snappy')
```

Tiempo de lectura posterior: ~8s vs ~30s del CSV.

### B — CSV (legacy, legible en Excel)

```python
df_procesado.to_csv('data/processed/dataset_consolidado.csv', index=False)
```

### C — PostgreSQL (star schema, fuente analítica oficial)

**Star schema — 5 tablas:**

| Tabla | Registros | Descripción |
|-------|-----------|-------------|
| `dim_tiempo` | 23 | Periodos únicos con anio, semestre |
| `dim_area` | 6 | Catálogo de áreas evaluadas |
| `dim_institucion` | 18,932 | Colegios únicos por combinación de atributos |
| `dim_estudiante` | 5,720,733 | Perfil socioeconómico del estudiante |
| `hechos_resultados` | 5,720,733 | Puntajes + FKs a las 4 dimensiones |

**Fix crítico aplicado en la carga:** La asignación de `id_institucion` usa `groupby().ngroup()` para garantizar un join 1-a-1 en `hechos_resultados`. La versión anterior con `merge` en `nombre_inst` producía una explosión de 14.7M filas (muchas instituciones comparten el mismo nombre en el dataset).

**Validación post-carga:**
```sql
SELECT COUNT(*) FROM hechos_resultados;              -- 5,720,733
SELECT AVG(h.puntaje_global)
FROM hechos_resultados h
JOIN dim_tiempo t ON h.id_tiempo = t.id_tiempo
WHERE t.anio >= 2014;                                -- ~253.36
```

## Uso del Parquet en el backend

El backend API (`backend/db.py`) lee el Parquet directamente con DuckDB:

```python
duckdb.connect().execute(f"SELECT … FROM '{PARQUET}' WHERE {where_clause}")
```

DuckDB aplica proyección y predicado pushdown sobre el Parquet, lo que permite < 200 ms por consulta sin cargar el dataset completo en RAM.

### Comparación: ETL vs backend

| Aspecto | `ETL_Saber11.ipynb` / `etl_runner.py` | `backend/` (FastAPI + DuckDB) |
|---------|---------------------------------------|-------------------------------|
| Propósito | Pipeline completo: EDA + transformación + carga | API REST: consultas sobre Parquet |
| Salida | CSV + Parquet + PostgreSQL | JSON (respuestas HTTP) |
| Tecnología | pandas + SQLAlchemy + psycopg2 | DuckDB + FastAPI + Pydantic |
| Cuándo ejecutar | Una vez (o cuando hay datos nuevos) | En cada request del frontend |
| `acceso_internet` desconocido | `None` | Lee el valor del Parquet tal cual |
