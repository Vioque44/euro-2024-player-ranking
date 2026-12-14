"""Muestra amplia: lotes anotados en el manifiesto, columnas que necesita y paso `porteros`."""
import shutil

import pandas as pd
import pytest

import main
from euro2024 import jugadores, muestra, porteros
from euro2024.datos import lectura, manifiesto
from tests.conftest import tabla_eventos


def _muestra_inventada(carpeta, quitar=("cambio_motivo",), registrar=True):
    """Una competicion de dos partidos en un lote, con los eventos sin las columnas `quitar`."""
    carpeta.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"partido_id": [1, 2], "competicion": 99, "temporada": 1,
                  "fecha": ["2024-01-01", "2024-01-02"]}).to_parquet(
        carpeta / muestra.PARTIDOS, index=False)
    eventos = tabla_eventos([{"tipo": "Pass", "jugador_id": 7, "equipo": "A"}])
    eventos = eventos[[c for c in lectura.columnas_de_eventos() if c not in quitar]]
    nombre = muestra.nombre_de_lote(99, 1, 0)
    eventos.to_parquet(carpeta / f"eventos_{nombre}.parquet", index=False)
    pd.DataFrame({"partido_id": [1], "jugador_id": [7]}).to_parquet(
        carpeta / f"alineaciones_{nombre}.parquet", index=False)
    if registrar:
        muestra.registrar_lote(nombre, carpeta)
    return nombre


def test_un_lote_sin_el_motivo_del_cambio_se_usa_con_un_aviso(tmp_path):
    nombre = _muestra_inventada(tmp_path)
    avisos = []
    assert muestra.comprobar(tmp_path, avisos.append) == [nombre]
    assert len(avisos) == 1 and "cambio_motivo" in avisos[0]
    assert manifiesto.entrada(tmp_path, f"lote {nombre}")["faltan"] == ["cambio_motivo"]


def test_un_lote_sin_una_columna_que_se_usa_es_un_error(tmp_path):
    _muestra_inventada(tmp_path, quitar=("cambio_motivo", "pase_altura"))
    with pytest.raises(muestra.ErrorMuestra, match="pase_altura"):
        muestra.comprobar(tmp_path, avisar=None)


def test_un_lote_sin_anotar_o_cambiado_es_un_error(tmp_path):
    nombre = _muestra_inventada(tmp_path, registrar=False)
    with pytest.raises(muestra.ErrorMuestra, match="--adoptar-muestra"):
        muestra.comprobar(tmp_path, avisar=None)
    # adoptarlo lo anota con una nota, una sola vez
    assert muestra.adoptar_lotes(tmp_path, avisar=None) == [nombre]
    assert "adoptado" in manifiesto.entrada(tmp_path, f"lote {nombre}")["nota"]
    assert muestra.adoptar_lotes(tmp_path, avisar=None) == []
    assert muestra.lote_hecho(nombre, tmp_path)
    pd.DataFrame({"partido_id": [1], "jugador_id": [8]}).to_parquet(
        tmp_path / f"alineaciones_{nombre}.parquet", index=False)
    with pytest.raises(muestra.ErrorMuestra, match="han cambiado"):
        muestra.comprobar(tmp_path, avisar=None)


class _GrupoEnSerie:
    """Sustituye al grupo de procesos: aplica la funcion uno a uno."""
    map = staticmethod(map)


@pytest.fixture
def competicion_inventada(tmp_path, monkeypatch):
    """Una competicion de tres partidos, en lotes de dos, con un procesador de partidos que
    no lee ningun fichero y anota a quien procesa."""
    pd.DataFrame({"partido_id": [1, 2, 3], "competicion": 99, "temporada": 1,
                  "fecha": "2024-01-01"}).to_parquet(tmp_path / muestra.PARTIDOS, index=False)
    monkeypatch.setattr(muestra, "LOTE", 2)
    procesados = []

    def procesar(partido_id):
        procesados.append(int(partido_id))
        eventos = tabla_eventos([{"tipo": "Pass", "jugador_id": 7, "partido_id": partido_id}])
        return (eventos[lectura.columnas_de_eventos()],
                pd.DataFrame({"partido_id": [partido_id], "jugador_id": [7]}))

    monkeypatch.setattr(muestra, "procesar_partido", procesar)
    return tmp_path, procesados


def test_los_lotes_hechos_se_anotan_y_no_se_rehacen(competicion_inventada):
    carpeta, procesados = competicion_inventada
    muestra.procesar_competicion(99, 1, _GrupoEnSerie(), avisar=None, carpeta=carpeta)
    assert procesados == [1, 2, 3]
    assert muestra.comprobar(carpeta, avisar=None) == ["99_1_00", "99_1_01"]
    assert not list(carpeta.glob("*.parcial"))
    muestra.procesar_competicion(99, 1, _GrupoEnSerie(), avisar=None, carpeta=carpeta)
    assert procesados == [1, 2, 3]
    muestra.procesar_competicion(99, 1, _GrupoEnSerie(), avisar=None, carpeta=carpeta,
                                 rehacer=True)
    assert procesados == [1, 2, 3, 1, 2, 3]


def test_solo_se_borran_los_originales_de_lotes_hechos(competicion_inventada, tmp_path_factory):
    carpeta, _ = competicion_inventada
    statsbomb = tmp_path_factory.mktemp("statsbomb")
    for subcarpeta in ("events", "lineups"):
        (statsbomb / subcarpeta).mkdir()
        for partido_id in (1, 2, 3):
            (statsbomb / subcarpeta / f"{partido_id}.json").write_text("[]", encoding="utf-8")
    # sin lotes hechos no se borra nada
    assert muestra.borrar_originales(avisar=None, carpeta=carpeta, statsbomb=statsbomb) == 0
    muestra.procesar_competicion(99, 1, _GrupoEnSerie(), avisar=None, carpeta=carpeta)
    # la competicion que se conserva no pierde nada
    assert muestra.borrar_originales(conservar=((99, 1),), avisar=None, carpeta=carpeta,
                                     statsbomb=statsbomb) == 0
    assert muestra.borrar_originales(avisar=None, carpeta=carpeta, statsbomb=statsbomb) == 6
    assert not list(statsbomb.rglob("*.json"))


def test_falta_la_muestra(tmp_path):
    with pytest.raises(muestra.ErrorMuestra, match="--paso muestra"):
        muestra.comprobar(tmp_path, avisar=None)
    with pytest.raises(muestra.ErrorMuestra, match="--paso porteros"):
        muestra.jugador_partido(tmp_path)


def test_la_huella_de_la_muestra_cambia_si_cambia_un_lote(tmp_path):
    nombre = _muestra_inventada(tmp_path)
    antes = muestra.huella_de_la_muestra(tmp_path)
    pd.DataFrame({"partido_id": [2], "jugador_id": [7]}).to_parquet(
        tmp_path / f"alineaciones_{nombre}.parquet", index=False)
    muestra.registrar_lote(nombre, tmp_path)
    assert muestra.huella_de_la_muestra(tmp_path) != antes


@pytest.mark.datos
@pytest.mark.invariante
def test_el_motivo_del_cambio_no_cambia_lo_que_se_calcula_con_la_muestra(eventos, alineaciones):
    """Lo que se calcula con la muestra da lo mismo sin `cambio_motivo` (SOLO_DEL_TORNEO)."""
    sin = eventos.drop(columns=list(muestra.SOLO_DEL_TORNEO))
    pd.testing.assert_frame_equal(jugadores.partido_jugador(sin, alineaciones),
                                  jugadores.partido_jugador(eventos, alineaciones))
    for con_motivo, sin_motivo in zip(porteros.extraer(eventos, 55, 282),
                                      porteros.extraer(sin, 55, 282)):
        pd.testing.assert_frame_equal(con_motivo, sin_motivo)


@pytest.mark.datos
@pytest.mark.invariante
def test_el_paso_porteros_en_una_carpeta_aparte(tmp_path):
    """El paso `porteros` con una competicion de la muestra (la Copa America 2024) en una
    carpeta temporal: deja sus tablas anotadas y, salvo las columnas del modelo de paradas,
    las estadisticas de esa competicion son las de la muestra completa."""
    competicion, temporada = 223, 282
    nombre = muestra.nombre_de_lote(competicion, temporada, 0)
    origen = muestra.CARPETA
    if not (origen / f"eventos_{nombre}.parquet").exists():
        pytest.skip("falta la muestra amplia: python main.py --paso muestra")
    for fichero in muestra.ficheros_de_lote(nombre):
        shutil.copy(origen / fichero, tmp_path / fichero)
    partidos = pd.read_parquet(origen / muestra.PARTIDOS)
    partidos[(partidos["competicion"] == competicion)
             & (partidos["temporada"] == temporada)].to_parquet(tmp_path / muestra.PARTIDOS,
                                                                index=False)
    muestra.registrar_lote(nombre, tmp_path)
    rutas = main.Rutas(muestra=tmp_path, intermedio=tmp_path / "intermedio",
                       salidas=tmp_path / "salidas")
    main.paso_porteros(rutas, avisar=lambda *_: None)

    assert main.vigente("porteros", rutas)
    _, calidad = muestra.de_porteros(tmp_path)
    assert calidad["tiros"] > 100
    suya = muestra.jugador_partido(tmp_path)
    completa = muestra.jugador_partido()
    completa = completa[(completa["competicion"] == competicion)
                        & (completa["temporada"] == temporada)].reset_index(drop=True)
    comunes = [c for c in completa.columns if c not in porteros.COLUMNAS]
    pd.testing.assert_frame_equal(suya[comunes], completa[comunes])
    # cambiar un lote deja las tablas de porteros desfasadas
    pd.read_parquet(tmp_path / f"alineaciones_{nombre}.parquet").iloc[:-1].to_parquet(
        tmp_path / f"alineaciones_{nombre}.parquet", index=False)
    muestra.registrar_lote(nombre, tmp_path)
    assert not main.vigente("porteros", rutas)
