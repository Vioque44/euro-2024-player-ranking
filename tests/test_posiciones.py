"""Grupo de posicion de cada jugador."""
import pandas as pd
import pytest

from euro2024 import minutos, posiciones
from euro2024.configuracion import (
    CENTRAL_DE_CUATRO,
    CENTRAL_DE_TRES,
    GRUPO_DE_POSICION,
    GRUPOS,
    MINUTOS_MINIMOS,
    SUBROL_DE_POSICION,
)
from tests.conftest import tabla_eventos


def test_todos_los_grupos_estan_declarados():
    assert set(GRUPO_DE_POSICION.values()) == set(GRUPOS)
    sin_subrol = set(GRUPO_DE_POSICION) - set(SUBROL_DE_POSICION)
    assert {GRUPO_DE_POSICION[p] for p in sin_subrol} == {"Central"}


def _tiempo_inventado(filas, cambio=None, motivos=None):
    """Partido con prorroga de duracion reglamentaria exacta y las alineaciones dadas como
    (jugador, posicion, desde, periodo)."""
    eventos = [{"tipo": "Half End", "periodo": p, "t": d * 60.0}
               for p, d in ((1, 45), (2, 45), (3, 15), (4, 15))]
    if cambio:
        eventos.append({"tipo": "Substitution", "periodo": cambio[0], "t": cambio[1] * 60.0,
                        "jugador_id": cambio[2], "cambio_entra_id": cambio[3]})
    eventos = tabla_eventos(eventos)
    for columna in ("jugador_id", "cambio_entra_id"):
        eventos[columna] = eventos[columna].astype("Int64")
    alineaciones = pd.DataFrame(filas, columns=["jugador_id", "posicion", "desde",
                                                "periodo_desde"])
    alineaciones.insert(0, "partido_id", 1)
    alineaciones.insert(1, "equipo", "A")
    if motivos:
        alineaciones["motivo_inicio"] = motivos
    tramos = minutos.tramos_en_campo(eventos, alineaciones)
    return posiciones.tiempo_por_posicion(alineaciones, tramos,
                                          minutos.duracion_periodos(eventos))


def test_tiempo_por_posicion_con_tramos_desordenados():
    """En los partidos con prorroga los tramos vienen ordenados como texto ("116:53" antes
    que "64:39") y con la hora de fin cambiada. Cada tramo acaba donde empieza el
    siguiente, y el tiempo por posicion suma el tiempo en el campo."""
    tiempo = _tiempo_inventado([
        (7, "Right Wing", "00:00", 1),
        (7, "Left Wing", "116:53", 4),
        (7, "Right Wing", "64:39", 2),
        (7, "Center Attacking Midfield", "88:39", 2),
        (2, "Left Back", "00:00", 1),             # sustituido en el 60
        (3, "Left Wing Back", "60:00", 2),        # entra por el 2 y cambia de puesto en el 100
        (3, "Left Midfield", "100:00", 3),
    ], cambio=(2, 15.0, 2, 3))
    por_posicion = tiempo.set_index(["jugador_id", "posicion"])["minutos"]
    assert por_posicion[(7, "Right Wing")] == pytest.approx(88 + 39 / 60)
    assert por_posicion[(7, "Center Attacking Midfield")] == pytest.approx(28 + 14 / 60)
    assert por_posicion[(7, "Left Wing")] == pytest.approx(3 + 7 / 60)
    assert por_posicion[7].sum() == pytest.approx(120.0)
    assert por_posicion[(2, "Left Back")] == pytest.approx(60.0)
    assert por_posicion[(3, "Left Wing Back")] == pytest.approx(40.0)
    assert por_posicion[(3, "Left Midfield")] == pytest.approx(20.0)
    principal = posiciones.grupo_principal(tiempo).set_index("jugador_id")
    assert principal.loc[7, "grupo"] == "Mediapunta/Extremo"
    assert principal.loc[7, "subrol"] == "Extremo"
    assert principal.loc[3, "grupo"] == "Lateral" and principal.loc[3, "subrol"] == "Carrilero"
    assert principal.loc[3, "cuota_grupo"] == pytest.approx(40 / 60)


def test_suplente_que_entra_a_la_vez_que_un_cambio_tactico():
    """Sus dos tramos empiezan a la misma hora: la posicion del sustituido y la que pasa a
    ocupar. El tiempo es de la segunda, venga en el orden que venga en el fichero."""
    tiempo = _tiempo_inventado(
        [(2, "Center Forward", "00:00", 1),
         (3, "Right Center Back", "60:00", 2),      # la que ocupa de verdad
         (3, "Center Forward", "60:00", 2)],        # la del sustituido
        cambio=(2, 15.0, 2, 3),
        motivos=["Starting XI", "Tactical Shift", "Substitution - On (Tactical)"])
    del_suplente = tiempo[tiempo["jugador_id"] == 3]
    assert del_suplente["posicion"].tolist() == ["Right Center Back"]
    assert del_suplente["minutos"].iloc[0] == pytest.approx(60.0)


def test_subrol_de_los_centrales():
    de_tres = _tiempo_inventado([(4, "Right Center Back", "00:00", 1),
                                 (5, "Center Back", "00:00", 1),
                                 (6, "Left Center Back", "00:00", 1)])
    assert set(de_tres["subrol"]) == {CENTRAL_DE_TRES}
    de_cuatro = _tiempo_inventado([(4, "Right Center Back", "00:00", 1),
                                   (6, "Left Center Back", "00:00", 1)])
    assert set(de_cuatro["subrol"]) == {CENTRAL_DE_CUATRO}


@pytest.mark.datos
@pytest.mark.invariante
def test_el_tiempo_por_posicion_suma_los_minutos(eventos, alineaciones):
    """Tambien en los cinco partidos con prorroga, donde antes se duplicaba."""
    tramos = minutos.tramos_en_campo(eventos, alineaciones)
    duraciones = minutos.duracion_periodos(eventos)
    tiempo = posiciones.tiempo_por_posicion(alineaciones, tramos, duraciones)
    claves = ["partido_id", "jugador_id"]
    por_posicion = tiempo.groupby(claves)["minutos"].sum()
    jugados = minutos.minutos_por_partido(tramos, duraciones).set_index(claves)["minutos"]
    assert len(por_posicion) == len(jugados)
    assert (por_posicion - jugados).abs().max() < 1e-6
    assert tiempo["subrol"].notna().all()


@pytest.mark.datos
@pytest.mark.invariante
def test_todas_las_posiciones_tienen_grupo(alineaciones):
    assert set(alineaciones["posicion"]) <= set(GRUPO_DE_POSICION)


@pytest.mark.datos
@pytest.mark.hecho_externo
def test_grupos_de_jugadores_conocidos(jugadores):
    grupo = jugadores.set_index("nombre")["grupo"]
    esperado = {
        "Giorgi Mamardashvili": "Portero", "Pepe": "Central", "Marc Cucurella": "Lateral",
        "Rodri": "Centrocampista", "Toni Kroos": "Centrocampista",
        "Lamine Yamal": "Mediapunta/Extremo", "Daniel Olmo": "Mediapunta/Extremo",
        "Harry Kane": "Delantero",
    }
    for nombre, valor in esperado.items():
        assert grupo[nombre] == valor, nombre


@pytest.mark.datos
@pytest.mark.invariante
def test_la_cuota_del_puesto_principal_es_una_proporcion(jugadores):
    assert jugadores["cuota_grupo"].between(0, 1 + 1e-9).all()


@pytest.mark.datos
@pytest.mark.instantanea
def test_cada_grupo_tiene_poblacion_suficiente(jugadores):
    elegibles = jugadores[jugadores["minutos"] >= MINUTOS_MINIMOS]
    por_grupo = elegibles["grupo"].value_counts()
    assert set(por_grupo.index) == set(GRUPOS)
    assert por_grupo.min() >= 15


@pytest.mark.datos
@pytest.mark.instantanea
def test_cuota_de_los_que_reparten_el_torneo_entre_dos_puestos(jugadores):
    """Mbappe jugo de delantero poco mas de la mitad de su torneo y Palhinha casi todo el
    suyo de centrocampista. Con las horas de las alineaciones salian 0,585 y 0,871."""
    cuota = jugadores.set_index("nombre")["cuota_grupo"]
    assert cuota["Kylian Mbappé"] == pytest.approx(0.516, abs=0.01)
    assert cuota["João Palhinha"] == pytest.approx(0.987, abs=0.01)
