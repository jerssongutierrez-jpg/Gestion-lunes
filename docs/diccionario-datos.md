# Diccionario de Datos — ICFES Saber 11

## Estadísticas del dataset real (data/raw/Resultados_únicos_Saber_11_20260529.csv)

| Métrica | Valor |
|---------|-------|
| Filas totales | 7,109,704 |
| Filas únicas (post-deduplicación por `ESTU_CONSECUTIVO`) | 5,720,733 |
| Duplicados | 1,388,971 |
| Columnas en el CSV | 51 |
| Columnas usadas por el ETL | 17 (via `USECOLS`) |
| Separador | `,` (coma) |
| Rango de periodos | 20101 → 20224 |
| Rango de años | 2010–2022 |

## Advertencia crítica: datos 2010–2013 sin PUNT_GLOBAL

Los años 2010–2013 corresponden al **formato ICFES antiguo** (pre-reforma 2014). En esos registros `PUNT_GLOBAL` es **100% nulo** porque el examen no calculaba ese indicador. Desde 2014 la cobertura es casi completa:

| Año | Registros | % nulos PUNT_GLOBAL |
|-----|-----------|---------------------|
| 2010 | 670,030 | 100% |
| 2011 | 650,420 | 100% |
| 2012 | 680,388 | 100% |
| 2013 | 583,775 | 100% |
| 2014 | 571,637 | 4.4% (transición) |
| 2015–2022 | ~4,953,454 | 0% |

**¿Se puede calcular PUNT_GLOBAL para 2010-2013?** No. El ICFES antiguo medía solo 2 áreas (Matemáticas e Inglés, escala 0-127), no las 5 del formato nuevo. PUNT_LECTURA_CRITICA, PUNT_SOCIALES y PUNT_C_NATURALES también son 100% nulos en esos años. No hay base para calcular un puntaje global equivalente.

| Columna | 2010-2013 disponible | Escala antigua |
|---------|---------------------|----------------|
| PUNT_MATEMATICAS | Sí | 0–127 |
| PUNT_INGLES | Sí | 0–117 |
| PUNT_LECTURA_CRITICA | No (100% nulo) | — |
| PUNT_SOCIALES_CIUDADANAS | No (100% nulo) | — |
| PUNT_C_NATURALES | No (100% nulo) | — |
| PUNT_GLOBAL | No (100% nulo) | — |

**Uso válido de registros 2010-2013**: análisis geográficos (departamento, municipio, zona), socioeconómicos (estrato, acceso_internet, nivel_educ_padre) y estadísticas de cobertura. No para análisis de puntajes.

**Consecuencia para el ETL**: los puntajes de 2010-2013 se mantienen como NaN. El análisis de puntajes es confiable **solo desde 2014**.



## Mapeo de columnas: crudo → normalizado

| Columna cruda (CSV ICFES) | Columna normalizada | Tipo | Descripción |
|---------------------------|---------------------|------|-------------|
| `ESTU_CONSECUTIVO` | `id_estudiante_icfes` | str | Identificador único del estudiante |
| `ESTU_GENERO` | `genero` | str | Género del estudiante (M/F, normalizado a mayúsculas) |
| `FAMI_ESTRATOVIVIENDA` | `estrato` | str | Estrato socioeconómico de la vivienda |
| `FAMI_TIENEINTERNET` | `acceso_internet` | bool | Acceso a internet en el hogar |
| `FAMI_EDUCACIONPADRE` | `nivel_educ_padre` | str | Nivel educativo del padre |
| `COLE_NOMBRE_ESTABLECIMIENTO` | `nombre_inst` | str | Nombre del colegio |
| `COLE_MCPIO_UBICACION` | `municipio` | str | Municipio del colegio |
| `COLE_DEPTO_UBICACION` | `departamento` | str | Departamento del colegio |
| `COLE_AREA_UBICACION` | `zona` | str | Zona (urbana/rural) |
| `COLE_NATURALEZA` | `naturaleza` | str | Naturaleza del colegio (OFICIAL / NO OFICIAL) |
| `PUNT_GLOBAL` | `puntaje_global` | float | Puntaje global Saber 11 (0–500) |
| `PUNT_MATEMATICAS` | `puntaje_matematicas` | float | Puntaje matemáticas |
| `PUNT_LECTURA_CRITICA` | `puntaje_lectura` | float | Puntaje lectura crítica |
| `PUNT_INGLES` | `puntaje_ingles` | float | Puntaje inglés |
| `PUNT_SOCIALES_CIUDADANAS` | `puntaje_sociales` | float | Puntaje sociales y ciudadanas |
| `PUNT_C_NATURALES` | `puntaje_naturales` | float | Puntaje ciencias naturales |
| `PERIODO` | `periodo` | str | Periodo ICFES (ej. "20202") |

## Columnas derivadas (no están en el CSV crudo)

| Columna | Tipo | Lógica de creación |
|---------|------|--------------------|
| `anio` | int | `periodo[:4]` convertido a entero |
| `nivel_desempeno` | str | A (≥300), A- (250–299), B (200–249), C (<200) |
| `tipo_colegio` | str | OFICIAL→"Público", NO OFICIAL→"Privado" |

## Valores reales en columnas categóricas clave

| Columna normalizada | Valores reales en dataset | Notas |
|---------------------|--------------------------|-------|
| `zona` (de `COLE_AREA_UBICACION`) | `"URBANO"`, `"RURAL"` | En **mayúsculas** — el código no normaliza casing de zona |
| `estrato` (de `FAMI_ESTRATOVIVIENDA`) | `"Estrato 1"` … `"Estrato 6"`, `"Sin Estrato"` | Texto completo, no solo número |
| `genero` | `"M"`, `"F"` | Se normaliza a mayúsculas con `.upper().strip()` |
| `naturaleza` | `"OFICIAL"`, `"NO OFICIAL"` | En mayúsculas |
| `acceso_internet` | `"Si"`, `"No"` | Se convierte a booleano |
| `nivel_educ_padre` | Texto libre (ej. "Secundaria", "Universitaria") | Cadenas variables |

## Columnas adicionales disponibles en el CSV (no usadas por el ETL)

El dataset tiene 51 columnas. Las 34 no incluidas en `MAPEO_COLUMNAS` contienen información potencialmente útil:

| Columna | Descripción |
|---------|-------------|
| `FAMI_CUARTOSHOGAR` | Número de cuartos en el hogar |
| `FAMI_PERSONASHOGAR` | Personas en el hogar |
| `FAMI_TIENEAUTOMOVIL` | Tiene automóvil (Si/No) |
| `FAMI_TIENECOMPUTADOR` | Tiene computador (Si/No) |
| `FAMI_TIENELAVADORA` | Tiene lavadora (Si/No) |
| `FAMI_EDUCACIONMADRE` | Nivel educativo de la madre |
| `DESEMP_INGLES` | Nivel de inglés (A-, A1, A2, B1, B+) |
| `ESTU_FECHANACIMIENTO` | Fecha de nacimiento del estudiante |
| `ESTU_DEPTO_RESIDE` / `ESTU_MCPIO_RESIDE` | Lugar de residencia |
| `COLE_BILINGUE` | Si el colegio es bilingüe |
| `COLE_CALENDARIO` | Calendario escolar (A/B) |
| `COLE_CARACTER` | Carácter del colegio |
| `COLE_JORNADA` | Jornada escolar |
| `COLE_NOMBRE_SEDE` | Nombre de la sede |

## Reglas de imputación

| Tipo de columna | Estrategia |
|-----------------|------------|
| Puntajes (float) | Mediana de la columna |
| Categóricas (object) | "No reportado" |
| `acceso_internet` | False si no está en {Si, No, S, N} |

## Estructura del star schema (PostgreSQL)

### `dim_institucion`
- `nombre_inst`, `municipio`, `departamento`, `zona`, `naturaleza`, `tipo_colegio`

### `dim_estudiante`
- `id_estudiante_icfes`, `genero`, `estrato`, `acceso_internet`, `nivel_educ_padre`

### `hechos_resultados`
- FK a `dim_institucion` y `dim_estudiante`
- `periodo`, `anio`, `puntaje_global`, `puntaje_matematicas`, `puntaje_lectura`, `puntaje_ingles`, `puntaje_sociales`, `puntaje_naturales`, `nivel_desempeno`

## Notas de calidad de datos

- Deduplicación: se conserva el primer registro por `id_estudiante_icfes`.
- Los puntajes fuera de rango no se filtran; se imputa con mediana si son NaN.
- La columna `genero` se normaliza a mayúsculas + strip antes de usar.
- Archivos ICFES con separador `,`; si el archivo usa `;` puede fallar la carga.
