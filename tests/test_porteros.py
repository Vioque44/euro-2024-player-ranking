"""Porteros: modelo de paradas, pase esperado, union con la tabla de jugadores y orden por la
nota."""
import numpy as np
import pandas as pd
import pytest

from euro2024 import metricas, porteros
from euro2024.configuracion import MUNDIAL_2018


def test_el_tiro_parado_se_alarga_hasta_la_linea_de_gol():
    """Un tiro desde x = 100 parado a mitad de camino (x = 110) cuando ya se habia abierto
    2 unidades y subido medio metro habria llegado a la linea 4 unidades abierto (al poste)
    y a un metro de altura: lo mismo que el tiro que si llega a la linea."""
    tiros = pd.DataFrame({
        "tiro_xg": [0.1, 0.1], "x": [100.0, 100.0], "y": [40.0, 40.0],
        "tiro_fin_x": [110.0, 120.0], "tiro_fin_y": [42.0, 44.0], "tiro_fin_z": [0.5, 1.0],
        "cabeza": [False, True]})
    v = porteros.variables(tiros)
    assert v["lado"].tolist() == pytest.approx([1.0, 1.0])
    assert v["altura"].tolist() == pytest.approx([1.0 / 2.67, 1.0 / 2.67])
    assert v["distancia"].tolist() == pytest.approx([20.0, 20.0])
    assert v["cabeza"].tolist() == [0.0, 1.0]


def test_pase_esperado_segun_la_dificultad():
    """En una casilla en la que se completan 30 de 40 pases, lo esperado por pase es 0,75.
    Quien completa sus 10 queda 2,5 pases por encima de lo esperado."""
    comun = {"competicion": 1, "temporada": 1, "tramo": 0, "alto": False, "presion": False,
             "saque": "resto"}
    suyos = [{"partido_id": 1, "jugador_id": 1, "completado": True, **comun}] * 10
    resto = [{"partido_id": 1, "jugador_id": 2, "completado": i < 20, **comun}
             for i in range(30)]
    tabla = porteros.pases_por_portero(pd.DataFrame(suyos + resto))
    bueno = tabla.loc[(1, 1)]
    assert bueno["pases_portero"] == 10 and bueno["pases_portero_completados"] == 10
    assert bueno["pases_portero_esperados"] == pytest.approx(7.5)


# --- modelo de paradas con tiros inventados (M-35) ----------------------------------------

def _tiros(partidos=24, por_partido=12, semilla=5):
    """Tiros a puerta inventados: gol con la probabilidad de su xG previo. Los dos ultimos
    partidos son del Mundial 2018 y los dos primeros tiros, penaltis."""
    generador = np.random.default_rng(semilla)
    n = partidos * por_partido
    xg = generador.uniform(0.02, 0.6, n)
    partido = np.repeat(np.arange(1, partidos + 1), por_partido)
    del_mundial = partido > partidos - 2
    tiros = pd.DataFrame({
        "partido_id": partido,
        "competicion": np.where(del_mundial, MUNDIAL_2018[0], 1),
        "temporada": np.where(del_mundial, MUNDIAL_2018[1], 1),
        "tiro_xg": xg, "x": generador.uniform(90, 115, n), "y": generador.uniform(25, 55, n),
        "tiro_fin_x": 120.0, "tiro_fin_y": generador.uniform(36, 44, n),
        "tiro_fin_z": generador.uniform(0, 2.5, n), "cabeza": generador.random(n) < 0.2,
        "penalti": False, "gol": generador.random(n) < xg})
    tiros.loc[:1, "penalti"] = True
    return tiros


def test_cada_tiro_se_valora_con_un_modelo_que_no_lo_ha_visto():
    tiros = _tiros()
    antes = porteros.goles_esperados(tiros)
    del_tres = tiros["partido_id"] == 3
    al_reves = tiros.assign(gol=tiros["gol"].where(~del_tres, ~tiros["gol"]))
    despues = porteros.goles_esperados(al_reves)
    # lo que se predice de los tiros del partido 3 no depende de como acabaron
    np.testing.assert_array_equal(antes[del_tres].to_numpy(), despues[del_tres].to_numpy())
    # pero si entra en el modelo con el que se valoran otros partidos
    assert not np.array_equal(antes[~del_tres].to_numpy(), despues[~del_tres].to_numpy())


def test_el_mundial_2018_no_entrena_el_modelo():
    tiros = _tiros()
    del_mundial = ((tiros["competicion"] == MUNDIAL_2018[0])
                   & (tiros["temporada"] == MUNDIAL_2018[1]))
    antes = porteros.goles_esperados(tiros)
    despues = porteros.goles_esperados(tiros.assign(gol=tiros["gol"] ^ del_mundial))
    np.testing.assert_array_equal(antes[~del_mundial].to_numpy(), despues[~del_mundial].to_numpy())
    assert antes[del_mundial].between(0, 1).all()


def test_la_calidad_del_modelo_se_compara_con_el_xg_previo_recalibrado():
    """El xG previo esta pensado para todos los tiros; con solo los que van a puerta se queda
    corto. La referencia justa es ese xG recalibrado con los mismos pliegues."""
    tiros = _tiros(partidos=40)
    # entre los tiros que van a puerta se marca mas de lo que dice el xG previo
    generador = np.random.default_rng(9)
    tiros["gol"] = generador.random(len(tiros)) < np.minimum(1.0, 1.8 * tiros["tiro_xg"])
    recalibrado = porteros.goles_esperados(tiros, solo_xg_previo=True)
    calidad = porteros.calidad_del_modelo(tiros, porteros.goles_esperados(tiros), recalibrado)
    assert calidad["tiros"] == len(tiros) - 2                   # sin los dos penaltis
    assert calidad["perdida_xg_recalibrado"] < calidad["perdida_xg_previo"]
    assert 0 < calidad["brier_modelo"] < 0.25 and 0 < calidad["brier_xg_recalibrado"] < 0.25
    por_competicion = calidad["por_competicion"]
    assert [(c["competicion"], c["temporada"]) for c in por_competicion] == [(1, 1), MUNDIAL_2018]
    assert sum(c["tiros"] for c in por_competicion) == calidad["tiros"]
    assert sum(c["goles"] for c in por_competicion) == calidad["goles"]
    tabla = porteros.tabla_de_calidad(calidad, {MUNDIAL_2018: "Mundial 2018"})
    assert tabla["competicion"].tolist() == ["Toda la muestra", "1/1", "Mundial 2018"]
    assert tabla.loc[0, "goles_esperados"] == pytest.approx(calidad["goles_esperados"])


def test_un_penalti_a_puerta_vale_080():
    assert metricas.PENALTI_A_PUERTA == 0.80
    esperado = porteros.goles_esperados(_tiros())
    assert esperado[:2].tolist() == [0.80, 0.80]
    assert esperado[2:].between(0, 1).all() and esperado[2:].ne(0.80).all()


def test_sustituir_reparte_los_balones_altos_por_minutos():
    """Dos porteros del equipo A en el mismo partido (60 y 30 minutos) se reparten los 30
    balones altos que recibio su equipo; el jugador de campo no lleva columnas de portero y
    no se duplica ninguna fila."""
    tabla = pd.DataFrame({
        "partido_id": 1, "equipo": ["A", "A", "A", "B", "B"], "jugador_id": [1, 2, 3, 4, 5],
        "grupo": ["Portero", "Portero", "Central", "Portero", "Portero"],
        "minutos": [60.0, 30.0, 90.0, 90.0, 0.0], "xg_a_puerta": 9.0, "otra": 1.0})
    por_portero = pd.DataFrame({
        "partido_id": 1, "jugador_id": [1, 2, 3, 4], "xg_a_puerta": [1.5, 0.5, 7.0, 2.0],
        "varianza_paradas": [0.9, 0.3, 4.0, 1.1],
        "pases_portero": [10.0, 5.0, 1.0, 20.0], "pases_portero_completados": [8.0, 4.0, 1.0, 15.0],
        "pases_portero_esperados": [7.5, 4.5, 1.0, 16.0]})
    altos = pd.DataFrame({"partido_id": 1, "equipo": ["A", "B"],
                          "balones_altos_al_area": [30.0, 12.0]})
    t = porteros.sustituir(tabla, por_portero, altos).set_index("jugador_id")
    assert len(t) == len(tabla) and t.index.is_unique
    assert t["balones_altos_al_area"].tolist() == [20.0, 10.0, 0.0, 12.0, 0.0]
    assert t["xg_a_puerta"].tolist() == [1.5, 0.5, 0.0, 2.0, 0.0]
    assert t.loc[3, porteros.COLUMNAS].eq(0.0).all()
    assert t["otra"].eq(1.0).all()


@pytest.mark.datos
@pytest.mark.invariante
def test_la_tabla_de_jugadores_lleva_las_paradas_del_modelo(jugadores, de_porteros, ids):
    """La fixture `jugadores`, como main.py, usa los goles esperados del modelo propio."""
    por_portero, _ = de_porteros
    del_torneo = por_portero[por_portero["partido_id"].isin(ids)]
    suyos = del_torneo.groupby("jugador_id")["xg_a_puerta"].sum()
    de_porteria = jugadores[jugadores["grupo"] == "Portero"].set_index("jugador_id")
    assert de_porteria["xg_a_puerta"].to_numpy() == pytest.approx(
        suyos.reindex(de_porteria.index).fillna(0.0).to_numpy())


# --- con los datos del torneo y la muestra -------------------------------------------------

@pytest.mark.datos
@pytest.mark.instantanea
def test_el_modelo_de_paradas_mejora_al_xg_previo(muestra_amplia):
    from euro2024 import muestra
    _, calidad = muestra.de_porteros()
    assert calidad["tiros"] > 14000
    # mejora al xG previo recalibrado para tiros a puerta, que es la referencia justa (0,43
    # frente a 0,50); frente al xG previo tal cual la mejora parece mayor de lo que es
    assert calidad["perdida_modelo"] < calidad["perdida_xg_recalibrado"] - 0.05
    assert calidad["perdida_xg_recalibrado"] < calidad["perdida_xg_previo"] - 0.05
    assert calidad["brier_modelo"] < calidad["brier_xg_recalibrado"]
    # una fila por competicion de la muestra, que suman el total
    assert len(calidad["por_competicion"]) == 11
    assert sum(c["tiros"] for c in calidad["por_competicion"]) == calidad["tiros"]
    # con el modelo, los porteros dejan de salir casi todos en negativo
    porteros_ = muestra_amplia[muestra_amplia["grupo"] == "Portero"]
    evitados = porteros_["xg_a_puerta"].sum() - porteros_["goles_encajados"].sum()
    assert abs(evitados) / porteros_["tiros_a_puerta_recibidos"].sum() < 0.01


@pytest.mark.datos
@pytest.mark.invariante
def test_los_porteros_se_ordenan_por_la_nota(resultado):
    ranking = resultado["ranking"]
    de_porteria = ranking[ranking["grupo"] == "Portero"].set_index("nombre")
    assert de_porteria["nota"].between(0, 100).all()
    assert de_porteria["puesto"].tolist() == list(range(1, len(de_porteria) + 1))
    assert de_porteria["nota"].is_monotonic_decreasing
    assert de_porteria[["percentil_nota", "puesto_dimensiones_iguales",
                        "puesto_metricas_iguales"]].notna().all().all()
    # junto a la nota van los pocos datos que la sostienen, y solo en los porteros
    suyos = ["tiros_a_puerta_recibidos", "goles_evitados", "margen_goles_evitados"]
    assert de_porteria[suyos].notna().all().all()
    de_campo = ranking[ranking["grupo"] != "Portero"]
    assert de_campo[suyos].isna().all().all()
    # el margen es lo que varian por azar los goles en esos tiros: como mucho, media raiz
    # del numero de tiros (un tiro que entra la mitad de las veces)
    assert (de_porteria["margen_goles_evitados"] > 0).all()
    assert (de_porteria["margen_goles_evitados"]
            <= 0.5 * np.sqrt(de_porteria["tiros_a_puerta_recibidos"]) + 1e-9).all()


@pytest.mark.datos
@pytest.mark.instantanea
def test_instantanea_de_los_porteros(resultado):
    de_porteria = resultado["ranking"].query("grupo == 'Portero'").set_index("nombre")
    assert len(de_porteria) == 21
    # Oblak tiene mejor nota del juego que Simon, que jugo seis partidos y el cuatro
    assert list(de_porteria.index[:3]) == ["Mike Maignan", "Unai Simón", "Jan Oblak"]
    assert de_porteria.loc["Jan Oblak", "puesto_juego"] == 2
    # ninguno evito goles mas alla de dos veces su margen: el que mas, Oblak, 1,84 veces
    veces = de_porteria["goles_evitados"] / de_porteria["margen_goles_evitados"]
    assert veces.abs().max() == pytest.approx(1.84, abs=0.01) and veces.idxmax() == "Jan Oblak"
    assert set(de_porteria.index[-2:]) == {"Yann Sommer", "Dominik Livaković"}
    assert de_porteria["tiros_a_puerta_recibidos"].between(10, 36).all()
    assert de_porteria.loc["Giorgi Mamardashvili", "tiros_a_puerta_recibidos"] == 36
    assert de_porteria.loc["Jan Oblak", "goles_evitados"] == pytest.approx(2.84, abs=0.01)
