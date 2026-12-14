"""Datos de entrada: descarga validada de Transfermarkt y huellas de los ficheros usados."""
import gzip

import pytest

from euro2024.configuracion import STATSBOMB
from euro2024.datos import descarga, transfermarkt
from tests.conftest import TABLAS_DE_MERCADO, requiere


class _Respuesta:
    def __init__(self, contenido, estado=200):
        self.content, self.status_code = contenido, estado

    def raise_for_status(self):
        pass


@pytest.fixture
def servidor(monkeypatch):
    """Sustituye la red: cada peticion devuelve el contenido que fije la prueba, sin esperas
    entre intentos."""
    peticiones = []
    respuesta = {}

    def get(url, timeout):
        peticiones.append(url)
        return _Respuesta(respuesta["contenido"])

    monkeypatch.setattr(descarga.requests, "get", get)
    monkeypatch.setattr(descarga.time, "sleep", lambda _: None)
    return respuesta, peticiones


def _players(filas=3):
    cabecera = ",".join(transfermarkt.COLUMNAS["players"])
    cuerpo = "".join(f"\n{i},Jugador {i},Spain,2000-01-01,Attack,Centre-Forward,2025,{i}"
                     for i in range(filas))
    return gzip.compress((cabecera + cuerpo + "\n").encode("utf-8"))


def test_una_descarga_truncada_falla_y_no_queda_en_disco(servidor, tmp_path):
    respuesta, peticiones = servidor
    respuesta["contenido"] = _players()[:-20]
    with pytest.raises(descarga.ErrorDescarga, match="gzip completo"):
        transfermarkt.descargar("players", tmp_path, url_base="http://falsa")
    assert len(peticiones) == descarga.REINTENTOS
    assert list(tmp_path.iterdir()) == []


def test_una_tabla_sin_las_columnas_que_se_usan_no_se_acepta(servidor, tmp_path):
    respuesta, _ = servidor
    respuesta["contenido"] = gzip.compress(b"player_id,name\n1,Uno\n")
    with pytest.raises(descarga.ErrorDescarga, match="faltan columnas"):
        transfermarkt.descargar("players", tmp_path, url_base="http://falsa")
    assert list(tmp_path.iterdir()) == []


def test_solo_se_lee_la_tabla_registrada(servidor, tmp_path):
    respuesta, _ = servidor
    respuesta["contenido"] = _players()
    registro = tmp_path / "registro.csv"
    carpeta = tmp_path / "tm"
    transfermarkt.descargar("players", carpeta, url_base="http://falsa")
    with pytest.raises(transfermarkt.ErrorTransfermarkt, match="falta el registro"):
        transfermarkt.leer("players", carpeta, registro)
    transfermarkt.registrar(carpeta, registro, tablas=["players"])
    assert len(transfermarkt.leer("players", carpeta, registro)) == 3
    # otra version de la tabla en disco: error claro, no otro resultado
    (carpeta / "players.csv.gz").write_bytes(_players(4))
    with pytest.raises(transfermarkt.ErrorTransfermarkt, match="no es el registrado"):
        transfermarkt.leer("players", carpeta, registro)


def test_una_descarga_de_statsbomb_truncada_no_queda_en_disco(servidor, tmp_path):
    respuesta, _ = servidor
    respuesta["contenido"] = b'[{"id": 1}, {"id": '
    with pytest.raises(descarga.ErrorDescarga):
        descarga.descargar("events/1.json", tmp_path, url_base="http://falsa")
    assert not (tmp_path / "events" / "1.json").exists()
    respuesta["contenido"] = b'[{"id": 1}]'
    assert descarga.descargar("events/1.json", tmp_path, url_base="http://falsa").exists()


@pytest.mark.datos
@pytest.mark.invariante
def test_las_tablas_de_transfermarkt_son_las_registradas():
    requiere(*TABLAS_DE_MERCADO, como="python main.py --paso mercado")
    for tabla in transfermarkt.TABLAS:
        transfermarkt.comprobar(tabla)


@pytest.mark.datos
@pytest.mark.invariante
def test_los_json_de_statsbomb_son_los_registrados(ids):
    """Los ficheros de StatsBomb en disco son los registrados en
    data/referencia/manifiesto_statsbomb.csv, y el registro es la lista que usa el proyecto."""
    requiere(*(STATSBOMB / f for f in descarga.manifiesto.leer_registro(descarga.REGISTRO)))
    registrados = descarga.manifiesto.leer_registro(descarga.REGISTRO)
    assert sorted(registrados) == sorted(descarga.usados())
    assert descarga.manifiesto.comprobar_ficheros(STATSBOMB, descarga.REGISTRO) == []
