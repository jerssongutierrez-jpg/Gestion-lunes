import os
import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text
from urllib.parse import quote_plus
import warnings
warnings.filterwarnings('ignore')

# ── Configuración ─────────────────────────────────────────────────────────────
RAW_DATA_DIR = './data/raw'
PROCESSED_DATA_DIR = './data/processed'
os.makedirs(RAW_DATA_DIR, exist_ok=True)
os.makedirs(PROCESSED_DATA_DIR, exist_ok=True)

USECOLS = [
    'PERIODO', 'ESTU_CONSECUTIVO', 'ESTU_GENERO', 'FAMI_ESTRATOVIVIENDA',
    'FAMI_TIENEINTERNET', 'FAMI_EDUCACIONPADRE', 'COLE_NOMBRE_ESTABLECIMIENTO',
    'COLE_MCPIO_UBICACION', 'COLE_DEPTO_UBICACION', 'COLE_AREA_UBICACION',
    'COLE_NATURALEZA', 'PUNT_GLOBAL', 'PUNT_MATEMATICAS', 'PUNT_LECTURA_CRITICA',
    'PUNT_INGLES', 'PUNT_SOCIALES_CIUDADANAS', 'PUNT_C_NATURALES',
]

POSTGRES_USER = os.getenv("POSTGRES_USER", "postgres")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "")
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")
POSTGRES_DB = os.getenv("POSTGRES_DB", "icfes_db")
DB_URL = (
    f"postgresql://{POSTGRES_USER}:{quote_plus(POSTGRES_PASSWORD)}"
    f"@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
)
CHUNKSIZE = 50_000

# ── 1. Extracción ─────────────────────────────────────────────────────────────
print("=" * 60)
print("PASO 1: EXTRACCIÓN")
print("=" * 60)

archivos = [f for f in os.listdir(RAW_DATA_DIR) if f.endswith('.csv')]
print(f"Archivos encontrados: {archivos}")

dfs = []
for archivo in archivos:
    ruta = os.path.join(RAW_DATA_DIR, archivo)
    print(f"Leyendo {archivo} ...")
    header = pd.read_csv(ruta, nrows=0, sep=',').columns.tolist()
    take = [c for c in USECOLS if c in header]
    df_temp = pd.read_csv(ruta, sep=',', usecols=take, low_memory=False)
    dfs.append(df_temp)
    print(f"  -> {len(df_temp):,} filas, {len(take)} columnas")

if not dfs:
    raise SystemExit("No se encontraron CSVs en data/raw/")

df_raw = pd.concat(dfs, ignore_index=True)
print(f"\nTotal consolidado: {df_raw.shape[0]:,} filas | {df_raw.shape[1]} columnas")

COLUMNAS_CRITICAS = ['PERIODO', 'ESTU_CONSECUTIVO', 'PUNT_GLOBAL', 'PUNT_MATEMATICAS',
                     'COLE_NOMBRE_ESTABLECIMIENTO', 'COLE_DEPTO_UBICACION']
faltantes = [c for c in COLUMNAS_CRITICAS if c not in df_raw.columns]
if faltantes:
    raise ValueError(f"Columnas críticas faltantes: {faltantes}")
print("✓ Validación de esquema OK")

# ── 2. Transformación ─────────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("PASO 2: TRANSFORMACIÓN")
print("=" * 60)

df_clean = df_raw.copy()

mapeo_columnas = {
    'ESTU_CONSECUTIVO': 'id_estudiante_icfes', 'ESTU_GENERO': 'genero',
    'FAMI_ESTRATOVIVIENDA': 'estrato', 'FAMI_TIENEINTERNET': 'acceso_internet',
    'FAMI_EDUCACIONPADRE': 'nivel_educ_padre',
    'COLE_NOMBRE_ESTABLECIMIENTO': 'nombre_inst', 'COLE_MCPIO_UBICACION': 'municipio',
    'COLE_DEPTO_UBICACION': 'departamento', 'COLE_AREA_UBICACION': 'zona',
    'COLE_NATURALEZA': 'naturaleza', 'PUNT_GLOBAL': 'puntaje_global',
    'PUNT_MATEMATICAS': 'puntaje_matematicas', 'PUNT_LECTURA_CRITICA': 'puntaje_lectura',
    'PUNT_INGLES': 'puntaje_ingles', 'PUNT_SOCIALES_CIUDADANAS': 'puntaje_sociales',
    'PUNT_C_NATURALES': 'puntaje_naturales', 'PERIODO': 'periodo',
}
df_clean.rename(columns={k: v for k, v in mapeo_columnas.items() if k in df_clean.columns}, inplace=True)

col_numericas = ['puntaje_global', 'puntaje_matematicas', 'puntaje_lectura',
                 'puntaje_ingles', 'puntaje_sociales', 'puntaje_naturales']
for col in col_numericas:
    if col in df_clean.columns:
        df_clean[col] = pd.to_numeric(df_clean[col], errors='coerce')

if 'id_estudiante_icfes' in df_clean.columns:
    cant_dup = df_clean.duplicated(subset=['id_estudiante_icfes']).sum()
    df_clean.drop_duplicates(subset=['id_estudiante_icfes'], inplace=True)
    print(f"Duplicados eliminados: {cant_dup:,} | Únicos: {len(df_clean):,}")

if 'periodo' in df_clean.columns:
    df_clean['anio'] = pd.to_numeric(
        df_clean['periodo'].astype(str).str.strip().str[:4], errors='coerce')
    ultimo_digito = df_clean['periodo'].astype(str).str.strip().str[-1]
    df_clean['semestre'] = ultimo_digito.map({'1':1,'2':2,'3':1,'4':2}).fillna(1).astype('Int64')

mask_post2014 = df_clean['anio'] >= 2014
print(f"Pre-2014 (puntajes NaN): {(~mask_post2014).sum():,}")
for col in col_numericas:
    if col in df_clean.columns:
        med = df_clean.loc[mask_post2014, col].median()
        df_clean.loc[mask_post2014 & df_clean[col].isna(), col] = med

for col in df_clean.select_dtypes(include=['object']).columns:
    df_clean[col] = df_clean[col].fillna('No reportado')

if 'acceso_internet' in df_clean.columns:
    df_clean['acceso_internet'] = (
        df_clean['acceso_internet']
        .map({'Si': True, 'No': False, 'S': True, 'N': False, 'No reportado': None})
        .fillna(False).astype(bool)
    )

if 'genero' in df_clean.columns:
    df_clean['genero'] = df_clean['genero'].astype(str).str.upper().str.strip()

if 'puntaje_global' in df_clean.columns:
    pg = df_clean['puntaje_global']
    df_clean['nivel_desempeno'] = np.select(
        [pg < 200, (pg >= 200) & (pg < 250), (pg >= 250) & (pg < 300), pg >= 300],
        ['C', 'B', 'A-', 'A'], default=None
    )

if 'naturaleza' in df_clean.columns:
    df_clean['tipo_colegio'] = (
        df_clean['naturaleza'].astype(str).str.upper().str.strip()
        .replace({'OFICIAL': 'Público', 'NO OFICIAL': 'Privado', 'NO REPORTADO': 'No reportado'})
    )

ruta_salida = os.path.join(PROCESSED_DATA_DIR, 'dataset_consolidado.csv')
df_clean.to_csv(ruta_salida, index=False)
print(f"CSV procesado guardado: {ruta_salida}")
print(f"Shape final: {df_clean.shape[0]:,} x {df_clean.shape[1]}")

# ── 3. Carga a PostgreSQL ─────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("PASO 3: CARGA A POSTGRESQL")
print("=" * 60)

import traceback

try:
    engine = create_engine(DB_URL)
    print("Conexión a PostgreSQL establecida. Modo: replace")

    # Dim_Tiempo
    cols_tiempo = [c for c in ['anio', 'periodo', 'semestre'] if c in df_clean.columns]
    periodos = (df_clean[cols_tiempo].drop_duplicates()
                .dropna(subset=['anio', 'periodo'])
                .sort_values(['anio', 'periodo']).reset_index(drop=True))
    if 'semestre' in periodos.columns:
        periodos['semestre'] = periodos['semestre'].astype('float').astype('Int64')
    periodos.index += 1
    periodos.index.name = 'id_tiempo'
    periodos.to_sql('dim_tiempo', con=engine, if_exists='replace', index=True)
    print(f"dim_tiempo: {len(periodos)} registros.")

    # Dim_Área
    dim_area = pd.DataFrame({
        'nombre_area': ['Matemáticas','Lectura Crítica','Inglés','Sociales y Ciudadanas','Ciencias Naturales','Global'],
        'columna_dataset': ['puntaje_matematicas','puntaje_lectura','puntaje_ingles','puntaje_sociales','puntaje_naturales','puntaje_global'],
    }, index=range(1, 7))
    dim_area.index.name = 'id_area'
    dim_area.to_sql('dim_area', con=engine, if_exists='replace', index=True)
    print(f"dim_area: {len(dim_area)} registros.")

    # Dim_Institución — groupby garantiza join 1-a-1, sin explosión de filas
    cols_inst = [c for c in ['nombre_inst','municipio','departamento','zona','naturaleza','tipo_colegio'] if c in df_clean.columns]
    df_work = df_clean.copy()
    df_work['id_institucion'] = df_work.groupby(cols_inst, sort=False, dropna=False).ngroup() + 1
    dim_institucion = (df_work[cols_inst + ['id_institucion']]
                       .drop_duplicates('id_institucion')
                       .set_index('id_institucion').sort_index())
    dim_institucion.to_sql('dim_institucion', con=engine, if_exists='replace', index=True)
    print(f"dim_institucion: {len(dim_institucion):,} registros.")

    # Dim_Estudiante
    cols_estu = [c for c in ['id_estudiante_icfes','genero','estrato','acceso_internet','nivel_educ_padre'] if c in df_work.columns]
    dim_estudiante = df_work[cols_estu].drop_duplicates().set_index('id_estudiante_icfes')
    dim_estudiante.to_sql('dim_estudiante', con=engine, if_exists='replace', index=True, chunksize=CHUNKSIZE)
    print(f"dim_estudiante: {len(dim_estudiante):,} registros.")

    # Hechos_Resultados
    dim_tiempo_ref = periodos.reset_index()[['id_tiempo', 'periodo']]
    df_hechos = df_work.merge(dim_tiempo_ref, on='periodo', how='left')
    cols_hechos = [c for c in ['id_estudiante_icfes','id_institucion','id_tiempo',
                               'puntaje_global','puntaje_matematicas','puntaje_lectura',
                               'puntaje_ingles','puntaje_sociales','puntaje_naturales',
                               'nivel_desempeno'] if c in df_hechos.columns]
    hechos_final = df_hechos[cols_hechos].copy().reset_index(drop=True)
    hechos_final.index += 1
    hechos_final.index.name = 'id_resultado'

    n_esp = len(df_clean)
    if len(hechos_final) != n_esp:
        print(f"⚠ ADVERTENCIA: esperadas={n_esp:,}, obtenidas={len(hechos_final):,}")

    print(f"Insertando {len(hechos_final):,} registros en hechos_resultados (chunksize={CHUNKSIZE:,})...")
    hechos_final.to_sql('hechos_resultados', con=engine, if_exists='replace',
                        index=True, chunksize=CHUNKSIZE)
    print(f"hechos_resultados: {len(hechos_final):,} registros.")

    # Validación post-carga
    with engine.connect() as conn:
        n = conn.execute(text("SELECT COUNT(*) FROM hechos_resultados")).scalar()
        avg_r = conn.execute(text(
            "SELECT AVG(h.puntaje_global) FROM hechos_resultados h "
            "JOIN dim_tiempo t ON h.id_tiempo = t.id_tiempo WHERE t.anio >= 2014"
        )).scalar()
        n_dims = {t: conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar()
                  for t in ['dim_tiempo','dim_area','dim_institucion','dim_estudiante']}
    print(f"\n=== VALIDACIÓN POST-CARGA ===")
    print(f"hechos_resultados: {n:,} registros")
    if avg_r:
        print(f"Promedio global 2014+: {avg_r:.2f}")
    for tbl, cnt in n_dims.items():
        print(f"{tbl}: {cnt:,} registros")
    print("*** CARGA FINALIZADA ***")

except Exception as e:
    print(f"\nError: {e}")
    traceback.print_exc()
