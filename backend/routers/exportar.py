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


@router.get("/exportar/pdf")
def exportar_pdf(f: FilterParams = Depends()):
    from fpdf import FPDF

    conn = get_conn()
    where = f.to_where()

    row = conn.execute(f"""
        SELECT
            COUNT(*) as total_estudiantes,
            AVG(puntaje_global) as promedio_global,
            MIN(anio) as anio_min,
            MAX(anio) as anio_max,
            COUNT(DISTINCT nombre_inst) as total_instituciones
        FROM '{PARQUET}'
        WHERE {where}
    """).fetchone()

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "ICFES Saber 11 - Reporte de Analitica", ln=True, align="C")
    pdf.ln(5)

    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, f"Anos: {f.year_start} - {f.year_end}", ln=True)
    if f.departments:
        pdf.cell(0, 8, f"Departamentos: {', '.join(f.departments[:5])}", ln=True)
    if f.genders:
        pdf.cell(0, 8, f"Generos: {', '.join(f.genders)}", ln=True)
    pdf.ln(5)

    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, "KPIs Principales", ln=True)
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, f"Total estudiantes: {row[0]:,}", ln=True)
    pdf.cell(0, 8, f"Promedio global: {round(row[1], 2) if row[1] else 'N/A'}", ln=True)
    pdf.cell(0, 8, f"Rango de anos: {row[2]} - {row[3]}", ln=True)
    pdf.cell(0, 8, f"Total instituciones: {row[4]:,}", ln=True)

    buf = io.BytesIO()
    pdf_bytes = pdf.output()
    buf.write(pdf_bytes)
    buf.seek(0)

    return Response(
        content=buf.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=icfes_reporte.pdf"},
    )
