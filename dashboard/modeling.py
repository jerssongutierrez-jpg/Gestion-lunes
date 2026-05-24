"""Modelos simples para proyecciones (HU-08, HU-22, HU-23, HU-28)."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import learning_curve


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
    """Regresión lineal año -> promedio global (agregado)."""
    if len(serie) < 2:
        return None, None, None
    X = serie["anio"].values.reshape(-1, 1)
    y = serie["promedio_global"].values
    model = LinearRegression()
    model.fit(X, y)
    y_pred = model.predict(X)
    r2 = r2_score(y, y_pred)
    mae = mean_absolute_error(y, y_pred)
    rmse = float(np.sqrt(mean_squared_error(y, y_pred)))
    return model, {"r2": r2, "mae": mae, "rmse": rmse}, y_pred


def predecir_anio(model: LinearRegression, anio: int) -> float:
    return float(model.predict(np.array([[anio]]))[0])


def serie_institucion(df: pd.DataFrame, nombre_inst: str) -> pd.DataFrame:
    sub = df[df["nombre_inst"].astype(str) == nombre_inst]
    return serie_promedio_nacional_por_anio(sub)


def learning_curve_puntaje_global(
    df: pd.DataFrame, max_samples: int = 60000, random_state: int = 42
):
    """Curva de aprendizaje: regresión lineal sobre dummies de género, zona y estrato (HU-28)."""
    cols = ["genero", "zona", "estrato", "puntaje_global"]
    if any(c not in df.columns for c in cols):
        return None
    d = df[cols].dropna(subset=["puntaje_global"]).copy()
    for c in ["genero", "zona", "estrato"]:
        d[c] = d[c].fillna("NR").astype(str).str.slice(0, 80)
    if len(d) > max_samples:
        d = d.sample(max_samples, random_state=random_state)
    X = pd.get_dummies(d.drop(columns=["puntaje_global"]), drop_first=True)
    # Quitar columnas constantes (evita matriz singular y overflow en ajuste)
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
    return pd.DataFrame(rows).sort_values("varianza", ascending=False)
