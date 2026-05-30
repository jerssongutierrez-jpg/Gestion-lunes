from fastapi import APIRouter, Depends
import numpy as np
from backend.db import get_conn, PARQUET
from backend.deps import FilterParams
from backend.modeling import (
    serie_promedio_nacional_por_anio,
    modelo_tendencia_nacional,
    predecir_anio,
    modelo_random_forest,
)

router = APIRouter()


@router.get("/modelo/proyeccion")
def modelo_proyeccion(f: FilterParams = Depends()):
    where = f.to_where()
    conn = get_conn()
    df = conn.execute(f"""
        SELECT anio, puntaje_global
        FROM '{PARQUET}'
        WHERE {where} AND anio >= 2014 AND puntaje_global IS NOT NULL
    """).df()

    serie = serie_promedio_nacional_por_anio(df)
    model, metrics, y_pred = modelo_tendencia_nacional(serie)

    if model is None:
        return {"error": "Datos insuficientes para proyección"}

    residuals = serie["promedio_global"].values - y_pred
    std_residual = float(np.std(residuals))

    historico = [
        {"anio": int(r["anio"]), "promedio": round(r["promedio_global"], 2)}
        for _, r in serie.iterrows()
    ]
    ajuste = [
        {"anio": int(serie.iloc[i]["anio"]), "ajuste": round(float(y_pred[i]), 2)}
        for i in range(len(y_pred))
    ]

    anios_futuros = [2023, 2024, 2025, 2026]
    proyeccion = [
        {
            "anio": a,
            "pred": round(predecir_anio(model, a), 2),
            "band_low": round(predecir_anio(model, a) - std_residual, 2),
            "band_high": round(predecir_anio(model, a) + std_residual, 2),
        }
        for a in anios_futuros
    ]

    return {
        "historico": historico,
        "ajuste": ajuste,
        "proyeccion": proyeccion,
        "metricas": {k: round(v, 4) for k, v in metrics.items()},
        "pred_2026": proyeccion[-1]["pred"],
    }


@router.post("/modelo/random-forest")
def modelo_random_forest_endpoint(f: FilterParams = Depends()):
    where = f.to_where()
    conn = get_conn()
    df = conn.execute(f"""
        SELECT genero, zona, estrato, acceso_internet, nivel_educ_padre, anio, puntaje_global
        FROM '{PARQUET}'
        WHERE {where} AND anio >= 2014 AND puntaje_global IS NOT NULL
        LIMIT 50000
    """).df()

    rf, metrics = modelo_random_forest(df, max_samples=50000)
    if rf is None:
        return {"error": "Datos insuficientes para entrenar el modelo"}

    import pandas as pd
    features = ["genero", "zona", "estrato", "acceso_internet", "nivel_educ_padre", "anio"]
    X_dummy = pd.get_dummies(df[features], drop_first=True)
    X_dummy = X_dummy.loc[:, X_dummy.nunique() > 1]

    feature_importance = sorted(
        [
            {"feature": feat, "importance": round(float(imp), 4)}
            for feat, imp in zip(X_dummy.columns, rf.feature_importances_)
        ],
        key=lambda x: x["importance"],
        reverse=True,
    )

    return {
        "metricas": {k: round(v, 4) for k, v in metrics.items()},
        "feature_importance": feature_importance,
    }
