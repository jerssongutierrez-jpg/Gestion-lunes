"""Tests de integración adicionales — endpoints faltantes y filtros reales."""
import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


# ── Endpoints faltantes ──────────────────────────────────────────────────────

def test_tendencias_ingles():
    r = client.get("/api/tendencias/ingles")
    assert r.status_code == 200
    data = r.json()
    assert len(data) >= 5
    for item in data:
        assert "anio" in item
        assert "promedio" in item
        assert 20 < item["promedio"] < 120  # puntaje inglés escala 0-100


def test_tendencias_area_tiene_cinco_areas():
    r = client.get("/api/tendencias/por-area")
    assert r.status_code == 200
    data = r.json()
    areas = {item["area"] for item in data}
    assert areas == {"matematicas", "lectura", "ingles", "sociales", "naturales"}


def test_areas_tendencias():
    r = client.get("/api/areas/tendencias")
    assert r.status_code == 200
    data = r.json()
    assert len(data) > 0
    for item in data:
        assert "anio" in item
        assert "area" in item
        assert "promedio" in item


def test_instituciones_comparar_encontrada():
    """Busca una institución del ranking y verifica que el comparar devuelve datos."""
    r_rank = client.get("/api/instituciones/ranking?top_n=1")
    assert r_rank.status_code == 200
    nombre = r_rank.json()[0]["nombre"]

    import urllib.parse
    r = client.get(f"/api/instituciones/comparar/{urllib.parse.quote(nombre)}")
    assert r.status_code == 200
    data = r.json()
    assert "institucion" in data
    assert "nacional" in data
    assert len(data["institucion"]) >= 1
    assert len(data["nacional"]) >= 1


def test_modelo_random_forest_post():
    r = client.post("/api/modelo/random-forest")
    assert r.status_code == 200
    data = r.json()
    assert "metricas" in data
    assert "feature_importance" in data
    assert data["metricas"]["r2"] is not None
    assert 0 <= data["metricas"]["r2"] <= 1
    assert len(data["feature_importance"]) > 0
    # importancias en orden descendente
    importancias = [fi["importance"] for fi in data["feature_importance"]]
    assert importancias == sorted(importancias, reverse=True)


# ── Filtros realmente restringen los datos ───────────────────────────────────

def test_filtro_departamento_reduce_estudiantes():
    r_total = client.get("/api/kpis")
    r_filtrado = client.get("/api/kpis?departments=Valle+del+Cauca")
    if r_filtrado.status_code == 200 and r_filtrado.json()["total_estudiantes"] > 0:
        assert r_filtrado.json()["total_estudiantes"] < r_total.json()["total_estudiantes"]


def test_filtro_anio_reduce_tendencias():
    r_todos = client.get("/api/tendencias/global")
    r_filtrado = client.get("/api/tendencias/global?year_start=2020&year_end=2022")
    assert r_filtrado.status_code == 200
    anios = [item["anio"] for item in r_filtrado.json()]
    assert all(a >= 2020 for a in anios)
    assert len(r_filtrado.json()) < len(r_todos.json())


def test_filtro_zona_urbano_devuelve_datos():
    r = client.get("/api/kpis?zones=URBANO")
    assert r.status_code == 200
    data = r.json()
    assert data["total_estudiantes"] > 0


def test_filtro_genero_M_devuelve_datos():
    r = client.get("/api/kpis?genders=M")
    assert r.status_code == 200
    assert r.json()["total_estudiantes"] > 0


def test_filtro_tipo_colegio_publico():
    r = client.get("/api/instituciones/ranking?school_types=Público&top_n=10")
    assert r.status_code == 200
    data = r.json()
    assert len(data) > 0
    for inst in data:
        assert inst["tipo_colegio"] == "Público"


def test_ranking_ordenado_por_promedio_desc():
    r = client.get("/api/instituciones/ranking?top_n=20")
    assert r.status_code == 200
    data = r.json()
    promedios = [d["promedio"] for d in data]
    assert promedios == sorted(promedios, reverse=True)


def test_mejora_year_from_igual_year_to_devuelve_lista_vacia_o_cero_delta():
    """Si from == to, no hay mejora posible."""
    r = client.get("/api/instituciones/mejora?year_from=2018&year_to=2018")
    assert r.status_code == 200
    data = r.json()
    for item in data:
        assert item["delta"] == 0.0


def test_exportar_csv_tiene_filas():
    r = client.get("/api/exportar/csv")
    assert r.status_code == 200
    content = r.text
    lines = [l for l in content.split("\n") if l.strip()]
    assert len(lines) > 1  # al menos header + 1 fila


def test_exportar_excel_tiene_contenido():
    r = client.get("/api/exportar/excel")
    assert r.status_code == 200
    import io
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(r.content))
    assert "datos" in wb.sheetnames
    assert "resumen" in wb.sheetnames
    assert "por_anio" in wb.sheetnames
    ws = wb["datos"]
    assert ws.max_row > 1  # tiene datos


def test_internet_percentiles_coherentes():
    """q1 <= mediana <= q3 para cada grupo."""
    r = client.get("/api/equidad/internet")
    assert r.status_code == 200
    for item in r.json():
        assert item["q1"] <= item["mediana"] <= item["q3"]
        assert item["whisker_low"] <= item["q1"]
        assert item["q3"] <= item["whisker_high"]
