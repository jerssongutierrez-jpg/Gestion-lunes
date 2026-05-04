# Proyecto Analítica de Resultados ICFES Saber 11

Este proyecto contiene un pipeline de Extracción, Transformación y Carga (ETL) para procesar datos de las pruebas Saber 11 del ICFES y almacenarlos en un modelo de base de datos relacional (PostgreSQL).

## Integrantes

Kevin Alexander Marín – 2160364
Jersson Gutierrez Gonzalez – 2060071
Andres Felipe Rojas – 2160328

## 🚀 Estado Actual de Implementación

Hasta el momento, se ha implementado la base principal del pipeline dentro de un entorno interactivo en Jupyter Notebook.

### 1. Entorno Virtual y Dependencias
- Se configuró un entorno virtual (`venv`).
- Se instalaron las librerías base necesarias para el análisis y manejo de datos: `pandas`, `numpy`, `requests`, `sqlalchemy`, y `psycopg2-binary` (para la conexión a PostgreSQL).

### 2. Pipeline ETL (Implementado en `ETL_Saber11.ipynb`)

El pipeline consta de tres fases principales implementadas de forma secuencial:

#### Extracción (Extract)
- Sistema automatizado para leer múltiples archivos CSV de la carpeta `./data/raw/` (como `Resultados_únicos_Saber_11_20260503.csv` y `Saber_11°_2020-2_20260503.csv`).
- Concatenación y consolidación de todos los archivos encontrados en un único DataFrame base para su posterior tratamiento.

#### Transformación (Transform)
- **Estandarización de columnas:** Renombrado de las variables crudas (ej. `ESTU_CONSECUTIVO` a `id_estudiante_icfes`, `PUNT_GLOBAL` a `puntaje_global`).
- **Limpieza de datos:** Eliminación de registros duplicados basados en la llave principal del estudiante.
- **Tratamiento de nulos (Imputación):** Llenado de nulos con la mediana para variables numéricas (puntajes) y con la etiqueta "No reportado" para variables categóricas.
- **Normalización:** Homologación de textos y formato booleano para variables como "acceso_internet" y "genero".
- **Variables derivadas:** Creación de una nueva columna `nivel_desempeno` basada en el puntaje global del estudiante (clasificación en Avanzado, Satisfactorio, Mínimo y Deficiente).

#### Carga (Load)
- Conexión a la base de datos PostgreSQL local (`icfes_db`) utilizando SQLAlchemy.
- Modelado multidimensional creando tablas en formato esquema de estrella:
  - **`dim_institucion`**: Dimensión de características del colegio.
  - **`dim_estudiante`**: Dimensión de información sociodemográfica.
  - **`hechos_resultados`**: Tabla de hechos con los puntajes centralizados y claves foráneas.

### 3. Archivos y Estructura Actual
- `data/raw/`: Carpeta donde se almacenan los datasets crudos en formato `.csv` para ser detectados y cargados.
- `data/processed/`: Carpeta de salida para almacenar el resultado normalizado si se desea guardar como CSV localmente.
- `ETL_Saber11.ipynb`: Notebook interactivo que concentra el flujo de todo el procesamiento ETL.
- Modulos de Python sueltos (`extractor.py`, `transformer.py`, `loader.py`) listos para ser estructurados en caso de pasar el código a producción fuera de los notebooks.

## 🛠️ Próximos pasos
- Ejecutar la visualización analítica de los datos cargados.
- Orquestación de scripts (si se desea migrar de Notebook a scripts automatizados como Airflow).