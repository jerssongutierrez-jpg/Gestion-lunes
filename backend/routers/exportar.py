import io
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse, Response
from backend.db import get_conn, PARQUET
from backend.deps import FilterParams

router = APIRouter()


@router.get("/exportar/csv")
def exportar_csv(f: FilterParams = Depends()):
    where = f.to_where()
    conn = get_conn()
    df = conn.execute(f"""
        SELECT * FROM '{PARQUET}'
        WHERE {where}
        LIMIT 500000
    """).df()

    buf = io.StringIO()
    df.to_csv(buf, index=False)
    buf.seek(0)

    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=icfes_datos.csv"},
    )


@router.get("/exportar/excel")
def exportar_excel(f: FilterParams = Depends()):
    where = f.to_where()
    conn = get_conn()

    df_datos = conn.execute(f"""
        SELECT * FROM '{PARQUET}'
        WHERE {where}
        LIMIT 500000
    """).df()

    row_kpis = conn.execute(f"""
        SELECT
            COUNT(*) as total_estudiantes,
            AVG(puntaje_global) as promedio_global,
            MIN(anio) as anio_min,
            MAX(anio) as anio_max,
            COUNT(DISTINCT nombre_inst) as total_instituciones
        FROM '{PARQUET}'
        WHERE {where}
    """).fetchone()

    import pandas as pd
    df_kpis = pd.DataFrame([
        {"Indicador": "Total estudiantes", "Valor": row_kpis[0]},
        {"Indicador": "Promedio global", "Valor": round(row_kpis[1], 2) if row_kpis[1] is not None else None},
        {"Indicador": "Año mínimo", "Valor": row_kpis[2]},
        {"Indicador": "Año máximo", "Valor": row_kpis[3]},
        {"Indicador": "Total instituciones", "Valor": row_kpis[4]},
    ])

    rows_por_anio = conn.execute(f"""
        SELECT anio, AVG(puntaje_global) as promedio_global, COUNT(*) as n_estudiantes
        FROM '{PARQUET}'
        WHERE {where} AND anio >= 2014 AND puntaje_global IS NOT NULL
        GROUP BY anio ORDER BY anio
    """).fetchall()
    df_por_anio = pd.DataFrame(rows_por_anio, columns=["anio", "promedio_global", "n_estudiantes"])

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df_datos.to_excel(writer, sheet_name="datos", index=False)
        df_kpis.to_excel(writer, sheet_name="resumen", index=False)
        df_por_anio.to_excel(writer, sheet_name="por_anio", index=False)
    buf.seek(0)

    return Response(
        content=buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=icfes_datos.xlsx"},
    )


def _chart_tendencia(anios: list, promedios: list) -> io.BytesIO:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(9, 3.2))
    fig.patch.set_facecolor("#1a2121")
    ax.set_facecolor("#1a2121")
    ax.plot(anios, promedios, color="#55eff4", linewidth=2, marker="o", markersize=5)
    ax.fill_between(anios, promedios, alpha=0.08, color="#55eff4")
    ax.set_xlabel("Ano", color="#bac9c9", fontsize=9)
    ax.set_ylabel("Promedio global", color="#bac9c9", fontsize=9)
    ax.tick_params(colors="#bac9c9", labelsize=8)
    ax.set_xticks(anios)
    for sp in ax.spines.values():
        sp.set_color("#3c494a")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.grid(True, color="#3c494a", linestyle="--", alpha=0.4)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=130, bbox_inches="tight", facecolor="#1a2121")
    plt.close(fig)
    buf.seek(0)
    return buf


def _chart_departamentos(labels: list, valores: list) -> io.BytesIO:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    n = len(labels)
    fig, ax = plt.subplots(figsize=(9, max(2.5, n * 0.38)))
    fig.patch.set_facecolor("#1a2121")
    ax.set_facecolor("#1a2121")
    colors = ["#55eff4" if i == 0 else "#4edea3" if i < 3 else "#3c6e71" for i in range(n)]
    bars = ax.barh(labels, valores, color=colors, height=0.6)
    ax.set_xlabel("Promedio global", color="#bac9c9", fontsize=9)
    ax.tick_params(colors="#bac9c9", labelsize=8)
    ax.invert_yaxis()
    for sp in ax.spines.values():
        sp.set_color("#3c494a")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.xaxis.grid(True, color="#3c494a", linestyle="--", alpha=0.4)
    for bar, val in zip(bars, valores):
        ax.text(val + 0.3, bar.get_y() + bar.get_height() / 2,
                f"{val:.1f}", va="center", color="white", fontsize=8)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=130, bbox_inches="tight", facecolor="#1a2121")
    plt.close(fig)
    buf.seek(0)
    return buf


def _chart_areas(areas: list, valores: list) -> io.BytesIO:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    palette = ["#55eff4", "#4edea3", "#ffd1a5", "#ffb4ab", "#27d2d7", "#38dbe0"]
    colors = [palette[i % len(palette)] for i in range(len(areas))]
    fig, ax = plt.subplots(figsize=(9, 3))
    fig.patch.set_facecolor("#1a2121")
    ax.set_facecolor("#1a2121")
    bars = ax.bar(areas, valores, color=colors, width=0.55)
    ax.set_ylabel("Promedio", color="#bac9c9", fontsize=9)
    ax.tick_params(colors="#bac9c9", labelsize=8)
    for sp in ax.spines.values():
        sp.set_color("#3c494a")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.grid(True, color="#3c494a", linestyle="--", alpha=0.4)
    for bar, val in zip(bars, valores):
        ax.text(bar.get_x() + bar.get_width() / 2, val + 0.3,
                f"{val:.1f}", ha="center", va="bottom", color="white", fontsize=8)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=130, bbox_inches="tight", facecolor="#1a2121")
    plt.close(fig)
    buf.seek(0)
    return buf


@router.get("/exportar/pdf")
def exportar_pdf(f: FilterParams = Depends()):
    from fpdf import FPDF, XPos, YPos

    conn = get_conn()
    where = f.to_where()
    where_2014 = f"{where} AND anio >= 2014 AND puntaje_global IS NOT NULL"

    # --- queries ---
    kpi = conn.execute(f"""
        SELECT COUNT(*) as total,
               AVG(puntaje_global) as promedio,
               MIN(anio) as anio_min,
               MAX(anio) as anio_max,
               COUNT(DISTINCT nombre_inst) as inst
        FROM '{PARQUET}' WHERE {where}
    """).fetchone()

    tend_rows = conn.execute(f"""
        SELECT anio, AVG(puntaje_global) as prom
        FROM '{PARQUET}' WHERE {where_2014}
        GROUP BY anio ORDER BY anio
    """).fetchall()

    dept_rows = conn.execute(f"""
        SELECT departamento, AVG(puntaje_global) as prom
        FROM '{PARQUET}' WHERE {where_2014} AND departamento IS NOT NULL
        GROUP BY departamento ORDER BY prom DESC LIMIT 10
    """).fetchall()

    area_rows = conn.execute(f"""
        SELECT 'Matematicas'    as area, AVG(puntaje_matematicas)  FROM '{PARQUET}' WHERE {where_2014}
        UNION ALL
        SELECT 'Lectura'        as area, AVG(puntaje_lectura)       FROM '{PARQUET}' WHERE {where_2014}
        UNION ALL
        SELECT 'Ingles'         as area, AVG(puntaje_ingles)        FROM '{PARQUET}' WHERE {where_2014}
        UNION ALL
        SELECT 'Sociales'       as area, AVG(puntaje_sociales)      FROM '{PARQUET}' WHERE {where_2014}
        UNION ALL
        SELECT 'Ciencias'       as area, AVG(puntaje_naturales)     FROM '{PARQUET}' WHERE {where_2014}
    """).fetchall()

    inst_rows = conn.execute(f"""
        SELECT nombre_inst, AVG(puntaje_global) as prom, municipio
        FROM '{PARQUET}' WHERE {where_2014} AND nombre_inst IS NOT NULL
        GROUP BY nombre_inst, municipio ORDER BY prom DESC LIMIT 10
    """).fetchall()

    # --- charts ---
    if tend_rows:
        img_tend = _chart_tendencia(
            [r[0] for r in tend_rows],
            [round(r[1], 2) for r in tend_rows],
        )
    else:
        img_tend = None

    if dept_rows:
        img_dept = _chart_departamentos(
            [r[0] for r in dept_rows],
            [round(r[1], 2) for r in dept_rows],
        )
    else:
        img_dept = None

    area_validas = [(r[0], round(r[1], 2)) for r in area_rows if r[1] is not None]
    if area_validas:
        img_areas = _chart_areas(
            [r[0] for r in area_validas],
            [r[1] for r in area_validas],
        )
    else:
        img_areas = None

    # --- PDF ---
    class PDF(FPDF):
        def header(self):
            self.set_fill_color(26, 33, 33)
            self.rect(0, 0, 210, 18, "F")
            self.set_y(4)
            self.set_font("Helvetica", "B", 10)
            self.set_text_color(85, 239, 244)
            self.cell(0, 10, "ICFES Saber 11  -  Reporte de Analitica", align="C")
            self.set_draw_color(60, 73, 74)
            self.line(10, 18, 200, 18)

        def footer(self):
            self.set_y(-12)
            self.set_font("Helvetica", "", 8)
            self.set_text_color(186, 201, 201)
            self.cell(0, 8, f"Pagina {self.page_no()}", align="C")

        def section_title(self, title: str):
            self.ln(4)
            self.set_fill_color(36, 43, 43)
            self.set_text_color(85, 239, 244)
            self.set_font("Helvetica", "B", 11)
            self.cell(0, 8, title, new_x=XPos.LMARGIN, new_y=YPos.NEXT, fill=True)
            self.ln(1)

        def kpi_row(self, label: str, value: str):
            self.set_font("Helvetica", "B", 9)
            self.set_text_color(186, 201, 201)
            self.cell(70, 7, label, new_x=XPos.RIGHT)
            self.set_font("Helvetica", "", 9)
            self.set_text_color(221, 228, 227)
            self.cell(0, 7, value, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf = PDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_margins(12, 22, 12)

    # --- portada / KPIs ---
    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(85, 239, 244)
    pdf.cell(0, 10, "Analisis ICFES Saber 11", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(186, 201, 201)
    pdf.cell(0, 6, f"Periodo: {f.year_start} - {f.year_end}", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
    if f.departments:
        dept_label = ", ".join(f.departments[:4])
        if len(f.departments) > 4:
            dept_label += f" (+{len(f.departments)-4} mas)"
        pdf.cell(0, 6, f"Departamentos: {dept_label}", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
    if f.genders:
        pdf.cell(0, 6, f"Genero: {', '.join(f.genders)}", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
    if f.strata:
        pdf.cell(0, 6, f"Estratos: {', '.join(f.strata)}", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
    pdf.ln(3)

    pdf.section_title("KPIs del periodo")
    pdf.kpi_row("Total estudiantes:", f"{kpi[0]:,}")
    pdf.kpi_row("Promedio global (2014+):", f"{round(kpi[1], 2)}" if kpi[1] else "N/D")
    pdf.kpi_row("Rango de anos:", f"{kpi[2]} - {kpi[3]}")
    pdf.kpi_row("Total instituciones:", f"{kpi[4]:,}")

    # --- tendencia ---
    if img_tend:
        pdf.section_title("Tendencia del promedio global (2014+)")
        pdf.image(img_tend, x=12, w=186, type="PNG")
        pdf.ln(2)

    # --- areas ---
    if img_areas:
        pdf.section_title("Promedio por area evaluada")
        pdf.image(img_areas, x=12, w=186, type="PNG")
        pdf.ln(2)

    # --- departamentos ---
    if img_dept:
        pdf.add_page()
        pdf.section_title("Top 10 departamentos por promedio")
        pdf.image(img_dept, x=12, w=186, type="PNG")
        pdf.ln(2)

    # --- tabla instituciones ---
    if inst_rows:
        if pdf.get_y() > 200:
            pdf.add_page()
        pdf.section_title("Top 10 instituciones por promedio global")
        col_w = [10, 110, 45, 25]
        headers = ["#", "Institucion", "Municipio", "Prom."]
        pdf.set_font("Helvetica", "B", 8)
        pdf.set_fill_color(36, 43, 43)
        pdf.set_text_color(85, 239, 244)
        for w, h in zip(col_w, headers):
            pdf.cell(w, 7, h, border="B", fill=True)
        pdf.ln()
        pdf.set_font("Helvetica", "", 8)
        for i, row in enumerate(inst_rows):
            fill = i % 2 == 0
            pdf.set_fill_color(30, 38, 38) if fill else pdf.set_fill_color(26, 33, 33)
            pdf.set_text_color(221, 228, 227)
            nombre = str(row[0])[:52] if row[0] else "-"
            muni = str(row[2])[:18] if row[2] else "-"
            pdf.cell(col_w[0], 6, str(i + 1), fill=fill)
            pdf.cell(col_w[1], 6, nombre, fill=fill)
            pdf.cell(col_w[2], 6, muni, fill=fill)
            pdf.set_text_color(85, 239, 244)
            pdf.cell(col_w[3], 6, f"{round(row[1], 1)}", fill=fill, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    # --- tabla tendencia numerica ---
    if tend_rows:
        if pdf.get_y() > 220:
            pdf.add_page()
        pdf.ln(4)
        pdf.section_title("Datos de tendencia por ano")
        col_w2 = [30, 50, 50, 50]
        pdf.set_font("Helvetica", "B", 8)
        pdf.set_fill_color(36, 43, 43)
        pdf.set_text_color(85, 239, 244)
        for w, h in zip(col_w2, ["Ano", "Promedio global", "", ""]):
            pdf.cell(w, 7, h, border="B", fill=True)
        pdf.ln()
        pdf.set_font("Helvetica", "", 8)
        for i, row in enumerate(tend_rows):
            fill = i % 2 == 0
            pdf.set_fill_color(30, 38, 38) if fill else pdf.set_fill_color(26, 33, 33)
            pdf.set_text_color(221, 228, 227)
            pdf.cell(col_w2[0], 6, str(row[0]), fill=fill)
            pdf.set_text_color(85, 239, 244)
            pdf.cell(col_w2[1], 6, f"{round(row[1], 2)}", fill=fill, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    buf = io.BytesIO()
    buf.write(pdf.output())
    buf.seek(0)

    return Response(
        content=buf.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=icfes_reporte.pdf"},
    )
