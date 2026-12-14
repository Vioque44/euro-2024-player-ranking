"""Mecanica del ranking con jugadores inventados: percentiles, sentido de las metricas, nota,
participacion, desempates y avisos. No necesita datos descargados.

Dos puestos de cinco jugadores. En cada uno todas las metricas valen lo mismo para todos
(percentil 50) salvo dos, cuyos valores por 90 son 1, 2, 3, 4 y 5:

- Centrales 1 a 5: despejes (mas es mejor) de 1 a 5 y faltas cometidas (menos es mejor) de
  5 a 1. Juegan 3, 3, 3 y 4 partidos; el 5 juega dos de central y dos de delantero.
- Delanteros 6 a 10: presiones (mas es mejor) y perdidas (menos es mejor), las dos de 1 a 5,
  y tres partidos cada uno.
"""
import numpy as np
import pandas as pd
import pytest

from euro2024 import indice
from euro2024.configuracion import PESO_PARTICIPACION
from tests.conftest import columnas_de_conteo

CENTRAL, DELANTERO = "Central", "Delantero"
# lo que vale por partido cada recuento que no se indica: bastante para que con dos partidos
# los porcentajes lleguen a los intentos minimos
POR_PARTIDO = 3.0


def jugado(partidos):
    """Tabla por jugador, partido y puesto: `partidos` es una lista de (jugador, puesto,
    partido, {columna: valor}); cada fila es un partido entero y lo demas vale
    `POR_PARTIDO`."""
    filas = []
    for jugador_id, grupo, partido_id, propias in partidos:
        fila = dict.fromkeys(columnas_de_conteo(), POR_PARTIDO)
        fila.update(partido_id=partido_id, equipo="E", jugador_id=jugador_id, grupo=grupo,
                    minutos=90.0, minutos_suplente=0.0, posesion_x_min=45.0, **propias)
        filas.append(fila)
    return pd.DataFrame(filas)


def fichas(jugador_partido, grupos):
    """Tabla de jugadores con su puesto principal y la parte de sus minutos en el."""
    por_jugador = jugador_partido.groupby("jugador_id").agg(
        minutos=("minutos", "sum"), minutos_suplente=("minutos_suplente", "sum"),
        partidos=("partido_id", "nunique")).reset_index()
    por_jugador["grupo"] = por_jugador["jugador_id"].map(grupos)
    en_su_puesto = jugador_partido[jugador_partido["grupo"] == jugador_partido["jugador_id"].map(
        grupos)].groupby("jugador_id")["minutos"].sum()
    por_jugador["cuota_grupo"] = por_jugador["jugador_id"].map(en_su_puesto) / por_jugador["minutos"]
    return por_jugador.assign(nombre="J" + por_jugador["jugador_id"].astype(str), equipo="E",
                              subrol=por_jugador["grupo"], posicion="Centro")


@pytest.fixture(scope="module")
def torneo():
    filas = []
    for k, partidos in zip(range(1, 5), (3, 3, 3, 4)):
        filas += [(k, CENTRAL, p, {"despejes_aj": float(k), "faltas_cometidas": float(6 - k)})
                  for p in range(1, partidos + 1)]
    filas += [(5, CENTRAL, p, {"despejes_aj": 5.0, "faltas_cometidas": 1.0}) for p in (1, 2)]
    filas += [(5, DELANTERO, p, {}) for p in (3, 4)]
    for k in range(6, 11):
        filas += [(k, DELANTERO, p, {"presiones_aj": float(k - 5), "perdidas": float(k - 5)})
                  for p in (1, 2, 3)]
    jugador_partido = jugado(filas)
    grupos = {k: CENTRAL if k <= 5 else DELANTERO for k in range(1, 11)}
    jugadores = fichas(jugador_partido, grupos)
    ranking, notas, otros = indice.calcular(jugadores, jugador_partido)
    return {"jugadores": jugadores, "jugador_partido": jugador_partido,
            "ranking": ranking.set_index("jugador_id"), "notas": notas, "otros": otros}


def _detalle(torneo, metrica):
    detalle = indice.detalle(torneo["jugadores"], torneo["jugador_partido"])
    return detalle[detalle["metrica"] == metrica].set_index("jugador_id").sort_index()


def test_percentil_de_rango_medio():
    assert indice.percentil([1, 2, 3, 4, 5], [1, 2, 3, 4, 5]).tolist() == [10, 30, 50, 70, 90]
    assert indice.percentil([2.5], [1, 2, 3, 4, 5]).tolist() == [40]


def test_los_percentiles_son_dentro_del_puesto(torneo):
    despejes = _detalle(torneo, "despejes_aj_90")
    assert despejes["valor"].tolist() == [1, 2, 3, 4, 5]
    assert despejes["percentil"].tolist() == [10, 30, 50, 70, 90]
    presiones = _detalle(torneo, "presiones_aj_90")
    assert presiones.index.tolist() == [6, 7, 8, 9, 10]
    assert presiones["percentil"].tolist() == [10, 30, 50, 70, 90]


def test_en_una_metrica_con_signo_negativo_menos_es_mejor(torneo):
    faltas = _detalle(torneo, "faltas_cometidas_90")
    assert not faltas["mas_es_mejor"].any()
    assert faltas["valor"].tolist() == [5, 4, 3, 2, 1]
    assert faltas["percentil"].tolist() == [10, 30, 50, 70, 90]
    perdidas = _detalle(torneo, "perdidas_90")
    assert perdidas["percentil"].tolist() == [90, 70, 50, 30, 10]


def test_la_nota_de_una_dimension_es_su_percentil_dentro_del_puesto(torneo):
    """Los despejes y las faltas son dos de las cinco metricas de la defensa del central: la
    media de la dimension va de 34 a 66, y su nota es el percentil de esa media entre los
    cinco, de 10 a 90. Asi una dimension de cinco metricas se mueve tanto como una de dos."""
    ranking = torneo["ranking"]
    centrales = ranking.loc[[1, 2, 3, 4, 5]]
    assert centrales["Defensa"].tolist() == [10, 30, 50, 70, 90]
    assert centrales["Juego aereo"].tolist() == [50] * 5
    assert centrales["Salida de balon"].tolist() == [50] * 5
    # la nota del juego es la media de las dimensiones con sus pesos: 40, 20 y 40 %
    esperada = 0.4 * np.array([10, 30, 50, 70, 90]) + 0.6 * 50.0
    assert centrales["nota_juego"].to_numpy() == pytest.approx(esperada)
    assert esperada == pytest.approx([34.0, 42.0, 50.0, 58.0, 66.0])
    # los delanteros: las presiones suben la presion (15 %) y las perdidas bajan el juego de
    # espaldas (10 %)
    delanteros = ranking.loc[[6, 7, 8, 9, 10]]
    assert delanteros["Presion"].tolist() == [10, 30, 50, 70, 90]
    assert delanteros["Juego de espaldas"].tolist() == [90, 70, 50, 30, 10]
    assert delanteros["nota_juego"].tolist() == pytest.approx([48.0, 49.0, 50.0, 51.0, 52.0])


def test_el_detalle_lleva_cada_metrica_con_lo_de_su_dimension(torneo):
    ranking = torneo["ranking"]
    detalle = indice.detalle(torneo["jugadores"], torneo["jugador_partido"])
    assert list(detalle.columns) == indice.COLUMNAS_DEL_DETALLE
    del_uno = detalle[detalle["jugador_id"] == 1]
    defensa = del_uno[del_uno["dimension"] == "Defensa"]
    assert len(defensa) == 5 and defensa["peso_dimension"].eq(0.4).all()
    assert defensa["nota_dimension"].eq(10.0).all()
    assert defensa["puntos_dimension"].tolist() == pytest.approx([4.0] * 5)
    # los puntos de las dimensiones de cada jugador suman su nota del juego
    por_dimension = detalle.drop_duplicates(["jugador_id", "dimension"])
    puntos = por_dimension.groupby("jugador_id")["puntos_dimension"].sum()
    assert puntos.to_numpy() == pytest.approx(ranking.loc[puntos.index, "nota_juego"].to_numpy())


def test_una_metrica_sin_datos_no_cuenta():
    """Un porcentaje sin intentos se deja fuera y la dimension sale de las demas metricas;
    si la dimension se queda sin ninguna, no hay nota."""
    orientados = np.array([[1.0, 10.0, 5.0], [2.0, np.nan, 5.0], [3.0, 30.0, 5.0],
                           [np.nan, np.nan, np.nan]])
    puntos = indice._percentiles(orientados, orientados)
    assert puntos[:, 0].tolist()[:3] == pytest.approx([100 / 6, 50.0, 500 / 6])
    assert np.isnan(puntos[1, 1]) and np.isnan(puntos[3]).all()
    # la plantilla del portero tiene una, dos y una metricas por dimension
    portero = np.array([[0.1, 0.5, 1.0, 0.0], [0.2, np.nan, 2.0, 0.0], [np.nan, 0.7, 3.0, 0.0]])
    _, dimensiones = indice._notas(portero, portero, "Portero")
    # al segundo le falta una de las dos metricas del dominio del area: cuenta la otra
    assert not np.isnan(dimensiones[1]).any()
    assert dimensiones[:, 1].tolist() == pytest.approx([100 / 6, 50.0, 500 / 6])
    # al tercero no le tiraron a puerta: sin paradas no hay nota
    assert np.isnan(dimensiones[2, 0])
    assert np.isnan(indice._nota_del_juego(portero, portero, "Portero")[2])


def test_un_porcentaje_con_pocos_intentos_se_puede_dejar_fuera(monkeypatch):
    tabla = pd.DataFrame({"exito_regate": [1.0, 0.5, 0.4], "regates": [1.0, 10.0, 20.0]})
    # con cinco intentos como minimo, el 1 de 1 no cuenta
    assert indice.INTENTOS_MINIMOS["exito_regate"] == 5
    con_minimo = indice.puntuable(tabla, "exito_regate")
    assert pd.isna(con_minimo[0]) and con_minimo.tolist()[1:] == [0.5, 0.4]
    monkeypatch.delitem(indice.INTENTOS_MINIMOS, "exito_regate")
    assert indice.puntuable(tabla, "exito_regate").tolist() == [1.0, 0.5, 0.4]
    # y quien no llega al minimo tampoco entra en la referencia de los demas
    monkeypatch.setitem(indice.INTENTOS_MINIMOS, "exito_regate", 15)
    assert indice.puntuable(tabla, "exito_regate").notna().tolist() == [False, False, True]


def test_los_valores_desde_totales_son_los_de_la_tabla_de_metricas(torneo):
    """El camino rapido de remuestreos y trozos da los mismos valores que el normal."""
    jugadores, jugador_partido = torneo["jugadores"], torneo["jugador_partido"]
    del_ranking = indice.elegibles(jugadores, jugador_partido)
    suyas = indice._por_partido_en_su_puesto(jugadores, jugador_partido, del_ranking)
    columnas = [c for c in suyas.columns if c not in ("jugador_id", "grupo")]
    for grupo in (CENTRAL, DELANTERO):
        totales = suyas[suyas["grupo"] == grupo].groupby("jugador_id")[columnas].sum()
        referencia = del_ranking.set_index("jugador_id").loc[totales.index]
        for igualdad in (False, True):
            np.testing.assert_allclose(
                indice.DesdeTotales(grupo, columnas, igualdad)(totales.to_numpy()),
                indice._orientados(referencia, grupo, igualdad), rtol=1e-12)
        # la matriz por partido lleva solo las columnas de la plantilla del puesto
        matriz, de_la_plantilla, jugador, comienzos = indice._matriz(suyas, grupo)
        assert set(de_la_plantilla) <= set(columnas) and "minutos" in de_la_plantilla
        np.testing.assert_allclose(
            indice.DesdeTotales(grupo, de_la_plantilla)(np.add.reduceat(matriz, comienzos, axis=0)),
            indice._orientados(del_ranking.set_index("jugador_id").loc[jugador[comienzos]], grupo),
            rtol=1e-12)


def test_los_ratos_sueltos_se_suman_al_puesto_principal():
    """Un central que juega media hora de lateral en todo el torneo: esos minutos y lo que
    hizo en ellos cuentan de central. Otro juega 90 minutos de lateral: eso va aparte."""
    filas = [(1, CENTRAL, p, {}) for p in (1, 2, 3)] + [(2, CENTRAL, p, {}) for p in (1, 2, 3)]
    filas += [(1, "Lateral", 4, {"despejes_aj": 7.0}), (2, "Lateral", 4, {})]
    jugador_partido = jugado(filas)
    jugador_partido.loc[jugador_partido["grupo"] == "Lateral", "minutos"] = [30.0, 90.0]
    jugadores = fichas(jugador_partido, {1: CENTRAL, 2: CENTRAL})
    en_puesto = indice.en_su_puesto(jugadores, jugador_partido).set_index("jugador_id")
    assert en_puesto.loc[1, "minutos_puesto"] == 300.0 and en_puesto.loc[1, "partidos_puesto"] == 4
    assert en_puesto.loc[1, "despejes_aj"] == 3 * POR_PARTIDO + 7.0
    assert en_puesto.loc[2, "minutos_puesto"] == 270.0 and en_puesto.loc[2, "partidos_puesto"] == 3
    # el otro puesto solo aparece desde 90 minutos
    _, _, otros = indice.calcular(jugadores, jugador_partido)
    assert otros["jugador_id"].tolist() == [2] and otros["grupo"].tolist() == ["Lateral"]


def test_fuera_del_ranking_con_su_motivo():
    filas = [(1, CENTRAL, p, {}) for p in (1, 2, 3)]                      # 270 de central
    filas += [(2, CENTRAL, 1, {}), (2, DELANTERO, 2, {}), (2, "Lateral", 3, {})]
    filas += [(3, CENTRAL, 1, {})]
    jugador_partido = jugado(filas)
    jugadores = fichas(jugador_partido, {1: CENTRAL, 2: CENTRAL, 3: CENTRAL})
    fuera = indice.fuera_del_ranking(jugadores, jugador_partido).set_index("jugador_id")
    assert list(fuera.index) == [2, 3]
    assert fuera.loc[2, "motivo"] == indice.POCO_EN_SU_PUESTO      # 270 minutos, 90 por puesto
    assert fuera.loc[3, "motivo"] == indice.POCOS_MINUTOS


def test_el_margen_de_un_puesto(torneo):
    """Con partidos identicos, remuestrearlos no cambia nada: margen cero y todos en su
    sitio. Con la misma semilla, el mismo resultado."""
    jugadores, jugador_partido = torneo["jugadores"], torneo["jugador_partido"]
    ranking = torneo["ranking"].reset_index()
    remuestreo = indice.remuestrear(jugadores, jugador_partido, ranking, replicas=20)
    margen = indice.margenes(remuestreo).set_index("grupo")
    assert list(margen.index) == [CENTRAL, DELANTERO]
    assert margen["jugadores"].tolist() == [5, 5]
    assert margen[["margen_nota", "margen_puesto"]].eq(0.0).all().all()
    assert margen[["primero_se_mantiene", "tres_primeros_se_mantienen"]].eq(1.0).all().all()
    # de cinco, el tercio superior son los dos primeros, y con partidos identicos lo son en
    # todas las replicas
    sigue = indice.permanencia(remuestreo)
    assert sigue[[5, 4, 10, 9]].eq(1.0).all() and sigue[[1, 2, 3, 6, 7, 8]].eq(0.0).all()
    en_el_ranking = torneo["ranking"]
    assert en_el_ranking.loc[[5, 4, 10, 9], "tercio_superior"].all()
    assert not en_el_ranking.loc[[1, 2, 3, 6, 7, 8], "tercio_superior"].any()
    assert (en_el_ranking["prob_tercio_superior"] == sigue.reindex(en_el_ranking.index)).all()
    # si cada central tiene un partido muy distinto de los demas, su nota ya se mueve
    distinto = jugador_partido.copy()
    el_primero = distinto["grupo"].eq(CENTRAL) & distinto["partido_id"].eq(1)
    distinto.loc[el_primero, "despejes_aj"] *= 4.0
    otro, _, _ = indice.calcular(jugadores, distinto)
    con_ruido = indice.margenes(indice.remuestrear(jugadores, distinto, otro, replicas=50))
    assert con_ruido.set_index("grupo").loc[CENTRAL, "margen_nota"] > 0
    pd.testing.assert_frame_equal(
        con_ruido, indice.margenes(indice.remuestrear(jugadores, distinto, otro, replicas=50)))


def test_la_participacion_es_el_percentil_de_los_partidos_jugados(torneo):
    ranking = torneo["ranking"]
    centrales = ranking.loc[[1, 2, 3, 4, 5]]
    # el 5 jugo cuatro partidos, dos de ellos en otro puesto: cuentan todos
    assert centrales["partidos_equivalentes"].tolist() == [3, 3, 3, 4, 4]
    assert centrales["participacion"].tolist() == [30, 30, 30, 80, 80]
    assert ranking.loc[[6, 7, 8, 9, 10], "participacion"].tolist() == [50] * 5
    esperada = (1 - PESO_PARTICIPACION) * ranking["nota_juego"] + PESO_PARTICIPACION * ranking[
        "participacion"]
    assert ranking["nota"].to_numpy() == pytest.approx(esperada.to_numpy())
    assert centrales["nota"].tolist() == pytest.approx([33.6, 40.8, 48.0, 60.2, 67.4])


def test_el_puesto_es_el_orden_de_la_nota(torneo):
    ranking = torneo["ranking"]
    assert ranking.loc[[5, 4, 3, 2, 1], "puesto"].tolist() == [1, 2, 3, 4, 5]
    assert ranking.loc[[10, 9, 8, 7, 6], "puesto"].tolist() == [1, 2, 3, 4, 5]
    assert ranking.loc[[1, 2, 3, 4, 5], "percentil_nota"].tolist() == [10, 30, 50, 70, 90]


def test_a_igual_nota_va_delante_la_mejor_nota_del_juego():
    nota = pd.Series([60.0, 60.0, 55.0, 60.0000001])      # la ultima empata al redondear
    puesto = indice._puesto(nota, pd.Series(["A"] * 4), pd.Series([50.0, 52.0, 80.0, 40.0]))
    assert puesto.tolist() == [2, 1, 4, 3]


def test_muestra_corta_y_puesto_repartido(torneo):
    ranking = torneo["ranking"]
    # el 5 jugo 360 minutos, la mitad de central: entra, con los dos avisos
    assert ranking.loc[5, ["minutos", "minutos_puesto", "cuota_grupo"]].tolist() == [360, 180, 0.5]
    assert ranking.loc[5, "muestra_corta"] and ranking.loc[5, "puesto_repartido"]
    assert not ranking.drop(index=5)[["muestra_corta", "puesto_repartido"]].any().any()
    # lo que jugo de delantero esta en otros puestos, con nota desde 180 minutos
    otros = torneo["otros"].set_index("jugador_id")
    assert otros.loc[5, ["grupo_principal", "grupo", "minutos"]].tolist() == [CENTRAL, DELANTERO,
                                                                            180]
    # de delantero hizo tres presiones y tres perdidas por 90, como el 8, frente a los
    # delanteros del ranking: la misma nota del juego que el
    assert otros.loc[5, "nota_juego"] == pytest.approx(torneo["ranking"].loc[8, "nota_juego"])
    assert otros.loc[5, "nota_juego"] == pytest.approx(50.0)


def test_las_notas_por_partido(torneo):
    notas = torneo["notas"]
    assert len(notas) == len(torneo["jugador_partido"])
    assert notas["nota"].between(0, 100).all()
    assert {"Defensa", "Finalizacion"} <= set(notas.columns)


# --- casos limite (M-55) -------------------------------------------------------------------

def test_percentil_sin_referencia_es_un_error():
    with pytest.raises(ValueError, match="referencia"):
        indice.percentil([1.0], [])


def test_detalle_sin_nadie_devuelve_una_tabla_vacia_con_columnas(torneo):
    vacio = indice.detalle(torneo["jugadores"], torneo["jugador_partido"], quienes=set())
    assert vacio.empty and list(vacio.columns) == indice.COLUMNAS_DEL_DETALLE


def test_notas_por_partido_sin_actuaciones_devuelve_una_tabla_vacia_con_columnas(torneo):
    cortas = torneo["jugador_partido"].assign(minutos=30.0)
    vacio = indice.notas_por_partido(cortas)
    assert vacio.empty and {"partido_id", "jugador_id", "nota", "Defensa"} <= set(vacio.columns)


def test_el_ranking_exige_una_fila_por_jugador(torneo):
    repetidos = pd.concat([torneo["jugadores"], torneo["jugadores"].head(1)])
    with pytest.raises(ValueError, match="una fila por jugador"):
        indice.calcular(repetidos, torneo["jugador_partido"])
