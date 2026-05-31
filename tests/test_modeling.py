"""Unit tests for backend/modeling.py.

Uses synthetic DataFrames — no Parquet required. Covers all 6 functions:
  serie_promedio_nacional_por_anio, modelo_tendencia_nacional, predecir_anio,
  modelo_random_forest, learning_curve_puntaje_global,
  varianza_entre_instituciones_por_area.
"""
import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LinearRegression

from backend.modeling import (
    learning_curve_puntaje_global,
    modelo_random_forest,
    modelo_tendencia_nacional,
    predecir_anio,
    serie_institucion,
    serie_promedio_nacional_por_anio,
    varianza_entre_instituciones_por_area,
)


# ── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture
def df_serie():
    """DataFrame mínimo con puntaje_global por año (2014-2022)."""
    rng = np.random.default_rng(42)
    años = list(range(2014, 2023))
    n_por_anio = 200
    return pd.DataFrame({
        "anio": np.repeat(años, n_por_anio),
        "puntaje_global": rng.normal(250, 20, len(años) * n_por_anio),
    })


@pytest.fixture
def df_rf():
    """DataFrame con todas las features del Random Forest (500 filas post-2014)."""
    rng = np.random.default_rng(42)
    n = 500
    return pd.DataFrame({
        "anio": rng.integers(2014, 2023, n),
        "genero": rng.choice(["M", "F"], n),
        "zona": rng.choice(["URBANO", "RURAL"], n),
        "estrato": rng.choice(["Estrato 1", "Estrato 2", "Estrato 3"], n),
        "acceso_internet": rng.choice([True, False], n),
        "nivel_educ_padre": rng.choice(["Primaria", "Secundaria", "Universitaria"], n),
        "puntaje_global": rng.normal(250, 25, n),
    })


@pytest.fixture
def df_varianza():
    """DataFrame con puntajes por área e institución."""
    rng = np.random.default_rng(42)
    n = 300
    return pd.DataFrame({
        "nombre_inst": rng.choice(["Colegio A", "Colegio B", "Colegio C"], n),
        "puntaje_global": rng.normal(250, 25, n),
        "puntaje_matematicas": rng.normal(52, 8, n),
        "puntaje_lectura": rng.normal(54, 7, n),
        "puntaje_ingles": rng.normal(50, 10, n),
        "puntaje_sociales": rng.normal(53, 7, n),
        "puntaje_naturales": rng.normal(51, 8, n),
    })


# ── serie_promedio_nacional_por_anio ─────────────────────────────────────────

class TestSeriePromedioNacionalPorAnio:
    def test_retorna_una_fila_por_anio(self, df_serie):
        result = serie_promedio_nacional_por_anio(df_serie)
        assert len(result) == df_serie["anio"].nunique()

    def test_columnas_correctas(self, df_serie):
        result = serie_promedio_nacional_por_anio(df_serie)
        assert "anio" in result.columns
        assert "promedio_global" in result.columns

    def test_ordenado_por_anio(self, df_serie):
        result = serie_promedio_nacional_por_anio(df_serie)
        assert list(result["anio"]) == sorted(result["anio"].tolist())

    def test_ignora_nulos_en_puntaje(self):
        df = pd.DataFrame({
            "anio": [2015, 2015, 2016],
            "puntaje_global": [250.0, np.nan, 260.0],
        })
        result = serie_promedio_nacional_por_anio(df)
        assert len(result) == 2
        assert result.loc[result["anio"] == 2015, "promedio_global"].iloc[0] == pytest.approx(250.0)

    def test_ignora_nulos_en_anio(self):
        df = pd.DataFrame({
            "anio": [2015.0, np.nan, 2016.0],
            "puntaje_global": [250.0, 260.0, 270.0],
        })
        result = serie_promedio_nacional_por_anio(df)
        assert len(result) == 2

    def test_dataframe_vacio_retorna_vacio(self):
        df = pd.DataFrame({"anio": [], "puntaje_global": []})
        result = serie_promedio_nacional_por_anio(df)
        assert len(result) == 0


# ── modelo_tendencia_nacional ─────────────────────────────────────────────────

class TestModeloTendenciaNacional:
    def test_retorna_tres_valores(self, df_serie):
        serie = serie_promedio_nacional_por_anio(df_serie)
        result = modelo_tendencia_nacional(serie)
        assert len(result) == 3

    def test_modelo_es_linearregression(self, df_serie):
        serie = serie_promedio_nacional_por_anio(df_serie)
        model, _, _ = modelo_tendencia_nacional(serie)
        assert isinstance(model, LinearRegression)

    def test_metricas_tienen_r2_mae_rmse(self, df_serie):
        serie = serie_promedio_nacional_por_anio(df_serie)
        _, metrics, _ = modelo_tendencia_nacional(serie)
        assert set(metrics.keys()) == {"r2", "mae", "rmse"}

    def test_r2_entre_0_y_1(self, df_serie):
        serie = serie_promedio_nacional_por_anio(df_serie)
        _, metrics, _ = modelo_tendencia_nacional(serie)
        assert 0.0 <= metrics["r2"] <= 1.0

    def test_y_pred_misma_longitud_que_serie(self, df_serie):
        serie = serie_promedio_nacional_por_anio(df_serie)
        _, _, y_pred = modelo_tendencia_nacional(serie)
        assert len(y_pred) == len(serie)

    def test_retorna_none_con_menos_de_2_puntos(self):
        serie = pd.DataFrame({"anio": [2014], "promedio_global": [250.0]})
        model, metrics, y_pred = modelo_tendencia_nacional(serie)
        assert model is None
        assert metrics is None
        assert y_pred is None

    def test_retorna_none_con_serie_vacia(self):
        serie = pd.DataFrame({"anio": [], "promedio_global": []})
        model, metrics, y_pred = modelo_tendencia_nacional(serie)
        assert model is None

    def test_rmse_es_no_negativo(self, df_serie):
        serie = serie_promedio_nacional_por_anio(df_serie)
        _, metrics, _ = modelo_tendencia_nacional(serie)
        assert metrics["rmse"] >= 0.0


# ── predecir_anio ─────────────────────────────────────────────────────────────

class TestPredecirAnio:
    def test_retorna_float(self, df_serie):
        serie = serie_promedio_nacional_por_anio(df_serie)
        model, _, _ = modelo_tendencia_nacional(serie)
        pred = predecir_anio(model, 2026)
        assert isinstance(pred, float)

    def test_prediccion_en_rango_razonable(self, df_serie):
        serie = serie_promedio_nacional_por_anio(df_serie)
        model, _, _ = modelo_tendencia_nacional(serie)
        pred = predecir_anio(model, 2026)
        assert 100.0 < pred < 500.0

    def test_prediccion_2026_mayor_que_2014(self, df_serie):
        """Serie creciente → predicción futura debe ser mayor."""
        serie = pd.DataFrame({
            "anio": [2014, 2016, 2018, 2020, 2022],
            "promedio_global": [240.0, 245.0, 250.0, 255.0, 260.0],
        })
        model, _, _ = modelo_tendencia_nacional(serie)
        assert predecir_anio(model, 2026) > predecir_anio(model, 2014)


# ── modelo_random_forest ──────────────────────────────────────────────────────

class TestModeloRandomForest:
    def test_retorna_tres_elementos(self, df_rf):
        result = modelo_random_forest(df_rf, max_samples=400)
        assert len(result) == 3

    def test_metricas_completas(self, df_rf):
        _, metrics, _ = modelo_random_forest(df_rf, max_samples=400)
        assert metrics is not None
        esperadas = {"r2", "mae", "rmse", "cv_r2_mean", "cv_r2_std", "n_train", "n_test"}
        assert esperadas.issubset(set(metrics.keys()))

    def test_r2_entre_menos1_y_1(self, df_rf):
        _, metrics, _ = modelo_random_forest(df_rf, max_samples=400)
        assert -1.0 <= metrics["r2"] <= 1.0

    def test_rmse_no_negativo(self, df_rf):
        _, metrics, _ = modelo_random_forest(df_rf, max_samples=400)
        assert metrics["rmse"] >= 0.0

    def test_n_train_mas_n_test_igual_total(self, df_rf):
        _, metrics, _ = modelo_random_forest(df_rf, max_samples=400)
        assert metrics["n_train"] + metrics["n_test"] == pytest.approx(
            min(400, len(df_rf[df_rf["anio"] >= 2014])), abs=5
        )

    def test_feature_names_es_lista_no_vacia(self, df_rf):
        _, _, feature_names = modelo_random_forest(df_rf, max_samples=400)
        assert isinstance(feature_names, list)
        assert len(feature_names) > 0

    def test_feature_names_coincide_con_feature_importances(self, df_rf):
        rf, _, feature_names = modelo_random_forest(df_rf, max_samples=400)
        assert len(feature_names) == len(rf.feature_importances_)

    def test_importancias_suman_aprox_1(self, df_rf):
        rf, _, _ = modelo_random_forest(df_rf, max_samples=400)
        assert sum(rf.feature_importances_) == pytest.approx(1.0, abs=1e-6)

    def test_retorna_none_con_menos_de_200_filas(self):
        df_poco = pd.DataFrame({
            "anio": [2015] * 50,
            "genero": ["M"] * 50,
            "zona": ["URBANO"] * 50,
            "estrato": ["Estrato 1"] * 50,
            "acceso_internet": [True] * 50,
            "nivel_educ_padre": ["Secundaria"] * 50,
            "puntaje_global": np.random.normal(250, 20, 50),
        })
        rf, metrics, feature_names = modelo_random_forest(df_poco)
        assert rf is None
        assert metrics is None

    def test_retorna_none_con_columna_faltante(self, df_rf):
        df_sin_zona = df_rf.drop(columns=["zona"])
        rf, metrics, feature_names = modelo_random_forest(df_sin_zona)
        assert rf is None

    def test_ignora_filas_pre2014(self):
        rng = np.random.default_rng(0)
        n = 400
        df = pd.DataFrame({
            "anio": [2010] * 200 + [2018] * 200,
            "genero": rng.choice(["M", "F"], n),
            "zona": rng.choice(["URBANO", "RURAL"], n),
            "estrato": rng.choice(["Estrato 1", "Estrato 2"], n),
            "acceso_internet": rng.choice([True, False], n),
            "nivel_educ_padre": rng.choice(["Primaria", "Secundaria"], n),
            "puntaje_global": rng.normal(250, 20, n),
        })
        # Pre-2014 tiene NaN en puntaje_global (comportamiento del dataset real)
        df.loc[df["anio"] < 2014, "puntaje_global"] = np.nan
        rf, metrics, _ = modelo_random_forest(df)
        # Solo 200 filas post-2014 → puede entrenar
        assert rf is not None
        assert metrics["n_train"] + metrics["n_test"] <= 200


# ── learning_curve_puntaje_global ─────────────────────────────────────────────

class TestLearningCurvePuntajeGlobal:
    def test_retorna_tres_arrays(self, df_rf):
        result = learning_curve_puntaje_global(df_rf, max_samples=400)
        assert result is not None
        train_sizes, train_errors, val_errors = result
        assert len(train_sizes) == len(train_errors) == len(val_errors)

    def test_train_sizes_crecientes(self, df_rf):
        train_sizes, _, _ = learning_curve_puntaje_global(df_rf, max_samples=400)
        assert list(train_sizes) == sorted(train_sizes.tolist())

    def test_errores_son_positivos(self, df_rf):
        _, train_errors, val_errors = learning_curve_puntaje_global(df_rf, max_samples=400)
        assert all(e >= 0 for e in train_errors)
        assert all(e >= 0 for e in val_errors)

    def test_retorna_none_con_columna_faltante(self, df_rf):
        df_sin = df_rf.drop(columns=["genero"])
        result = learning_curve_puntaje_global(df_sin)
        assert result is None

    def test_retorna_5_puntos(self, df_rf):
        train_sizes, _, _ = learning_curve_puntaje_global(df_rf, max_samples=400)
        assert len(train_sizes) == 5


# ── varianza_entre_instituciones_por_area ─────────────────────────────────────

class TestVarianzaEntreInstitucionesPorArea:
    def test_retorna_dataframe(self, df_varianza):
        result = varianza_entre_instituciones_por_area(df_varianza)
        assert isinstance(result, pd.DataFrame)

    def test_columnas_area_y_varianza(self, df_varianza):
        result = varianza_entre_instituciones_por_area(df_varianza)
        assert "area" in result.columns
        assert "varianza" in result.columns

    def test_tiene_6_areas(self, df_varianza):
        result = varianza_entre_instituciones_por_area(df_varianza)
        assert len(result) == 6

    def test_varianzas_no_negativas(self, df_varianza):
        result = varianza_entre_instituciones_por_area(df_varianza)
        assert (result["varianza"] >= 0).all()

    def test_ordenado_descendente_por_varianza(self, df_varianza):
        result = varianza_entre_instituciones_por_area(df_varianza)
        assert list(result["varianza"]) == sorted(result["varianza"].tolist(), reverse=True)

    def test_sin_nombre_inst_devuelve_vacio(self):
        df = pd.DataFrame({
            "puntaje_global": [250.0, 260.0],
            "puntaje_matematicas": [52.0, 55.0],
        })
        result = varianza_entre_instituciones_por_area(df)
        assert len(result) == 0

    def test_una_sola_institucion_varianza_es_nan(self):
        df = pd.DataFrame({
            "nombre_inst": ["Colegio A"] * 10,
            "puntaje_global": np.random.normal(250, 5, 10),
            "puntaje_matematicas": np.random.normal(52, 3, 10),
            "puntaje_lectura": np.random.normal(54, 3, 10),
            "puntaje_ingles": np.random.normal(50, 4, 10),
            "puntaje_sociales": np.random.normal(53, 3, 10),
            "puntaje_naturales": np.random.normal(51, 3, 10),
        })
        result = varianza_entre_instituciones_por_area(df)
        # Varianza de una sola observación por área es NaN (pandas comportamiento)
        assert result["varianza"].isna().all() or (result["varianza"] == 0).all()


# ── serie_institucion ─────────────────────────────────────────────────────────

class TestSerieInstitucion:
    def test_filtra_por_nombre(self, df_serie):
        df = df_serie.copy()
        df["nombre_inst"] = "Colegio A"
        df.loc[:100, "nombre_inst"] = "Colegio B"
        result = serie_institucion(df, "Colegio A")
        assert len(result) > 0
        assert len(result) <= df_serie["anio"].nunique()

    def test_nombre_inexistente_retorna_vacio(self, df_serie):
        df = df_serie.copy()
        df["nombre_inst"] = "Colegio A"
        result = serie_institucion(df, "No existe")
        assert len(result) == 0
