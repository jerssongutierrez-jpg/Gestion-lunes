"""Modelos predictivos para el dashboard ICFES Saber 11.

Según CRISP-DM Fase 4 (Documento-proyecto.md §7.4.1):
- Regresión Lineal Múltiple como línea base (tendencia agregada por año).
- Random Forest Regressor como modelo de ensamble (predicción individual).
- Split 80/20 + validación cruzada de 3 pliegues.
- Métricas: R², MAE, RMSE.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import cross_val_score, learning_curve, train_test_split


# ---------------------------------------------------------------------------
# Modelo 1 — Regresión Lineal (línea base, tendencia agregada por año)
# ---------------------------------------------------------------------------

def serie_promedio_nacional_por_anio(df: pd.DataFrame) -> pd.DataFrame:
    g = (
        df.dropna(subset=["anio", "puntaje_global"])
        .groupby("anio", as_index=False)["puntaje_global"]
        .mean()
        .rename(columns={"puntaje_global": "promedio_global"})
        .sort_values("anio")
    )
    return g


def modelo_tendencia_nacional(serie: pd.DataFrame):
    """Regresión lineal: año → promedio global agregado."""
    if len(serie) < 2:
        return None, None, None
    X = serie["anio"].values.reshape(-1, 1)
    y = serie["promedio_global"].values
    model = LinearRegression()
    model.fit(X, y)
    y_pred = model.predict(X)
    metrics = {
        "r2": r2_score(y, y_pred),
        "mae": mean_absolute_error(y, y_pred),
        "rmse": float(np.sqrt(mean_squared_error(y, y_pred))),
    }
    return model, metrics, y_pred


def predecir_anio(model: LinearRegression, anio: int) -> float:
    return float(model.predict(np.array([[anio]]))[0])


def serie_institucion(df: pd.DataFrame, nombre_inst: str) -> pd.DataFrame:
    sub = df[df["nombre_inst"].astype(str) == nombre_inst]
    return serie_promedio_nacional_por_anio(sub)


# ---------------------------------------------------------------------------
# Modelo 2 — Random Forest Regressor (ensamble, predicción individual)
# ---------------------------------------------------------------------------

def modelo_random_forest(
    df: pd.DataFrame,
    max_samples: int = 50_000,
    random_state: int = 42,
):
    """
    Entrena RandomForestRegressor sobre registros individuales de estudiantes.

    Features: genero, zona, estrato, acceso_internet, nivel_educ_padre, anio.
    Target:   puntaje_global.
    Split:    80 % entrenamiento / 20 % prueba.
    CV:       3-fold sobre el conjunto de entrenamiento.
    Solo usa datos 2014+ (ICFES nuevo con puntaje_global válido).
    """
    features = ["genero", "zona", "estrato", "acceso_internet", "nivel_educ_padre", "anio"]
    target = "puntaje_global"

    cols_needed = features + [target]
    if any(c not in df.columns for c in cols_needed):
        return None, None, None

    d = (
        df[df["anio"] >= 2014][cols_needed]
        .dropna(subset=[target])
        .copy()
    )
    if len(d) < 200:
        return None, None, None

    if len(d) > max_samples:
        d = d.sample(max_samples, random_state=random_state)

    for col in ["genero", "zona", "estrato", "nivel_educ_padre"]:
        if col in d.columns:
            d[col] = d[col].astype(str).str.strip()

    X = pd.get_dummies(d[features], drop_first=True)
    X = X.loc[:, X.nunique() > 1]
    y = d[target].values

    # Split 80/20
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=random_state
    )

    rf = RandomForestRegressor(n_estimators=100, random_state=random_state, n_jobs=-1)
    rf.fit(X_train, y_train)

    y_pred = rf.predict(X_test)
    cv_r2 = cross_val_score(rf, X_train, y_train, cv=3, scoring="r2")

    metrics = {
        "r2": r2_score(y_test, y_pred),
        "mae": mean_absolute_error(y_test, y_pred),
        "rmse": float(np.sqrt(mean_squared_error(y_test, y_pred))),
        "cv_r2_mean": float(cv_r2.mean()),
        "cv_r2_std": float(cv_r2.std()),
        "n_train": len(X_train),
        "n_test": len(X_test),
    }
    return rf, metrics, list(X.columns)


# ---------------------------------------------------------------------------
# Curva de aprendizaje (HU-28) — Ridge sobre variables socioeconómicas
# ---------------------------------------------------------------------------

def learning_curve_puntaje_global(
    df: pd.DataFrame, max_samples: int = 60_000, random_state: int = 42
):
    """Curva de aprendizaje: Ridge sobre genero, zona y estrato (HU-28)."""
    cols = ["genero", "zona", "estrato", "puntaje_global"]
    if any(c not in df.columns for c in cols):
        return None
    d = df[cols].dropna(subset=["puntaje_global"]).copy()
    for c in ["genero", "zona", "estrato"]:
        d[c] = d[c].fillna("NR").astype(str).str.slice(0, 80)
    if len(d) > max_samples:
        d = d.sample(max_samples, random_state=random_state)
    X = pd.get_dummies(d.drop(columns=["puntaje_global"]), drop_first=True)
    X = X.loc[:, (X.nunique() > 1)]
    y = d["puntaje_global"].values
    if X.shape[1] == 0:
        return None
    reg = Ridge(alpha=5.0)
    train_sizes, train_scores, val_scores = learning_curve(
        reg,
        X,
        y,
        train_sizes=np.linspace(0.15, 1.0, 5),
        cv=3,
        scoring="neg_mean_absolute_error",
        shuffle=True,
        random_state=random_state,
        n_jobs=1,
    )
    return train_sizes, -train_scores.mean(axis=1), -val_scores.mean(axis=1)


# ---------------------------------------------------------------------------
# Análisis de varianza entre instituciones por área (HU-20)
# ---------------------------------------------------------------------------

def varianza_entre_instituciones_por_area(df: pd.DataFrame) -> pd.DataFrame:
    """Varianza entre colegios del promedio por área (HU-20)."""
    areas = {
        "Matemáticas": "puntaje_matematicas",
        "Lectura crítica": "puntaje_lectura",
        "Inglés": "puntaje_ingles",
        "Sociales": "puntaje_sociales",
        "Ciencias": "puntaje_naturales",
        "Global": "puntaje_global",
    }
    rows = []
    for label, col in areas.items():
        if col not in df.columns or "nombre_inst" not in df.columns:
            continue
        inst_mean = df.groupby("nombre_inst", as_index=False)[col].mean()
        rows.append({"area": label, "varianza": inst_mean[col].var(skipna=True)})
    if not rows:
        return pd.DataFrame(columns=["area", "varianza"])
    return pd.DataFrame(rows).sort_values("varianza", ascending=False)
