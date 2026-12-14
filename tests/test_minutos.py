"""Minutos jugados: reconstruccion desde los eventos y escala nominal."""
import pandas as pd
import pytest

from euro2024 import minutos
from tests.conftest import tabla_eventos


def _partido_inventado():
    """Dos partes de 50 y 54 minutos reales. El jugador 1 juega todo, el 2 es sustituido
    por el 3 a los 27 minutos de la segunda parte y el 4 es expulsado en el 25 de la primera."""
    eventos = tabla_eventos([
        {"tipo": "Half Start", "periodo": 1, "t": 0.0},
        {"tipo": "Foul Committed", "periodo": 1, "t": 25 * 60.0, "jugador_id": 4,
         "falta_tarjeta": "Red Card"},
        {"tipo": "Half End", "periodo": 1, "t": 50 * 60.0},
        {"tipo": "Half Start", "periodo": 2, "t": 0.0},
        {"tipo": "Substitution", "periodo": 2, "t": 27 * 60.0, "jugador_id": 2,
         "cambio_entra_id": 3},
        {"tipo": "Half End", "periodo": 2, "t": 54 * 60.0},
    ])
    eventos["jugador_id"] = eventos["jugador_id"].astype("Int64")
    eventos["cambio_entra_id"] = eventos["cambio_entra_id"].astype("Int64")
    alineaciones = pd.DataFrame({
        "partido_id": 1, "equipo": "A", "jugador_id": [1, 2, 3, 4, 5],
        "posicion": ["Goalkeeper", "Left Back", "Left Wing", "Center Forward", "Right Back"],
        "desde": ["00:00", "00:00", "72:00", "00:00", "80:00"],
        "periodo_desde": [1, 1, 2, 1, 2],
    })
    return eventos, alineaciones


def test_minutos_en_escala_nominal():
    eventos, alineaciones = _partido_inventado()
    tramos = minutos.tramos_en_campo(eventos, alineaciones)
    tabla = minutos.minutos_por_partido(tramos, minutos.duracion_periodos(eventos))
    por_jugador = tabla.set_index("jugador_id")
    # partido completo: 90 nominales aunque se jugaran 104 reales
    assert por_jugador.loc[1, "minutos"] == pytest.approx(90.0)
    assert por_jugador.loc[1, "minutos_reales"] == pytest.approx(104.0)
    # media segunda parte real (27 de 54) son 22,5 minutos nominales
    assert por_jugador.loc[2, "minutos"] == pytest.approx(45.0 + 22.5)
    assert por_jugador.loc[3, "minutos"] == pytest.approx(22.5)
    # expulsado a mitad de la primera parte real (25 de 50)
    assert por_jugador.loc[4, "minutos"] == pytest.approx(22.5)
    # el 5 estaba en la lista pero no llego a jugar
    assert 5 not in por_jugador.index
    # quien sale y quien entra suman un jugador completo
    assert por_jugador.loc[[2, 3], "minutos"].sum() == pytest.approx(90.0)


@pytest.mark.datos
@pytest.mark.invariante
@pytest.mark.hecho_externo
def test_nunca_hay_mas_de_once_por_equipo(eventos, alineaciones):
    tramos = minutos.tramos_en_campo(eventos, alineaciones)
    tramos = tramos.assign(segundos=tramos["fin"] - tramos["inicio"])
    por_periodo = tramos.groupby(["partido_id", "equipo", "periodo"]).agg(
        segundos=("segundos", "sum"), duracion=("fin", "max"))
    equivalentes = por_periodo["segundos"] / por_periodo["duracion"]
    assert equivalentes.max() == pytest.approx(11.0)
    # Solo bajan de once los equipos con un expulsado en el campo: Escocia (Porteous),
    # Republica Checa (Barak, y Chory en el ultimo instante del partido) y Espana (Carvajal).
    con_menos = equivalentes[equivalentes < 11.0 - 1e-9]
    assert set(con_menos.index.get_level_values("equipo")) == {
        "Scotland", "Czech Republic", "Spain"}
    assert con_menos.min() > 9.99


@pytest.mark.datos
@pytest.mark.hecho_externo
def test_minutos_de_quien_lo_jugo_todo(jugadores):
    """Inglaterra jugo siete partidos, dos con prorroga: 5 x 90 + 2 x 120 = 690."""
    por_nombre = jugadores.set_index("nombre")
    for nombre in ["John Stones", "Declan Rice", "Jordan Pickford"]:
        assert por_nombre.loc[nombre, "minutos"] == pytest.approx(690.0)
        assert por_nombre.loc[nombre, "partidos"] == 7


@pytest.mark.datos
@pytest.mark.hecho_externo
def test_minutos_cercanos_a_los_oficiales(jugadores):
    """UEFA atribuye a Rodri 521 minutos. La escala nominal reparte el tiempo anadido, asi
    que un jugador sustituido queda algo por debajo del reloj oficial."""
    rodri = jugadores.set_index("nombre").loc["Rodri", "minutos"]
    assert 505 <= rodri <= 521
