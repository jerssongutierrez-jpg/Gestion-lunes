"""Carga y normalización de datos Saber 11 (misma lógica base que el notebook ETL)."""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_CSV = ROOT / "data" / "processed" / "dataset_consolidado.csv"

MAPEO_COLUMNAS = {
    "ESTU_CONSECUTIVO": "id_estudiante_icfes",
    "ESTU_GENERO": "genero",
    "FAMI_ESTRATOVIVIENDA": "estrato",
    "FAMI_TIENEINTERNET": "acceso_internet",
    "FAMI_EDUCACIONPADRE": "nivel_educ_padre",
    "COLE_NOMBRE_ESTABLECIMIENTO": "nombre_inst",
    "COLE_MCPIO_UBICACION": "municipio",
    "COLE_DEPTO_UBICACION": "departamento",
    "COLE_AREA_UBICACION": "zona",
    "COLE_NATURALEZA": "naturaleza",
    "PUNT_GLOBAL": "puntaje_global",
    "PUNT_MATEMATICAS": "puntaje_matematicas",
    "PUNT_LECTURA_CRITICA": "puntaje_lectura",
    "PUNT_INGLES": "puntaje_ingles",
    "PUNT_SOCIALES_CIUDADANAS": "puntaje_sociales",
    "PUNT_C_NATURALES": "puntaje_naturales",
    "PERIODO": "periodo",
}

USECOLS = list(MAPEO_COLUMNAS.keys())


def _periodo_a_anio(periodo: pd.Series) -> pd.Series:
    s = periodo.astype(str).str.strip()
    anio = pd.to_numeric(s.str[:4], errors="coerce")
    return anio


def cargar_desde_raw() -> pd.DataFrame:
    if not RAW_DIR.is_dir():
        raise FileNotFoundError(f"No existe la carpeta {RAW_DIR}")
    archivos = sorted(f for f in os.listdir(RAW_DIR) if f.endswith(".csv"))
    if not archivos:
        raise FileNotFoundError(f"No hay CSV en {RAW_DIR}")
    dfs = []
    for nombre in archivos:
        ruta = RAW_DIR / nombre
        header = pd.read_csv(ruta, nrows=0, sep=",").columns.tolist()
        take = [c for c in USECOLS if c in header]
        dfs.append(pd.read_csv(ruta, sep=",", usecols=take, low_memory=False))
    df = pd.concat(dfs, ignore_index=True, sort=False)
    df.rename(columns=MAPEO_COLUMNAS, inplace=True)
    return _transformar(df)


def cargar_desde_procesado() -> pd.DataFrame:
    if not PROCESSED_CSV.is_file():
        return pd.DataFrame()
    df = pd.read_csv(PROCESSED_CSV, low_memory=False)
    if "periodo" in df.columns:
        df["anio"] = _periodo_a_anio(df["periodo"])
    return df


def _transformar(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    punt_cols = [
        "puntaje_global",
        "puntaje_matematicas",
        "puntaje_lectura",
        "puntaje_ingles",
        "puntaje_sociales",
        "puntaje_naturales",
    ]
    for c in punt_cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    if "id_estudiante_icfes" in df.columns:
        df.drop_duplicates(subset=["id_estudiante_icfes"], inplace=True)

    for col in punt_cols:
        if col in df.columns:
            med = df[col].median()
            df[col] = df[col].fillna(med)

    obj_cols = df.select_dtypes(include=["object"]).columns
    for col in obj_cols:
        df[col] = df[col].fillna("No reportado")

    if "acceso_internet" in df.columns:
        mapped = df["acceso_internet"].map(
            {"Si": True, "No": False, "S": True, "N": False, "No reportado": None}
        )
        df["acceso_internet"] = mapped.fillna(False).astype(bool)

    if "genero" in df.columns:
        df["genero"] = df["genero"].astype(str).str.upper().str.strip()

    if "puntaje_global" in df.columns:
        pg = df["puntaje_global"]
        conds = [
            pg < 200,
            (pg >= 200) & (pg < 250),
            (pg >= 250) & (pg < 300),
            pg >= 300,
        ]
        df["nivel_desempeno"] = np.select(conds, ["C", "B", "A-", "A"], default="C")

    df["anio"] = _periodo_a_anio(df["periodo"]) if "periodo" in df.columns else np.nan
    # Tipo colegio legible (HU-27)
    if "naturaleza" in df.columns:
        df["tipo_colegio"] = df["naturaleza"].astype(str).str.upper().str.strip()
        df["tipo_colegio"] = df["tipo_colegio"].replace(
            {"OFICIAL": "Público", "NO OFICIAL": "Privado", "NO REPORTADO": "No reportado"}
        )
    return df


def cargar_datos() -> pd.DataFrame:
    """Prioriza CSV procesado; si no existe, lee y normaliza desde data/raw."""
    proc = cargar_desde_procesado()
    if not proc.empty and "puntaje_global" in proc.columns:
        if "anio" not in proc.columns and "periodo" in proc.columns:
            proc["anio"] = _periodo_a_anio(proc["periodo"])
        if "tipo_colegio" not in proc.columns and "naturaleza" in proc.columns:
            proc["tipo_colegio"] = proc["naturaleza"].astype(str).str.upper().str.strip()
            proc["tipo_colegio"] = proc["tipo_colegio"].replace(
                {"OFICIAL": "Público", "NO OFICIAL": "Privado", "NO REPORTADO": "No reportado"}
            )
        return proc
    return cargar_desde_raw()
