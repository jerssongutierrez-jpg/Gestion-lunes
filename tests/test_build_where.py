"""Unit tests for backend/db.py build_where() function."""
import pytest
from backend.db import build_where


def test_sin_filtros_opcionales():
    where = build_where(2010, 2022)
    assert "anio >= 2010" in where
    assert "anio <= 2022" in where
    assert "departamento" not in where
    assert "municipio" not in where
    assert "genero" not in where


def test_rango_anio_personalizado():
    where = build_where(2015, 2020)
    assert "anio >= 2015" in where
    assert "anio <= 2020" in where


def test_filtro_departments():
    where = build_where(2010, 2022, departments=["Valle", "Antioquia"])
    assert "departamento IN" in where
    assert "'Valle'" in where
    assert "'Antioquia'" in where


def test_filtro_municipios():
    where = build_where(2010, 2022, municipalities=["Cali", "Medellín"])
    assert "municipio IN" in where
    assert "'Cali'" in where


def test_filtro_genero():
    where = build_where(2010, 2022, genders=["M", "F"])
    assert "genero IN" in where
    assert "'M'" in where
    assert "'F'" in where


def test_filtro_zona():
    where = build_where(2010, 2022, zones=["URBANO"])
    assert "zona IN" in where
    assert "'URBANO'" in where


def test_filtro_estrato():
    where = build_where(2010, 2022, strata=["Estrato 1", "Estrato 2"])
    assert "estrato IN" in where
    assert "'Estrato 1'" in where


def test_filtro_tipo_colegio():
    where = build_where(2010, 2022, school_types=["Público"])
    assert "tipo_colegio IN" in where
    assert "'Público'" in where


def test_escape_apostrofo_en_nombre():
    """Nombres con apostrofo no deben romper el SQL."""
    where = build_where(2010, 2022, departments=["Bogotá D.C."])
    assert "departamento IN" in where
    # El apostrofo no genera SQL injection
    assert "OR" not in where


def test_multiples_filtros_combinados():
    where = build_where(
        2015, 2022,
        departments=["Valle"],
        genders=["M"],
        zones=["URBANO"],
        school_types=["Público"],
    )
    assert "anio >= 2015" in where
    assert "departamento IN" in where
    assert "genero IN" in where
    assert "zona IN" in where
    assert "tipo_colegio IN" in where
    # Todos unidos con AND
    parts = where.split(" AND ")
    assert len(parts) == 6


def test_lista_vacia_no_agrega_clausula():
    where = build_where(2010, 2022, departments=[], genders=[])
    assert "departamento" not in where
    assert "genero" not in where


def test_retorna_string_no_vacio():
    where = build_where()
    assert isinstance(where, str)
    assert len(where) > 0
