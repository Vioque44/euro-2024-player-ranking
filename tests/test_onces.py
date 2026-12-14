"""Contraste del ranking con los onces ideales del torneo."""
import pandas as pd
import pytest

from euro2024 import onces


@pytest.mark.hecho_externo
def test_los_onces_transcritos_estan_completos():
    lista = onces.leer()
    assert set(lista["once"]) == set(onces.FUENTES)
    assert (lista.groupby("once").size() == 11).all()
    assert not lista.duplicated(["once", "jugador_id"]).any()
    # 27 jugadores para 66 plazas, y cada jugador con un solo nombre
    assert lista["jugador_id"].nunique() == 27
    assert lista.drop_duplicates(["jugador_id", "jugador"])["jugador_id"].is_unique
    veces = lista.groupby("jugador")["once"].size()
    assert veces["Daniel Olmo"] == veces["Fabián Ruiz"] == 6
    assert veces["Lamine Yamal"] == 5 and veces["Giorgi Mamardashvili"] == 4
    assert veces[["Rodri", "William Saliba", "Kyle Walker"]].tolist() == [1, 1, 1]
    de_uefa = set(lista.loc[lista["once"] == "UEFA", "jugador"])
    assert {"Mike Maignan", "Rodri", "Jamal Musiala", "Nico Williams"} <= de_uefa


def test_donde_queda_en_el_ranking_cada_jugador_de_los_onces():
    lista = pd.DataFrame({"once": ["UEFA", "UEFA", "Opta", "Opta", "Opta"],
                          "jugador_id": [1, 2, 1, 3, 9],
                          "jugador": ["Uno", "Dos", "Uno", "Tres", "Sin minutos"]})
    ranking = pd.DataFrame({
        "jugador_id": [1, 2, 3, 4, 5, 6], "equipo": list("ABCDEF"), "grupo": "Central",
        "puesto": [1, 4, 6, 2, 3, 5], "nota": [80.0, 55.0, 30.0, 70.0, 60.0, 40.0],
        "nota_juego": [78.0, 57.0, 31.0, 70.0, 60.0, 40.0],
        "percentil_nota": [91.7, 41.7, 8.3, 75.0, 58.3, 25.0],
        "puesto_juego": [1, 4, 6, 2, 3, 5],
        # el 2 y el 3 son los que mas jugaron; el 1, de los que menos
        "minutos": [300.0, 600.0, 500.0, 400.0, 350.0, 280.0],
        "partidos_equivalentes": [3.3, 6.7, 5.6, 4.4, 3.9, 3.1]})
    tabla = onces.por_jugador(lista, ranking).set_index("nombre")
    # con que ordenaciones de referencia estaria cada uno en el tercio superior de su puesto
    assert tabla.loc[["Uno", "Dos", "Tres"], "tercio_superior_por_minutos"].tolist() == [
        False, True, True]
    assert tabla.loc[["Uno", "Dos", "Tres"], "tercio_superior_por_juego"].tolist() == [
        True, False, False]
    assert not tabla.loc["Sin minutos", "tercio_superior_por_partidos"]
    # primero quien esta en mas onces
    assert tabla.index[0] == "Uno" and tabla.loc["Uno", "onces"] == 2
    assert tabla.loc["Uno", "listas"] == "UEFA, Opta"
    assert tabla.loc["Uno", "jugadores_del_puesto"] == 6
    assert tabla.loc["Uno", ["entre_los_tres_primeros", "en_el_tercio_superior"]].all()
    assert not tabla.loc["Dos", "entre_los_tres_primeros"]
    assert not tabla.loc["Dos", "en_el_tercio_superior"]
    # quien no entra en el ranking figura, sin puesto
    fuera = tabla.loc["Sin minutos"]
    assert not fuera["en_el_ranking"] and pd.isna(fuera["puesto"])
    assert not fuera["en_el_tercio_superior"]
    # un portero no lleva la etiqueta de tercio superior, tampoco en este contraste
    con_portero = onces.por_jugador(lista, ranking.assign(grupo=["Portero"] + ["Central"] * 5))
    del_portero = con_portero.set_index("nombre").loc["Uno"]
    assert pd.isna(del_portero["en_el_tercio_superior"])
    assert pd.isna(del_portero["tercio_superior_por_juego"])
    assert onces.resumen(lista, con_portero).set_index("once").loc[
        "UEFA", ["en_el_ranking", "de_campo_en_el_ranking", "en_el_tercio_superior"]].tolist() == [
            2, 1, 0]

    resumen = onces.resumen(lista, tabla.reset_index()).set_index("once")
    assert resumen.loc["UEFA", ["jugadores", "en_el_ranking", "entre_los_tres_primeros",
                                "en_el_tercio_superior"]].tolist() == [2, 2, 1, 1]
    assert resumen.loc["Opta", ["jugadores", "en_el_ranking"]].tolist() == [3, 2]
    assert resumen.loc["Todos los jugadores", "jugadores"] == 4
    assert resumen.loc["Sofascore", "jugadores"] == 0
    # las referencias: de los tres que estan en el ranking, uno por la nota, dos por minutos
    # y uno al azar (un tercio)
    todos = resumen.loc["Todos los jugadores"]
    assert todos["en_el_tercio_superior"] == 1 and todos["tercio_superior_por_minutos"] == 2
    assert todos["tercio_superior_por_partidos"] == 2 and todos["tercio_superior_por_juego"] == 1
    assert todos["tercio_superior_al_azar"] == pytest.approx(1.0)
    assert todos["de_campo_en_el_ranking"] == 3


@pytest.mark.datos
@pytest.mark.invariante
def test_cada_jugador_de_los_onces_figura_una_vez(resultado):
    lista = onces.leer()
    tabla = onces.por_jugador(lista, resultado["ranking"])
    assert len(tabla) == lista["jugador_id"].nunique() and tabla["jugador_id"].is_unique
    resumen = onces.resumen(lista, tabla).set_index("once")
    assert (resumen["en_el_ranking"] <= resumen["jugadores"]).all()
    assert (resumen["entre_los_tres_primeros"] <= resumen["en_el_ranking"]).all()


@pytest.mark.datos
@pytest.mark.instantanea
def test_instantanea_de_los_onces_frente_al_ranking(resultado):
    """Donde quedan hoy en el ranking los jugadores de los onces. Es un contraste, no un
    criterio de acierto: si cambia el metodo, se regenera (tests/README.md)."""
    lista = onces.leer()
    tabla = onces.por_jugador(lista, resultado["ranking"])
    assert len(tabla) == 27 and tabla["en_el_ranking"].all()
    por_nombre = tabla.set_index("nombre")
    consenso = tabla[tabla["onces"] >= 3]
    assert len(consenso) == 11
    # los diez de campo estan en el tercio superior de su puesto; el undecimo es un
    # portero, y los porteros no llevan esa etiqueta
    fuera = consenso.loc[~consenso["en_el_tercio_superior"].eq(True), "nombre"].tolist()
    assert fuera == ["Giorgi Mamardashvili"]
    assert pd.isna(por_nombre.loc["Giorgi Mamardashvili", "en_el_tercio_superior"])
    assert por_nombre.loc["Giorgi Mamardashvili", "puesto"] == 16
    assert por_nombre.loc[["Lamine Yamal", "Fabián Ruiz", "Daniel Olmo", "Marc Cucurella",
                           "Cody Gakpo", "Nico Williams"], "puesto"].tolist() == [1, 2, 2, 3, 4, 6]
    resumen = onces.resumen(lista, tabla).set_index("once")
    assert resumen["de_campo_en_el_ranking"].tolist() == [10, 10, 10, 10, 10, 10, 25]
    assert resumen["en_el_tercio_superior"].tolist() == [8, 9, 10, 10, 8, 8, 19]
    assert resumen["entre_los_tres_primeros"].tolist() == [7, 4, 6, 6, 7, 4, 10]
    assert resumen.loc["Todos los jugadores", "percentil_mediano"] == pytest.approx(85.9375,
                                                                                    abs=1e-4)
    # ordenar solo por minutos o por partidos jugados acierta tanto como la nota: los onces
    # hablan sobre todo de quien llego lejos
    todos = resumen.loc["Todos los jugadores"]
    assert todos[["tercio_superior_por_minutos", "tercio_superior_por_partidos",
                  "tercio_superior_por_juego"]].tolist() == [21, 19, 18]
    assert todos["tercio_superior_al_azar"] == pytest.approx(25 / 3)
