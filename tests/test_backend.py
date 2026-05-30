"""
Integration tests for the FastAPI backend.
Run from project root: pytest tests/test_backend.py -v
Server must NOT be running — tests use FastAPI's TestClient directly.
"""
import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_kpis_default():
    r = client.get("/api/kpis")
    assert r.status_code == 200
    data = r.json()
    assert data["total_estudiantes"] > 1_000_000
    assert data["anio_min"] == 2010
    assert data["anio_max"] == 2022
    assert data["total_instituciones"] > 1000
    if data["promedio_global"] is not None:
        assert 100 < data["promedio_global"] < 500


def test_kpis_filtered():
    r = client.get("/api/kpis?year_start=2018&year_end=2020")
    assert r.status_code == 200
    data = r.json()
    assert data["anio_min"] >= 2018
    assert data["anio_max"] <= 2020
    assert data["total_estudiantes"] < 5_000_000


def test_filtros_opciones():
    r = client.get("/api/filtros/opciones")
    assert r.status_code == 200
    data = r.json()
    assert len(data["departments"]) >= 30
    assert 2010 in data["years"]
    assert 2022 in data["years"]
    assert "M" in data["genders"] or "F" in data["genders"]
    assert len(data["strata"]) >= 2


def test_tendencias_global():
    r = client.get("/api/tendencias/global")
    assert r.status_code == 200
    data = r.json()
    assert len(data) >= 5
    for item in data:
        assert "anio" in item and "promedio" in item
        assert item["anio"] >= 2014
        assert 100 < item["promedio"] < 500


def test_tendencias_por_area():
    r = client.get("/api/tendencias/por-area")
    assert r.status_code == 200
    data = r.json()
    areas = {item["area"] for item in data}
    assert "matematicas" in areas
    assert "lectura" in areas
    assert "ingles" in areas


def test_geografia_departamentos():
    r = client.get("/api/geografia/departamentos")
    assert r.status_code == 200
    data = r.json()
    assert len(data) >= 30
    promedios = [d["promedio"] for d in data]
    assert promedios == sorted(promedios, reverse=True)


def test_instituciones_ranking():
    r = client.get("/api/instituciones/ranking?top_n=10")
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 10
    for item in data:
        assert "nombre" in item
        assert "promedio" in item
        assert "tipo_colegio" in item


def test_instituciones_comparar_not_found():
    r = client.get("/api/instituciones/comparar/INSTITUCION_QUE_NO_EXISTE_XYZ_123")
    assert r.status_code == 404


def test_instituciones_mejora():
    r = client.get("/api/instituciones/mejora?year_from=2014&year_to=2022")
    assert r.status_code == 200
    data = r.json()
    assert len(data) <= 20
    for item in data:
        assert "nombre" in item
        assert "delta" in item


def test_areas_promedios():
    r = client.get("/api/areas/promedios")
    assert r.status_code == 200
    data = r.json()
    areas = {d["area"] for d in data}
    assert "global" in areas
    assert "matematicas" in areas


def test_areas_varianza():
    r = client.get("/api/areas/varianza")
    assert r.status_code == 200
    data = r.json()
    assert len(data) > 0
    for item in data:
        assert "area" in item
        assert "varianza" in item


def test_equidad_genero():
    r = client.get("/api/equidad/genero")
    assert r.status_code == 200
    data = r.json()
    assert len(data) > 0
    for item in data:
        assert item["anio"] >= 2014
        assert item["genero"] is not None


def test_equidad_internet():
    r = client.get("/api/equidad/internet")
    assert r.status_code == 200
    data = r.json()
    assert len(data) >= 1
    for item in data:
        assert "mediana" in item
        assert "q1" in item
        assert "q3" in item


def test_equidad_educacion_padre():
    r = client.get("/api/equidad/educacion-padre")
    assert r.status_code == 200
    data = r.json()
    assert len(data) > 0
    for item in data:
        assert "nivel" in item
        assert "promedio" in item
        assert "n" in item


def test_modelo_proyeccion():
    r = client.get("/api/modelo/proyeccion")
    assert r.status_code == 200
    data = r.json()
    assert "historico" in data
    assert "proyeccion" in data
    assert "metricas" in data
    assert "pred_2026" in data
    assert len(data["proyeccion"]) == 4
    assert 150 < data["pred_2026"] < 400


def test_exportar_csv_headers():
    r = client.get("/api/exportar/csv")
    assert r.status_code == 200
    assert "text/csv" in r.headers["content-type"]


def test_exportar_excel_headers():
    r = client.get("/api/exportar/excel")
    assert r.status_code == 200
    assert "spreadsheetml" in r.headers["content-type"]


def test_exportar_pdf_headers():
    r = client.get("/api/exportar/pdf")
    assert r.status_code == 200
    assert "application/pdf" in r.headers["content-type"]
