"""
Dashboard analítico Saber 11 — cubre historias de usuario HU-01 a HU-30 (vista integrada).
Ejecutar desde la raíz del proyecto:
    streamlit run dashboard/app.py
"""
from __future__ import annotations

import logging
import sys
import warnings
from io import BytesIO
from pathlib import Path

# Silenciar avisos amarillos de Streamlit (deprecación de kwargs Plotly y similares).
logging.getLogger("streamlit").setLevel(logging.ERROR)
logging.getLogger("streamlit.runtime").setLevel(logging.ERROR)
logging.getLogger("streamlit.runtime.scriptrunner_utils.script_run_context").setLevel(logging.ERROR)
warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=DeprecationWarning)

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.data_loader import cargar_datos
from dashboard import modeling

st.set_page_config(
    page_title="Saber 11 · Panel analítico",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
    .block-container { padding-top: 1.2rem; }
    div[data-testid="stMetricValue"] { font-size: 1.6rem; }
    .hu-tag { font-size: 0.75rem; color: #64748b; }
</style>
""",
    unsafe_allow_html=True,
)

# Opciones de Plotly solo vía `config` (Plotly 6 + Streamlit; evita avisos amarillos por kwargs)
_PLOTLY_CONFIG: dict = {"displayModeBar": True, "displaylogo": False}


def show_plotly(fig) -> None:
    st.plotly_chart(fig, config=_PLOTLY_CONFIG, width="stretch")


# Excel admite hasta 1 048 576 filas por hoja; dejamos margen para la cabecera.
EXCEL_MAX_ROWS = 1_048_500


def build_excel_bytes(dff: pd.DataFrame) -> tuple[bytes, str | None]:
    """Genera XLSX con datos + resumen + agregado por año.

    Devuelve los bytes y un mensaje de aviso si hubo que truncar (None si no).
    """
    bio = BytesIO()
    aviso: str | None = None
    n_total = len(dff)

    if dff.empty:
        datos = pd.DataFrame(
            {"mensaje": ["Sin registros con estos filtros. Amplía rango de años o reduce filtros."]}
        )
        agregado = pd.DataFrame()
    else:
        datos = dff
        if len(datos) > EXCEL_MAX_ROWS:
            aviso = (
                f"El conjunto filtrado tiene {len(datos):,} filas y Excel solo permite "
                f"{EXCEL_MAX_ROWS:,}. Se exportaron las primeras {EXCEL_MAX_ROWS:,}; "
                f"para todos los registros usa el botón CSV."
            )
            datos = datos.head(EXCEL_MAX_ROWS)
        agregado = (
            dff.dropna(subset=["puntaje_global"])
            .groupby("anio", as_index=False)["puntaje_global"]
            .agg(["mean", "median", "count"])
            .rename(columns={"mean": "promedio", "median": "mediana", "count": "n"})
            .sort_values("anio")
            if "anio" in dff.columns
            else pd.DataFrame()
        )

    prom = (
        float(dff["puntaje_global"].mean())
        if n_total > 0 and "puntaje_global" in dff.columns
        else float("nan")
    )
    resumen = pd.DataFrame(
        {
            "indicador": ["n_registros_filtrados", "n_registros_exportados", "promedio_global"],
            "valor": [n_total, len(datos), prom],
        }
    )

    with pd.ExcelWriter(bio, engine="openpyxl") as writer:
        datos.to_excel(writer, index=False, sheet_name="datos")
        resumen.to_excel(writer, index=False, sheet_name="resumen")
        if not agregado.empty:
            agregado.to_excel(writer, index=False, sheet_name="agregado_por_anio")
    return bio.getvalue(), aviso


@st.cache_data(show_spinner="Cargando y normalizando datos…")
def _load():
    return cargar_datos()


def aplicar_filtros(
    df: pd.DataFrame,
    anios: list,
    depts: list,
    mpios: list,
    generos: list,
    zonas: list,
    estratos: list,
    tipos_colegio: list,
) -> pd.DataFrame:
    out = df.copy()
    if anios:
        out = out[out["anio"].isin(anios)]
    if depts:
        out = out[out["departamento"].astype(str).isin(depts)]
    if mpios:
        out = out[out["municipio"].astype(str).isin(mpios)]
    if generos:
        out = out[out["genero"].astype(str).isin(generos)]
    if zonas:
        out = out[out["zona"].astype(str).isin(zonas)]
    if estratos:
        out = out[out["estrato"].astype(str).isin(estratos)]
    if tipos_colegio and "tipo_colegio" in out.columns:
        out = out[out["tipo_colegio"].astype(str).isin(tipos_colegio)]
    return out


def fig_linea_promedio_por_anio(dff: pd.DataFrame, col: str, titulo: str):
    g = (
        dff.dropna(subset=["anio", col])
        .groupby("anio", as_index=False)[col]
        .mean()
        .sort_values("anio")
    )
    fig = px.line(g, x="anio", y=col, markers=True, title=titulo)
    fig.update_layout(height=400, xaxis_title="Año (desde PERIODO ICFES)", yaxis_title="Promedio")
    return fig


def construir_resumen_ejecutivo(dff: pd.DataFrame, prom_nacional: float) -> str:
    n = len(dff)
    if n == 0:
        return "Sin registros con los filtros actuales."
    pg = dff["puntaje_global"].mean()
    diff = pg - prom_nacional
    anios = dff["anio"].dropna()
    rango = f"{int(anios.min())}–{int(anios.max())}" if len(anios) else "N/D"
    partes = [
        f"Población filtrada: **{n:,}** estudiantes (periodos {rango}).",
        f"Puntaje global promedio en filtros: **{pg:.1f}** (nacional en misma vista: {prom_nacional:.1f}).",
    ]
    if abs(diff) >= 0.5:
        partes.append(
            f"La muestra filtrada está **{'por encima' if diff > 0 else 'por debajo'}** del promedio nacional en ~{abs(diff):.1f} puntos."
        )
    if "nivel_desempeno" in dff.columns:
        dist = dff["nivel_desempeno"].value_counts(normalize=True).mul(100).round(1)
        top = dist.idxmax()
        partes.append(f"Nivel de desempeño más frecuente: **{top}** ({dist.max()} %).")
    return "\n\n".join(partes)


def build_pdf_bytes(title: str, body: str) -> bytes:
    try:
        from fpdf import FPDF
    except ImportError:
        return b""

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.multi_cell(0, 8, title[:200])
    pdf.ln(4)
    pdf.set_font("Helvetica", size=11)
    for para in body.replace("**", "").split("\n\n"):
        pdf.multi_cell(0, 7, para)
        pdf.ln(2)
    out = pdf.output()
    return bytes(out) if not isinstance(out, bytes) else out


def main():
    st.title("Panel analítico · Resultados Saber 11")
    st.caption(
        "Diseñado para dar soporte a las historias de usuario (analista y rector): tendencias, "
        "geografía, instituciones, equidad, modelo predictivo y exportación. "
        "Interfaz adaptable a pantallas pequeñas (HU-30)."
    )

    try:
        with st.spinner("Leyendo y normalizando datos (la primera vez puede tardar ~30–60 s)…"):
            df = _load()
    except Exception as e:
        st.error(f"No se pudieron cargar los datos: {e}")
        st.info("Coloca los CSV en `data/raw/` o genera `data/processed/dataset_consolidado.csv` con el notebook ETL.")
        return

    if df.empty:
        st.warning("DataFrame vacío.")
        return

    df["anio"] = pd.to_numeric(df["anio"], errors="coerce")
    anios_ok = sorted(df["anio"].dropna().astype(int).unique().tolist())
    depts = sorted(df["departamento"].dropna().astype(str).unique().tolist())
    generos = sorted(df["genero"].dropna().astype(str).unique().tolist())
    zonas = sorted(df["zona"].dropna().astype(str).unique().tolist())
    estratos = sorted(df["estrato"].dropna().astype(str).unique().tolist())
    tipos = sorted(df["tipo_colegio"].dropna().unique().tolist()) if "tipo_colegio" in df.columns else []

    with st.sidebar:
        st.header("Filtros combinados")
        st.caption("HU-02 · HU-06 · HU-07 · HU-12 · HU-21")
        yr = st.slider(
            "Rango de año (ICFES)",
            min_value=min(anios_ok),
            max_value=max(anios_ok),
            value=(min(anios_ok), max(anios_ok)),
        )
        anios_sel = [a for a in anios_ok if yr[0] <= a <= yr[1]]
        dept_sel = st.multiselect("Departamento", depts, default=[])
        sub_mpio = df if not dept_sel else df[df["departamento"].astype(str).isin(dept_sel)]
        mpios_all = sorted(sub_mpio["municipio"].dropna().astype(str).unique().tolist())
        mpio_sel = st.multiselect("Municipio", mpios_all, default=[])
        gen_sel = st.multiselect("Género", generos, default=[])
        zona_sel = st.multiselect("Zona (área)", zonas, default=[])
        est_sel = st.multiselect("Estrato", estratos, default=[])
        tipo_sel = st.multiselect("Tipo de colegio", tipos, default=[]) if tipos else []

    dff = aplicar_filtros(
        df, anios_sel, dept_sel, mpio_sel, gen_sel, zona_sel, est_sel, tipo_sel
    )
    prom_nacional_filt = (
        dff["puntaje_global"].mean() if len(dff) else float(df["puntaje_global"].mean())
    )

    tab0, tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs(
        [
            "Resumen ejecutivo",
            "Tendencias",
            "Geografía",
            "Instituciones",
            "Desempeño por área",
            "Equidad y factores",
            "Modelo y proyección",
            "Exportar",
        ]
    )

    # —— Resumen —— HU-25, HU-29, HU-14
    with tab0:
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric("Estudiantes (filtros)", f"{len(dff):,}", help="HU-25")
        with c2:
            st.metric("Promedio global", f"{dff['puntaje_global'].mean():.1f}" if len(dff) else "—")
        with c3:
            st.metric("Años en vista", f"{yr[0]} – {yr[1]}")
        with c4:
            inst_unicas = dff["nombre_inst"].nunique() if "nombre_inst" in dff.columns else 0
            st.metric("Instituciones", f"{inst_unicas:,}")

        st.subheader("Resumen automático")
        st.caption("HU-29 · Hallazgos en texto según filtros actuales")
        resumen = construir_resumen_ejecutivo(dff, prom_nacional_filt)
        st.markdown(resumen)

        st.subheader("Alertas: institución bajo promedio")
        st.caption("HU-14 · Promedio global institucional vs promedio de la vista filtrada")
        if len(dff) > 50 and "nombre_inst" in dff.columns:
            nat = dff["puntaje_global"].mean()
            inst = dff.groupby("nombre_inst", as_index=False)["puntaje_global"].mean()
            crit = inst[inst["puntaje_global"] < nat * 0.97].sort_values("puntaje_global").head(25)
            if crit.empty:
                st.success("Ninguna institución queda claramente por debajo del promedio filtrado (umbral −3 %).")
            else:
                st.dataframe(crit.rename(columns={"puntaje_global": "promedio_global"}), width="stretch")
        else:
            st.info("Amplía filtros o datos para ver alertas por institución.")

    # —— Tendencias —— HU-01, HU-16, HU-18
    with tab1:
        st.markdown('<span class="hu-tag">HU-01 · HU-16 · HU-18</span>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            show_plotly(fig_linea_promedio_por_anio(dff, "puntaje_global", "Promedio global por año"))
        with c2:
            if "puntaje_ingles" in dff.columns:
                show_plotly(fig_linea_promedio_por_anio(dff, "puntaje_ingles", "Promedio Inglés por año"))
        st.subheader("Comparar dos periodos (promedio global)")
        a1, a2 = st.columns(2)
        with a1:
            p1 = st.selectbox("Periodo A (año)", anios_sel, index=0, key="pa")
        with a2:
            idx2 = min(len(anios_sel) - 1, max(0, len(anios_sel) - 1))
            p2 = st.selectbox("Periodo B (año)", anios_sel, index=idx2, key="pb")
        if p1 != p2:
            m1 = dff.loc[dff["anio"] == p1, "puntaje_global"].mean()
            m2 = dff.loc[dff["anio"] == p2, "puntaje_global"].mean()
            st.write(f"Promedio {p1}: **{m1:.2f}**  |  Promedio {p2}: **{m2:.2f}**  |  Δ: **{m2 - m1:+.2f}**")

    # —— Geografía —— HU-02, HU-15
    with tab2:
        st.markdown('<span class="hu-tag">HU-02 · HU-15</span>', unsafe_allow_html=True)
        dep_means = (
            dff.groupby("departamento", as_index=False)["puntaje_global"]
            .mean()
            .sort_values("puntaje_global", ascending=True)
        )
        fig = px.bar(
            dep_means.tail(35),
            x="puntaje_global",
            y="departamento",
            orientation="h",
            color="puntaje_global",
            color_continuous_scale="RdYlGn",
            title="Promedio global por departamento (estilo mapa de calor en barras)",
        )
        fig.update_layout(height=520, yaxis_title="")
        show_plotly(fig)

    # —— Instituciones —— HU-03, HU-05, HU-27, HU-26
    with tab3:
        st.markdown('<span class="hu-tag">HU-03 · HU-05 · HU-26 · HU-27</span>', unsafe_allow_html=True)
        if "nombre_inst" not in dff.columns:
            st.warning("No hay columna de institución.")
        else:
            inst_means = (
                dff.groupby("nombre_inst", as_index=False)["puntaje_global"]
                .mean()
                .sort_values("puntaje_global", ascending=False)
            )
            top_n = st.slider("Top instituciones (ranking)", 5, 40, 15)
            show_plotly(
                px.bar(
                    inst_means.head(top_n),
                    x="puntaje_global",
                    y="nombre_inst",
                    orientation="h",
                    title="Ranking por promedio global",
                )
            )

            st.subheader("Institución vs promedio nacional (misma vista)")
            lista = sorted(dff["nombre_inst"].dropna().astype(str).unique().tolist())
            busq = st.text_input("Buscar colegio (nombre contiene…)", "", key="busq_inst")
            filtrada = [x for x in lista if busq.lower() in x.lower()][:400]
            pick = st.selectbox("Seleccione colegio", filtrada, index=0) if filtrada else None
            if pick:
                serie_i = dff[dff["nombre_inst"] == pick].groupby("anio", as_index=False)["puntaje_global"].mean()
                serie_n = dff.groupby("anio", as_index=False)["puntaje_global"].mean().rename(columns={"puntaje_global": "nacional"})
                merged = serie_i.merge(serie_n, on="anio", how="inner")
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=merged["anio"], y=merged["puntaje_global"], name=pick[:40]))
                fig.add_trace(go.Scatter(x=merged["anio"], y=merged["nacional"], name="Promedio vista", line=dict(dash="dash")))
                fig.update_layout(title="Evolución: colegio vs promedio", height=400)
                show_plotly(fig)

            st.subheader("Mejora entre dos años (por institución)")
            y_a = st.selectbox("Año inicial", anios_sel, key="y26a")
            y_b = st.selectbox("Año final", anios_sel, index=min(len(anios_sel) - 1, len(anios_sel) - 1), key="y26b")
            if y_a != y_b:
                g1 = dff[dff["anio"] == y_a].groupby("nombre_inst")["puntaje_global"].mean()
                g2 = dff[dff["anio"] == y_b].groupby("nombre_inst")["puntaje_global"].mean()
                mej = (g2 - g1).dropna().sort_values(ascending=False).head(20).reset_index()
                mej.columns = ["nombre_inst", "delta"]
                st.dataframe(mej, width="stretch")

        if "tipo_colegio" in dff.columns:
            st.subheader("Público vs privado (HU-27)")
            t = dff.groupby("tipo_colegio", as_index=False)["puntaje_global"].mean()
            show_plotly(px.bar(t, x="tipo_colegio", y="puntaje_global", title="Promedio global"))

    # —— Áreas —— HU-04, HU-10, HU-11, HU-20
    with tab4:
        st.markdown('<span class="hu-tag">HU-04 · HU-10 · HU-11 · HU-20</span>', unsafe_allow_html=True)
        areas = {
            "Global": "puntaje_global",
            "Matemáticas": "puntaje_matematicas",
            "Lectura": "puntaje_lectura",
            "Inglés": "puntaje_ingles",
            "Sociales": "puntaje_sociales",
            "Ciencias": "puntaje_naturales",
        }
        prom = {k: dff[v].mean() for k, v in areas.items() if v in dff.columns}
        if prom:
            fig = px.bar(x=list(prom.keys()), y=list(prom.values()), title="Promedio por área evaluada")
            show_plotly(fig)

        c1, c2 = st.columns(2)
        with c1:
            show_plotly(
                px.histogram(dff, x="puntaje_global", nbins=40, title="Distribución puntaje global (HU-10)")
            )
        with c2:
            if "nivel_desempeno" in dff.columns:
                nd = dff["nivel_desempeno"].value_counts().reset_index()
                nd.columns = ["nivel", "n"]
                show_plotly(px.pie(nd, names="nivel", values="n", title="Niveles A / A- / B / C (HU-11)"))

        st.subheader("Áreas con mayor dispersión entre instituciones (HU-20)")
        var_df = modeling.varianza_entre_instituciones_por_area(dff)
        if not var_df.empty:
            show_plotly(px.bar(var_df, x="area", y="varianza", title="Varianza de medias institucionales"))

    # —— Equidad —— HU-13, HU-19, HU-24 + filtros ya en sidebar
    with tab5:
        st.markdown('<span class="hu-tag">HU-06–07–12 (sidebar) · HU-13 · HU-19 · HU-24</span>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            if "acceso_internet" in dff.columns:
                sub = dff.copy()
                sub["internet_txt"] = sub["acceso_internet"].map({True: "Sí", False: "No"}).fillna("N/D")
                fig = px.box(sub, x="internet_txt", y="puntaje_global", title="Internet vs puntaje global (HU-13)")
                show_plotly(fig)
        with c2:
            if "nivel_educ_padre" in dff.columns:
                top_edu = dff["nivel_educ_padre"].astype(str).value_counts().head(12).index.tolist()
                sub = dff[dff["nivel_educ_padre"].astype(str).isin(top_edu)]
                fig = px.scatter(
                    sub.sample(min(4000, len(sub))) if len(sub) > 4000 else sub,
                    x="nivel_educ_padre",
                    y="puntaje_global",
                    color="anio",
                    title="Educación padre vs global (muestra, HU-19)",
                )
                fig.update_layout(xaxis_tickangle=-35)
                show_plotly(fig)

        st.subheader("Lectura crítica por género y año (HU-24)")
        if "puntaje_lectura" in dff.columns:
            g = dff.groupby(["anio", "genero"], as_index=False)["puntaje_lectura"].mean()
            show_plotly(px.line(g, x="anio", y="puntaje_lectura", color="genero", markers=True))

    # —— Modelo —— HU-08, HU-22, HU-23, HU-28
    with tab6:
        st.markdown('<span class="hu-tag">HU-08 · HU-22 · HU-23 · HU-28</span>', unsafe_allow_html=True)
        serie = modeling.serie_promedio_nacional_por_anio(dff)
        model, metrics, yhat = modeling.modelo_tendencia_nacional(serie)
        if model is not None and metrics is not None:
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric("R² (tendencia agregada)", f"{metrics['r2']:.3f}")
            with c2:
                st.metric("MAE", f"{metrics['mae']:.2f}")
            with c3:
                st.metric("RMSE", f"{metrics['rmse']:.2f}")
            with c4:
                pred26 = modeling.predecir_anio(model, 2026)
                st.metric("Proyección promedio 2026 *", f"{pred26:.1f}", help="HU-08: extrapolación lineal sobre medias por año")
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=serie["anio"], y=serie["promedio_global"], mode="markers+lines", name="Observado"))
            fig.add_trace(go.Scatter(x=serie["anio"], y=yhat, mode="lines", name="Ajuste lineal", line=dict(dash="dot")))
            fig.add_trace(
                go.Scatter(
                    x=[2026],
                    y=[pred26],
                    mode="markers",
                    name="2026 (proyección)",
                    marker=dict(size=12, color="red"),
                )
            )
            fig.update_layout(title="Tendencia nacional y proyección (HU-08)", height=420)
            show_plotly(fig)
            st.caption("*Proyección ilustrativa; depende del rango de años disponible en los datos descargados.")
        else:
            st.warning("No hay suficientes años distintos para ajustar un modelo.")

        st.subheader("Predicción contextualizada por institución (HU-23)")
        if "nombre_inst" in dff.columns:
            inst_q = st.text_input("Buscar institución (predicción)", "", key="inst_pred_q")
            inst_list = sorted(dff["nombre_inst"].dropna().astype(str).unique().tolist())
            inst_opts = [x for x in inst_list if inst_q.lower() in x.lower()][:400]
            inst_pick = st.selectbox("Institución", inst_opts, key="inst_pred_sel") if inst_opts else None
            if not inst_pick:
                st.caption("Escribe parte del nombre para listar colegios.")
            elif inst_pick:
                s_inst = modeling.serie_institucion(dff, inst_pick)
                if len(s_inst) >= 2 and model is not None:
                    m_i, met_i, _ = modeling.modelo_tendencia_nacional(s_inst)
                    if m_i:
                        p26_i = modeling.predecir_anio(m_i, 2026)
                        st.write(
                            f"Proyección 2026 para **{inst_pick[:80]}**: **{p26_i:.1f}** "
                            f"(modelo propio con {len(s_inst)} años)."
                        )
                        if met_i:
                            st.caption(
                                f"Métricas modelo institución: R²={met_i['r2']:.3f}, MAE={met_i['mae']:.2f}"
                            )
                else:
                    st.info(
                        "Pocos puntos temporales para esta institución en los filtros actuales; "
                        "amplía años o usa la tendencia nacional."
                    )

        st.subheader("Curva de aprendizaje del modelo (HU-28)")
        st.caption(
            "Este cálculo es pesado: solo se ejecuta al pulsar el botón (así la app carga al instante)."
        )
        if st.button("Calcular curva de aprendizaje", type="primary", key="btn_learning_curve"):
            with st.spinner("Calculando con submuestra (~1 min)…"):
                lc = modeling.learning_curve_puntaje_global(dff)
            if lc:
                ts, tr, va = lc
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=ts, y=tr, name="MAE entrenamiento"))
                fig.add_trace(go.Scatter(x=ts, y=va, name="MAE validación"))
                fig.update_layout(
                    title="Error absoluto medio vs tamaño de entrenamiento",
                    xaxis_title="Muestras",
                    height=400,
                )
                show_plotly(fig)
            else:
                st.caption("No se pudo calcular (faltan columnas categóricas o una sola categoría).")

    # —— Exportar —— HU-09, HU-17
    with tab7:
        st.markdown('<span class="hu-tag">HU-09 · HU-17</span>', unsafe_allow_html=True)
        st.subheader("Descargar datos filtrados")
        csv_bytes = dff.to_csv(index=False).encode("utf-8")
        st.download_button("CSV (HU-17)", csv_bytes, file_name="saber11_filtrado.csv", mime="text/csv")
        xlsx_bytes, aviso_xlsx = build_excel_bytes(dff)
        if aviso_xlsx:
            st.warning(aviso_xlsx)
        st.download_button(
            "Excel (HU-09)",
            xlsx_bytes,
            file_name="saber11_filtrado.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

        st.subheader("Informe PDF breve (HU-09)")
        pdf_b = build_pdf_bytes("Informe Saber 11", construir_resumen_ejecutivo(dff, prom_nacional_filt))
        if pdf_b:
            st.download_button("Descargar PDF", pdf_b, file_name="informe_saber11.pdf", mime="application/pdf")
        else:
            st.warning("Instala fpdf2 (`pip install fpdf2`) para habilitar PDF.")


if __name__ == "__main__":
    main()
