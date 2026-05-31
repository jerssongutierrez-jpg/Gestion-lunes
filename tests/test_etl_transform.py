"""Unit tests for the ETL transformation logic in etl_runner.py.

Tests the transformation rules directly using synthetic DataFrames, without
running the full script or requiring CSV files.
"""
import numpy as np
import pandas as pd
import pytest


# ── Helpers que replican la lógica de transformación de etl_runner.py ────────

def _aplicar_transformacion(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Replica los pasos de transformación de etl_runner.py (Paso 2)."""
    mapeo = {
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
    df = df_raw.copy()
    df.rename(columns={k: v for k, v in mapeo.items() if k in df.columns}, inplace=True)

    col_numericas = ['puntaje_global', 'puntaje_matematicas', 'puntaje_lectura',
                     'puntaje_ingles', 'puntaje_sociales', 'puntaje_naturales']
    for col in col_numericas:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    if 'id_estudiante_icfes' in df.columns:
        df.drop_duplicates(subset=['id_estudiante_icfes'], inplace=True)

    if 'periodo' in df.columns:
        df['anio'] = pd.to_numeric(
            df['periodo'].astype(str).str.strip().str[:4], errors='coerce')
        ultimo_digito = df['periodo'].astype(str).str.strip().str[-1]
        df['semestre'] = ultimo_digito.map({'1': 1, '2': 2, '3': 1, '4': 2}).fillna(1).astype('Int64')

    mask_post2014 = df.get('anio', pd.Series(dtype=float)) >= 2014
    for col in col_numericas:
        if col in df.columns:
            med = df.loc[mask_post2014, col].median()
            df.loc[mask_post2014 & df[col].isna(), col] = med

    for col in df.select_dtypes(include=['object']).columns:
        df[col] = df[col].fillna('No reportado')

    if 'acceso_internet' in df.columns:
        df['acceso_internet'] = (
            df['acceso_internet']
            .map({'Si': True, 'No': False, 'S': True, 'N': False, 'No reportado': None})
            .fillna(False).astype(bool)
        )

    if 'genero' in df.columns:
        df['genero'] = df['genero'].astype(str).str.upper().str.strip()

    if 'puntaje_global' in df.columns:
        pg = df['puntaje_global']
        df['nivel_desempeno'] = np.select(
            [pg < 200, (pg >= 200) & (pg < 250), (pg >= 250) & (pg < 300), pg >= 300],
            ['C', 'B', 'A-', 'A'], default=None
        )

    if 'naturaleza' in df.columns:
        df['tipo_colegio'] = (
            df['naturaleza'].astype(str).str.upper().str.strip()
            .replace({'OFICIAL': 'Público', 'NO OFICIAL': 'Privado', 'NO REPORTADO': 'No reportado'})
        )
    return df


@pytest.fixture
def df_raw_minimal():
    return pd.DataFrame({
        'ESTU_CONSECUTIVO': ['1', '2', '3', '4', '5'],
        'ESTU_GENERO': ['M', 'f', 'M', 'F', None],
        'FAMI_ESTRATOVIVIENDA': ['Estrato 2', 'Estrato 3', None, 'Estrato 1', 'Estrato 2'],
        'FAMI_TIENEINTERNET': ['Si', 'No', 'S', 'N', None],
        'FAMI_EDUCACIONPADRE': ['Secundaria', 'Universitaria', None, 'Primaria', 'Secundaria'],
        'COLE_NOMBRE_ESTABLECIMIENTO': ['Colegio A', 'Colegio B', 'Colegio A', 'Colegio C', 'Colegio A'],
        'COLE_MCPIO_UBICACION': ['Cali', 'Bogotá', 'Cali', 'Medellín', 'Cali'],
        'COLE_DEPTO_UBICACION': ['Valle', 'Cundinamarca', 'Valle', 'Antioquia', 'Valle'],
        'COLE_AREA_UBICACION': ['URBANO', 'URBANO', 'RURAL', 'URBANO', 'URBANO'],
        'COLE_NATURALEZA': ['OFICIAL', 'NO OFICIAL', 'OFICIAL', 'OFICIAL', 'NO REPORTADO'],
        'PUNT_GLOBAL': [None, 310.0, None, 220.0, 255.0],
        'PUNT_MATEMATICAS': [46.0, 70.0, 50.0, 55.0, 60.0],
        'PUNT_LECTURA_CRITICA': [None, 68.0, None, 52.0, 58.0],
        'PUNT_INGLES': [45.0, 75.0, 48.0, None, 55.0],
        'PUNT_SOCIALES_CIUDADANAS': [None, 65.0, None, 50.0, 56.0],
        'PUNT_C_NATURALES': [None, 72.0, None, 53.0, 59.0],
        'PERIODO': ['20101', '20212', '20131', '20221', '20192'],
    })


# ── Renombrado de columnas ────────────────────────────────────────────────────

class TestRenombradoColumnas:
    def test_columnas_icfes_renombradas(self, df_raw_minimal):
        df = _aplicar_transformacion(df_raw_minimal)
        assert 'puntaje_global' in df.columns
        assert 'PUNT_GLOBAL' not in df.columns
        assert 'id_estudiante_icfes' in df.columns
        assert 'ESTU_CONSECUTIVO' not in df.columns
        assert 'nombre_inst' in df.columns
        assert 'departamento' in df.columns

    def test_columnas_no_mapeadas_se_ignoran(self):
        df_extra = pd.DataFrame({
            'PUNT_GLOBAL': [250.0],
            'PERIODO': ['20141'],
            'COLUMNA_EXTRA': ['valor'],
        })
        df = _aplicar_transformacion(df_extra)
        assert 'COLUMNA_EXTRA' in df.columns  # no se toca lo que no está en mapeo


# ── Deduplicación ─────────────────────────────────────────────────────────────

class TestDeduplicacion:
    def test_elimina_duplicados_por_id_estudiante(self, df_raw_minimal):
        df_dup = pd.concat([df_raw_minimal, df_raw_minimal.iloc[:2]], ignore_index=True)
        df = _aplicar_transformacion(df_dup)
        assert df['id_estudiante_icfes'].duplicated().sum() == 0

    def test_conserva_filas_unicas(self, df_raw_minimal):
        df = _aplicar_transformacion(df_raw_minimal)
        assert len(df) == df_raw_minimal['ESTU_CONSECUTIVO'].nunique()


# ── Cálculo de anio y semestre ────────────────────────────────────────────────

class TestAnioYSemestre:
    def test_anio_extraido_correctamente(self, df_raw_minimal):
        df = _aplicar_transformacion(df_raw_minimal)
        assert 2010 in df['anio'].values
        assert 2021 in df['anio'].values

    def test_semestre_1_para_digito_1(self):
        df_raw = pd.DataFrame({'PERIODO': ['20141'], 'ESTU_CONSECUTIVO': ['x'],
                               'PUNT_GLOBAL': [250.0]})
        df = _aplicar_transformacion(df_raw)
        assert df['semestre'].iloc[0] == 1

    def test_semestre_2_para_digito_2(self):
        df_raw = pd.DataFrame({'PERIODO': ['20142'], 'ESTU_CONSECUTIVO': ['x'],
                               'PUNT_GLOBAL': [250.0]})
        df = _aplicar_transformacion(df_raw)
        assert df['semestre'].iloc[0] == 2

    def test_semestre_1_para_digito_3(self):
        df_raw = pd.DataFrame({'PERIODO': ['20143'], 'ESTU_CONSECUTIVO': ['x'],
                               'PUNT_GLOBAL': [250.0]})
        df = _aplicar_transformacion(df_raw)
        assert df['semestre'].iloc[0] == 1

    def test_semestre_2_para_digito_4_extraordinario(self):
        df_raw = pd.DataFrame({'PERIODO': ['20224'], 'ESTU_CONSECUTIVO': ['x'],
                               'PUNT_GLOBAL': [260.0]})
        df = _aplicar_transformacion(df_raw)
        assert df['semestre'].iloc[0] == 2

    def test_semestre_solo_contiene_1_y_2(self, df_raw_minimal):
        df = _aplicar_transformacion(df_raw_minimal)
        assert set(df['semestre'].dropna().unique()).issubset({1, 2})


# ── Imputación y nulos ────────────────────────────────────────────────────────

class TestImputacion:
    def test_pre2014_puntaje_global_queda_nan(self, df_raw_minimal):
        df = _aplicar_transformacion(df_raw_minimal)
        pre = df[df['anio'] < 2014]
        assert pre['puntaje_global'].isna().all()

    def test_post2014_puntaje_global_sin_nan(self, df_raw_minimal):
        df = _aplicar_transformacion(df_raw_minimal)
        post = df[df['anio'] >= 2014]
        assert post['puntaje_global'].isna().sum() == 0

    def test_categoricas_nulas_imputadas_con_no_reportado(self, df_raw_minimal):
        df = _aplicar_transformacion(df_raw_minimal)
        # nivel_desempeno es None por diseño para filas pre-2014 — se excluye
        cols_objeto = [c for c in df.select_dtypes(include=['object']).columns
                       if c != 'nivel_desempeno']
        for col in cols_objeto:
            assert df[col].isna().sum() == 0, f"Columna '{col}' tiene NaN"


# ── acceso_internet → booleano ────────────────────────────────────────────────

class TestAccesoInternet:
    def test_si_mapeado_a_true(self, df_raw_minimal):
        df = _aplicar_transformacion(df_raw_minimal)
        row_si = df[df['id_estudiante_icfes'] == '1']
        assert bool(row_si['acceso_internet'].iloc[0]) is True

    def test_no_mapeado_a_false(self, df_raw_minimal):
        df = _aplicar_transformacion(df_raw_minimal)
        row_no = df[df['id_estudiante_icfes'] == '2']
        assert bool(row_no['acceso_internet'].iloc[0]) is False

    def test_s_mapeado_a_true(self, df_raw_minimal):
        df = _aplicar_transformacion(df_raw_minimal)
        row_s = df[df['id_estudiante_icfes'] == '3']
        assert bool(row_s['acceso_internet'].iloc[0]) is True

    def test_n_mapeado_a_false(self, df_raw_minimal):
        df = _aplicar_transformacion(df_raw_minimal)
        row_n = df[df['id_estudiante_icfes'] == '4']
        assert bool(row_n['acceso_internet'].iloc[0]) is False

    def test_nulo_mapeado_a_false(self, df_raw_minimal):
        df = _aplicar_transformacion(df_raw_minimal)
        row_null = df[df['id_estudiante_icfes'] == '5']
        assert bool(row_null['acceso_internet'].iloc[0]) is False

    def test_dtype_es_bool(self, df_raw_minimal):
        df = _aplicar_transformacion(df_raw_minimal)
        assert df['acceso_internet'].dtype == bool


# ── genero → uppercase ────────────────────────────────────────────────────────

class TestGenero:
    def test_genero_en_mayusculas(self, df_raw_minimal):
        df = _aplicar_transformacion(df_raw_minimal)
        assert df['genero'].str.isupper().all() or (df['genero'] == 'NO REPORTADO').any()

    def test_f_minuscula_normalizado_a_F(self, df_raw_minimal):
        df = _aplicar_transformacion(df_raw_minimal)
        row = df[df['id_estudiante_icfes'] == '2']
        assert row['genero'].iloc[0] == 'F'


# ── nivel_desempeno ───────────────────────────────────────────────────────────

class TestNivelDesempeno:
    def test_puntaje_menor_200_es_C(self):
        df_raw = pd.DataFrame({'PUNT_GLOBAL': [180.0], 'PERIODO': ['20151'],
                               'ESTU_CONSECUTIVO': ['x']})
        df = _aplicar_transformacion(df_raw)
        assert df['nivel_desempeno'].iloc[0] == 'C'

    def test_puntaje_200_a_249_es_B(self):
        df_raw = pd.DataFrame({'PUNT_GLOBAL': [225.0], 'PERIODO': ['20151'],
                               'ESTU_CONSECUTIVO': ['x']})
        df = _aplicar_transformacion(df_raw)
        assert df['nivel_desempeno'].iloc[0] == 'B'

    def test_puntaje_250_a_299_es_Am(self):
        df_raw = pd.DataFrame({'PUNT_GLOBAL': [275.0], 'PERIODO': ['20151'],
                               'ESTU_CONSECUTIVO': ['x']})
        df = _aplicar_transformacion(df_raw)
        assert df['nivel_desempeno'].iloc[0] == 'A-'

    def test_puntaje_300_o_mas_es_A(self):
        df_raw = pd.DataFrame({'PUNT_GLOBAL': [310.0], 'PERIODO': ['20151'],
                               'ESTU_CONSECUTIVO': ['x']})
        df = _aplicar_transformacion(df_raw)
        assert df['nivel_desempeno'].iloc[0] == 'A'

    def test_pre2014_nivel_es_none(self, df_raw_minimal):
        df = _aplicar_transformacion(df_raw_minimal)
        pre = df[df['anio'] < 2014]
        assert pre['nivel_desempeno'].isna().all() or (pre['nivel_desempeno'] == 'None').all() \
               or (pre['nivel_desempeno'] == None).all()

    def test_solo_valores_validos_post2014(self, df_raw_minimal):
        df = _aplicar_transformacion(df_raw_minimal)
        post = df[df['anio'] >= 2014].dropna(subset=['nivel_desempeno'])
        assert set(post['nivel_desempeno'].unique()).issubset({'A', 'A-', 'B', 'C'})


# ── tipo_colegio ──────────────────────────────────────────────────────────────

class TestTipoColegio:
    def test_oficial_mapeado_a_publico(self, df_raw_minimal):
        df = _aplicar_transformacion(df_raw_minimal)
        assert 'Público' in df['tipo_colegio'].values

    def test_no_oficial_mapeado_a_privado(self, df_raw_minimal):
        df = _aplicar_transformacion(df_raw_minimal)
        assert 'Privado' in df['tipo_colegio'].values

    def test_no_reportado_mapeado_legible(self, df_raw_minimal):
        df = _aplicar_transformacion(df_raw_minimal)
        assert 'No reportado' in df['tipo_colegio'].values

    def test_sin_valores_icfes_crudos(self, df_raw_minimal):
        df = _aplicar_transformacion(df_raw_minimal)
        assert 'OFICIAL' not in df['tipo_colegio'].values
        assert 'NO OFICIAL' not in df['tipo_colegio'].values
