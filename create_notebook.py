import nbformat as nbf

nb = nbf.v4.new_notebook()

markdown_intro = """
# Proceso ETL - Analítica de Resultados ICFES Saber 11
Este notebook contiene el proceso de Extracción, Transformación y Carga (ETL) de los datos del ICFES, tal como se plantea en el documento del proyecto.
"""

code_imports = """
import os
import requests
import pandas as pd
import numpy as np
from sqlalchemy import create_engine
import warnings
warnings.filterwarnings('ignore')
"""

markdown_e = """
## 1. Extracción (Extraction)
Como mencionaste que ya tienes 2 datasets descargados, este paso puede simplemente leer los archivos locales. Sin embargo, también se incluye la lógica para descargar nuevos datasets desde el portal de datos abiertos si fuera necesario.
"""

code_e = """
# Definir rutas
RAW_DATA_DIR = './data/raw'
PROCESSED_DATA_DIR = './data/processed'

# Crear carpetas si no existen
os.makedirs(RAW_DATA_DIR, exist_ok=True)
os.makedirs(PROCESSED_DATA_DIR, exist_ok=True)

# Supongamos que tus 2 datasets ya están en la carpeta data/raw
# Aquí listaríamos los archivos disponibles
archivos_descargados = [f for f in os.listdir(RAW_DATA_DIR) if f.endswith('.csv')]
print(f"Archivos encontrados para procesar: {archivos_descargados}")

# Función opcional para descargar nuevos datasets en el futuro
def descargar_dataset_icfes(url, anio, periodo):
    ruta_carpeta = os.path.join(RAW_DATA_DIR, f"{anio}-{periodo}")
    os.makedirs(ruta_carpeta, exist_ok=True)
    nombre_archivo = os.path.join(ruta_carpeta, f"Saber_11_{anio}_{periodo}.csv")
    
    print(f"Descargando datos de {anio}-{periodo}...")
    # response = requests.get(url)
    # with open(nombre_archivo, 'wb') as f:
    #     f.write(response.content)
    print("Descarga completada (Simulada).")

# Leer todos los datasets locales y unirlos en un solo DataFrame
dfs = []
for archivo in archivos_descargados:
    ruta = os.path.join(RAW_DATA_DIR, archivo)
    # Se usa low_memory=False por la cantidad de columnas
    df_temp = pd.read_csv(ruta, sep=';', low_memory=False) 
    dfs.append(df_temp)

if dfs:
    df_raw = pd.concat(dfs, ignore_index=True)
    print(f"Total de registros cargados: {df_raw.shape[0]}")
else:
    print("No se encontraron datasets. Por favor, coloca tus 2 archivos CSV en la carpeta './data/raw'.")
    # DataFrame vacío para que el código siga ejecutándose como ejemplo
    df_raw = pd.DataFrame(columns=[
        'ESTU_CONSECUTIVO', 'ESTU_GENERO', 'FAMI_ESTRATOVIVIENDA', 'FAMI_TIENEINTERNET',
        'FAMI_EDUCACIONPADRE', 'COLE_NOMBRE_ESTABLECIMIENTO', 'COLE_MCPIO_UBICACION',
        'COLE_DEPTO_UBICACION', 'COLE_AREA_UBICACION', 'COLE_NATURALEZA',
        'PUNT_GLOBAL', 'PUNT_MATEMATICAS', 'PUNT_LECTURA_CRITICA', 'PUNT_INGLES',
        'PUNT_SOCIALES_CIUDADANAS', 'PUNT_C_NATURALES', 'PERIODO'
    ])
"""

markdown_t = """
## 2. Transformación y Normalización (Transformation)
En este paso procedemos a estandarizar, limpiar y transformar los datos brutos.
"""

code_t = """
def transformar_datos(df):
    print("Iniciando transformación de datos...")
    df_clean = df.copy()
    
    # 1. Estandarización de nombres de columnas (Mapeo a un estándar)
    # Ejemplo de renombrado de columnas comunes
    column_mapping = {
        'ESTU_CONSECUTIVO': 'id_estudiante_icfes',
        'ESTU_GENERO': 'genero',
        'FAMI_ESTRATOVIVIENDA': 'estrato',
        'FAMI_TIENEINTERNET': 'acceso_internet',
        'FAMI_EDUCACIONPADRE': 'nivel_educ_padre',
        'COLE_NOMBRE_ESTABLECIMIENTO': 'nombre_inst',
        'COLE_MCPIO_UBICACION': 'municipio',
        'COLE_DEPTO_UBICACION': 'departamento',
        'COLE_AREA_UBICACION': 'zona',
        'COLE_NATURALEZA': 'naturaleza',
        'PUNT_GLOBAL': 'puntaje_global',
        'PUNT_MATEMATICAS': 'puntaje_matematicas',
        'PUNT_LECTURA_CRITICA': 'puntaje_lectura',
        'PUNT_INGLES': 'puntaje_ingles',
        'PUNT_SOCIALES_CIUDADANAS': 'puntaje_sociales',
        'PUNT_C_NATURALES': 'puntaje_naturales',
        'PERIODO': 'periodo'
    }
    
    # Renombrar solo las columnas que existan en el dataset actual
    cols_to_rename = {k: v for k, v in column_mapping.items() if k in df_clean.columns}
    df_clean.rename(columns=cols_to_rename, inplace=True)
    
    # 2. Eliminación de duplicados
    if 'id_estudiante_icfes' in df_clean.columns:
        duplicados = df_clean.duplicated(subset=['id_estudiante_icfes']).sum()
        df_clean.drop_duplicates(subset=['id_estudiante_icfes'], inplace=True)
        print(f"Duplicados eliminados: {duplicados}")
        
    # 3. Tratamiento de valores nulos
    columnas_numericas = ['puntaje_global', 'puntaje_matematicas', 'puntaje_lectura', 
                          'puntaje_ingles', 'puntaje_sociales', 'puntaje_naturales']
    
    for col in columnas_numericas:
        if col in df_clean.columns:
            # Imputar con la mediana
            df_clean[col].fillna(df_clean[col].median(), inplace=True)
            
    # Imputar categóricas con 'No reportado'
    columnas_categoricas = df_clean.select_dtypes(include=['object']).columns
    for col in columnas_categoricas:
        df_clean[col].fillna('No reportado', inplace=True)
        
    # 4. Normalización de variables categóricas
    if 'acceso_internet' in df_clean.columns:
        df_clean['acceso_internet'] = df_clean['acceso_internet'].map({'Si': True, 'No': False, 'No reportado': None})
        
    if 'genero' in df_clean.columns:
        df_clean['genero'] = df_clean['genero'].str.upper().str.strip()
        
    # 5. Creación de columnas derivadas: Nivel de desempeño global
    if 'puntaje_global' in df_clean.columns:
        condiciones = [
            (df_clean['puntaje_global'] < 200),
            (df_clean['puntaje_global'] >= 200) & (df_clean['puntaje_global'] < 250),
            (df_clean['puntaje_global'] >= 250) & (df_clean['puntaje_global'] < 300),
            (df_clean['puntaje_global'] >= 300)
        ]
        niveles = ['C', 'B', 'A-', 'A']
        df_clean['nivel_desempeno'] = np.select(condiciones, niveles, default='C')
        
    print("Transformación completada.")
    return df_clean

# Ejecutar transformación
df_procesado = transformar_datos(df_raw)

# Guardar un respaldo local de los datos procesados
ruta_procesado = os.path.join(PROCESSED_DATA_DIR, 'dataset_consolidado.csv')
df_procesado.to_csv(ruta_procesado, index=False)
print(f"Datos guardados en {ruta_procesado}")
"""

markdown_l = """
## 3. Carga de Datos a PostgreSQL (Load)
Aquí creamos la conexión a la base de datos PostgreSQL usando SQLAlchemy y cargamos los datos en el esquema estrella (Tablas de dimensiones y hechos).
*Nota: Asegúrate de tener la base de datos creada y actualizar la cadena de conexión (DB_URL).*
"""

code_l = """
# Configuración de conexión a PostgreSQL
# Cambia 'usuario', 'password', 'localhost' y 'nombre_bd' por tus credenciales reales
DB_URL = 'postgresql://postgres:admin@localhost:5432/icfes_db'

try:
    engine = create_engine(DB_URL)
    connection = engine.connect()
    print("Conexión a PostgreSQL exitosa.")
    
    # 1. Cargar Dimensión Institución
    dim_institucion = df_procesado[['nombre_inst', 'municipio', 'departamento', 'zona', 'naturaleza']].drop_duplicates().reset_index(drop=True)
    dim_institucion.index += 1 # Iniciar ID en 1
    dim_institucion.index.name = 'id_institucion'
    dim_institucion.to_sql('dim_institucion', con=engine, if_exists='replace', index=True)
    print(f"Dimensión Institución cargada: {len(dim_institucion)} registros.")

    # 2. Cargar Dimensión Estudiante
    dim_estudiante = df_procesado[['id_estudiante_icfes', 'genero', 'estrato', 'acceso_internet', 'nivel_educ_padre']].drop_duplicates().set_index('id_estudiante_icfes')
    dim_estudiante.to_sql('dim_estudiante', con=engine, if_exists='replace', index=True)
    print(f"Dimensión Estudiante cargada: {len(dim_estudiante)} registros.")
    
    # 3. Cargar Tabla de Hechos
    # Mapeamos los ids de las dimensiones para la tabla de hechos
    hechos_resultados = df_procesado[['id_estudiante_icfes', 'nombre_inst', 'periodo',
                                      'puntaje_global', 'puntaje_matematicas', 'puntaje_lectura', 
                                      'puntaje_ingles', 'puntaje_sociales', 'puntaje_naturales', 
                                      'nivel_desempeno']].copy()
    
    # Unimos con la dimensión institución para obtener el id_institucion
    hechos_resultados = hechos_resultados.merge(
        dim_institucion.reset_index(), 
        on='nombre_inst', 
        how='left'
    )
    
    # Seleccionamos las columnas finales para la tabla de hechos
    cols_hechos = [
        'id_estudiante_icfes', 'id_institucion', 'periodo', 'puntaje_global', 
        'puntaje_matematicas', 'puntaje_lectura', 'puntaje_ingles', 
        'puntaje_sociales', 'puntaje_naturales', 'nivel_desempeno'
    ]
    
    hechos_final = hechos_resultados[cols_hechos]
    hechos_final.index += 1
    hechos_final.index.name = 'id_resultado'
    
    # Cargar a la base de datos (se usa 'append' o 'replace' según se requiera)
    hechos_final.to_sql('hechos_resultados', con=engine, if_exists='replace', index=True)
    print(f"Tabla de Hechos cargada: {len(hechos_final)} registros.")

    connection.close()
    print("Proceso ETL finalizado con éxito.")
    
except Exception as e:
    print(f"Error en la conexión o carga: {e}")
    print("Asegúrate de configurar los parámetros de PostgreSQL en la variable DB_URL.")
"""

nb['cells'] = [
    nbf.v4.new_markdown_cell(markdown_intro),
    nbf.v4.new_code_cell(code_imports),
    nbf.v4.new_markdown_cell(markdown_e),
    nbf.v4.new_code_cell(code_e),
    nbf.v4.new_markdown_cell(markdown_t),
    nbf.v4.new_code_cell(code_t),
    nbf.v4.new_markdown_cell(markdown_l),
    nbf.v4.new_code_cell(code_l)
]

with open('ETL_Saber11.ipynb', 'w', encoding='utf-8') as f:
    nbf.write(nb, f)
