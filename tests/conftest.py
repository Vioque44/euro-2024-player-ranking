"""Datos compartidos por las pruebas.

Las pruebas marcadas con `datos` usan los ficheros reales de la Eurocopa 2024 y se omiten
si falta alguno de los que leen (`requiere`). El resto usa partidos y jugadores inventados,
para comprobar cada definicion sin depender de la descarga. Ninguna prueba sale a la red:
`requests.get` esta bloqueado para toda la suite.
"""
from pathlib import Path

import pandas as pd
import pytest
import requests

from euro2024 import ajuste, indice, mercado, muestra
from euro2024.configuracion import COMPETICION, STATSBOMB, TEMPORADA
from euro2024.datos import lectura, transfermarkt
from euro2024.jugadores import COMBINADAS, PORCENTAJES, tabla_jugadores
from euro2024.plantillas import PLANTILLAS, sentido

# lo que lee el cruce con Transfermarkt
TABLAS_DE_MERCADO = [*(transfermarkt.CARPETA / transfermarkt.fichero(t)
                       for t in transfermarkt.TABLAS), transfermarkt.REGISTRO, mercado.A_MANO]


def requiere(*rutas, como="python main.py --paso datos"):
    """Omite la prueba si falta cualquiera de las rutas que lee."""
    faltan = [str(r) for r in rutas if not Path(r).exists()]
    if faltan:
        pytest.skip(f"faltan {', '.join(faltan)}: {como}")


def _sin_red(*_, **__):
    raise AssertionError("las pruebas no deben salir a la red")


@pytest.fixture(scope="session", autouse=True)
def sin_red():
    with pytest.MonkeyPatch.context() as parche:
        parche.setattr(requests, "get", _sin_red)
        parche.setattr(requests.Session, "request", _sin_red)
        yield


def _ids_descargados():
    indice_ = STATSBOMB / "matches" / str(COMPETICION) / f"{TEMPORADA}.json"
    if not indice_.exists():
        return []
    ids = [p["match_id"] for p in lectura.leer_json(indice_.relative_to(STATSBOMB))]
    completos = all((STATSBOMB / carpeta / f"{i}.json").exists()
                    for i in ids for carpeta in ("events", "lineups"))
    return ids if completos else []


@pytest.fixture(scope="session")
def ids():
    encontrados = _ids_descargados()
    if not encontrados:
        pytest.skip("faltan los eventos o las alineaciones del torneo: python main.py --paso datos")
    return sorted(encontrados)


@pytest.fixture(scope="session")
def eventos(ids):
    return lectura.eventos(ids)


@pytest.fixture(scope="session")
def alineaciones(ids):
    return lectura.alineaciones(ids)


@pytest.fixture(scope="session")
def de_porteros():
    """Las tablas del modelo de paradas, como las usa main.py para la tabla de jugadores."""
    requiere(*(muestra.CARPETA / f for f in muestra.PORTEROS), como="python main.py --paso porteros")
    return muestra.de_porteros()[0]


@pytest.fixture(scope="session")
def del_torneo(eventos, alineaciones, de_porteros):
    """La tabla de jugadores y la de cada jugador en cada partido y puesto, como en main.py:
    con las paradas del modelo propio."""
    return tabla_jugadores(eventos, alineaciones, de_porteros)


@pytest.fixture(scope="session")
def jugadores(del_torneo):
    return del_torneo[0]


@pytest.fixture(scope="session")
def jugador_partido(del_torneo):
    return del_torneo[1]


@pytest.fixture(scope="session")
def muestra_amplia():
    requiere(muestra.CARPETA / muestra.TABLA_COMPLETA, muestra.CARPETA / muestra.PORTEROS[2],
             como="python main.py --paso porteros")
    return muestra.jugador_partido()


@pytest.fixture(scope="session")
def resultado(jugadores, jugador_partido):
    """El ranking del torneo, calculado como en main.py."""
    ranking, notas, otros = indice.calcular(jugadores, jugador_partido)
    return {"ranking": ranking, "notas": notas, "otros": otros}


@pytest.fixture(scope="session")
def mercado_del_torneo(jugadores):
    """Cruce con Transfermarkt y valores de los jugadores del torneo."""
    requiere(*TABLAS_DE_MERCADO, como="python main.py --paso mercado")
    return mercado.tabla(jugadores)


COLUMNAS_EVENTO = list(lectura.COLUMNAS.values()) + ["partido_id", "t"] + [
    c for destinos in lectura.COORDENADAS.values() for c in destinos]


def evento(**campos):
    """Un evento inventado: todos los campos vacios salvo los que se indican."""
    fila = {c: None for c in COLUMNAS_EVENTO if c not in lectura.COORDENADAS}
    fila.update({c: False for c in lectura.BOOLEANAS})
    fila.update({"partido_id": 1, "periodo": 1, "t": 0.0, "posesion": 1,
                 "posicion": "Center Forward"})
    fila.update(campos)
    return fila


def columnas_de_conteo():
    """Columnas de la tabla por partido de las que salen todas las metricas de las plantillas."""
    columnas = set()
    for suman, restan in COMBINADAS.values():
        columnas |= {*suman, *restan}
    for numerador, denominador in PORCENTAJES.values():
        columnas |= {numerador, *denominador}
    for grupo in PLANTILLAS:
        for metrica in indice.metricas(grupo):
            columna, _ = sentido(metrica)
            # la metrica y, si es de volumen con balon, su version a igualdad de posesion
            for medida in (columna, ajuste.a_igualdad_de_posesion(columna)):
                if medida and medida.endswith("_90"):
                    columnas.add(medida[:-3])
    return sorted(columnas - set(COMBINADAS))


def tabla_eventos(filas):
    tabla = pd.DataFrame([evento(**f) for f in filas])
    tabla["indice"] = range(1, len(tabla) + 1)
    tabla["id"] = tabla["id"].fillna(tabla["indice"].astype(str))
    numericas = ["x", "y", "pase_fin_x", "pase_fin_y", "conduccion_fin_x", "conduccion_fin_y",
                 "tiro_xg", "pase_longitud", "t"]
    tabla[numericas] = tabla[numericas].astype(float)
    return tabla
