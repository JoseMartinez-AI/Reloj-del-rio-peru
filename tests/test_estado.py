"""Prueba la regla en una base temporal; nunca toca la base de trabajo."""

import os
from datetime import date, timedelta
from pathlib import Path

import psycopg
import pytest
import yaml

from reloj.config import Ajustes

RAIZ = Path(__file__).parents[1]
U = yaml.safe_load((RAIZ / "config/umbrales_apriori.yaml").read_text(encoding="utf-8"))
PIXELES = U["observacion"]["min_pixeles_agua"]
VENTANA = U["referencia"]["ventana_dias_hacia_atras"]
BRECHA = U["regla"]["separacion_maxima_dias"]
D0 = date(2026, 7, 10)


def test_puerto_predeterminado(monkeypatch):
    monkeypatch.delenv("DB_PORT", raising=False)
    assert Ajustes(_env_file=None, password="test").port == 5433


@pytest.fixture(scope="session")
def base():
    ajustes, nombre = Ajustes(), f"reloj_test_{os.getpid()}"
    with psycopg.connect(**ajustes.conexion(), autocommit=True) as admin:
        admin.execute(f"CREATE DATABASE {nombre} ENCODING 'UTF8' TEMPLATE template0")
        try:
            with psycopg.connect(**ajustes.conexion(nombre), autocommit=True) as c:
                for archivo in sorted((RAIZ / "sql").glob("*.sql")):
                    c.execute(archivo.read_text(encoding="utf-8"))
            yield ajustes.conexion(nombre)
        finally:
            admin.execute(f"DROP DATABASE {nombre} WITH (FORCE)")


@pytest.fixture
def db(base):
    with psycopg.connect(**base) as c:
        c.execute(
            """INSERT INTO silver.tramo(id, codigo, tipo, corredor, eje)
               SELECT id, codigo, tipo,
                      ST_GeomFromText('POLYGON((0 0,1 0,1 1,0 0))', 32719),
                      ST_GeomFromText('LINESTRING(0 0,1 1)', 32719)
               FROM (VALUES (1,'MAL_01','estudio'), (2,'CTRL_01','control'))
                    AS t(id, codigo, tipo)"""
        )
        yield c
        c.rollback()


def obs(c, tramo, fecha, indice, pixeles=100, escena="A", inusual=False):
    eid = f"{escena}-{tramo}-{fecha}"
    c.execute(
        "INSERT INTO bronze.escena(id, fecha, sensor, ruta) VALUES (%s,%s,'S2','x')",
        (eid, fecha),
    )
    c.execute(
        "INSERT INTO silver.observacion VALUES (%s,%s,%s,%s,%s)",
        (tramo, eid, fecha, indice, pixeles),
    )
    c.execute(
        """INSERT INTO silver.lluvia(tramo_id, fecha, inusual) VALUES (%s,%s,%s)
           ON CONFLICT DO NOTHING""",
        (tramo, fecha, inusual),
    )


def par(c, fecha, **extra):
    obs(c, 1, fecha, 0.3, **extra)
    obs(c, 2, fecha, 0.1)


def estados(c):
    filas = c.execute("SELECT fecha, estado FROM gold.estado_tramo ORDER BY fecha")
    return dict(filas.fetchall())


@pytest.mark.parametrize(
    "dias, esperado", [(BRECHA, "fuera de hora"), (BRECHA + 1, "por confirmar")]
)
def test_separacion_maxima(db, dias, esperado):
    par(db, D0)
    par(db, D0 + timedelta(dias))
    assert estados(db) == {D0: "por confirmar", D0 + timedelta(dias): esperado}


def test_lluvia_inusual(db):
    par(db, D0)
    par(db, D0 + timedelta(10), inusual=True)
    assert estados(db)[D0 + timedelta(10)] == "por confirmar"


def test_control_futuro_no_cuenta(db):
    obs(db, 1, D0, 0.3)
    obs(db, 2, D0 + timedelta(1), 0.1)
    assert estados(db)[D0] == "sin datos"


def test_control_fuera_de_ventana(db):
    obs(db, 2, D0 - timedelta(VENTANA + 1), 0.1)
    obs(db, 1, D0, 0.3)
    assert estados(db)[D0] == "sin datos"


def test_dos_tiles_del_mismo_dia_cuentan_una_vez(db):
    par(db, D0)
    obs(db, 1, D0, 0.3, escena="B")
    assert estados(db) == {D0: "por confirmar"}


def test_pocos_pixeles_no_generan_fila(db):
    par(db, D0, pixeles=PIXELES - 1)
    assert estados(db) == {}


def test_un_dato_posterior_no_cambia_el_pasado(db):
    par(db, D0)
    antes = estados(db)[D0]
    par(db, D0 + timedelta(5))
    assert estados(db)[D0] == antes
