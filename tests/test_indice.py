"""Plantillas, ajuste por posesion, nota y ranking del torneo."""
import numpy as np
import pandas as pd
import pytest

from euro2024 import ajuste, indice, plantillas
from euro2024.configuracion import (
    GRUPOS,
    MINUTOS_EN_EL_PUESTO,
    MINUTOS_MINIMOS,
    MINUTOS_PARA_LISTAR_PUESTO,
    PESO_PARTICIPACION,
)
from euro2024.plantillas import ESQUEMAS, PLANTILLAS, filas, sentido


def test_plantillas_bien_formadas():
    assert set(PLANTILLAS) == set(GRUPOS)
    for grupo, dimensiones in PLANTILLAS.items():
        nombres = [nombre for nombre, _, _ in dimensiones]
        assert len(nombres) == len(set(nombres)), grupo
        assert sum(peso for _, peso, _ in dimensiones) == 100, grupo
        columnas = [sentido(m)[0] for _, _, lista in dimensiones for m in lista]
        assert len(columnas) == len(set(columnas)), grupo
    tabla = plantillas.pesos()
    assert len(tabla) == len(filas())
    assert not tabla.duplicated(["grupo", "metrica"]).any()
    # la metrica va sin signo, con su sentido aparte
    assert not tabla["metrica"].str.startswith("-").any()
    assert tabla["mas_es_mejor"].sum() == sum(not m.startswith("-") for _, _, m in filas())
    for grupo in GRUPOS:
        for esquema in ESQUEMAS:
            pesos = plantillas.pesos_de_las_dimensiones(grupo, esquema)
            assert pesos.sum() == pytest.approx(1.0), (grupo, esquema)
            assert list(pesos.index) == [nombre for nombre, _, _ in PLANTILLAS[grupo]]


def test_percentil_con_empates():
    referencia = [0.0, 0.0, 0.0, 1.0]
    # tres ceros empatados: cada uno supera a ninguno e iguala a tres -> 1,5 de 4
    assert indice.percentil([0.0], referencia)[0] == pytest.approx(37.5)
    assert indice.percentil([1.0], referencia)[0] == pytest.approx(87.5)
    assert indice.percentil([5.0], referencia)[0] == pytest.approx(100.0)
    assert indice.percentil([3.0], [3.0, 3.0, 3.0])[0] == pytest.approx(50.0)


def test_los_pesos_de_las_dimensiones_en_cada_reparto():
    grupo = "Delantero"
    perfil = plantillas.pesos_de_las_dimensiones(grupo)
    assert perfil.to_dict() == {"Finalizacion": 0.55, "Asociacion": 0.20,
                                "Juego de espaldas": 0.10, "Presion": 0.15}
    iguales = plantillas.pesos_de_las_dimensiones(grupo, "dimensiones_iguales")
    assert iguales.tolist() == [0.25] * 4
    # con todas las metricas iguales, cada dimension pesa segun cuantas tiene: 4, 2, 4 y 2
    por_metricas = plantillas.pesos_de_las_dimensiones(grupo, "metricas_iguales")
    assert por_metricas.tolist() == pytest.approx([4 / 12, 2 / 12, 4 / 12, 2 / 12])
    tabla = plantillas.pesos()
    perdidas = tabla[(tabla["grupo"] == grupo) & (tabla["metrica"] == "perdidas_90")].iloc[0]
    assert not perdidas["mas_es_mejor"] and perdidas["peso_dimension"] == 0.10
    assert perdidas["metricas_de_la_dimension"] == 4


def test_el_ajuste_por_posesion():
    assert ajuste.factor(0.5, 0.5) == pytest.approx(1.0)
    assert ajuste.factor(0.25, 0.5) == pytest.approx(np.sqrt(0.5 / 0.75))
    assert ajuste.factor(0.75, 0.5) == pytest.approx(np.sqrt(2.0))
    assert ajuste.factor(0.25, 0.0) == pytest.approx(1.0)
    # el volumen con balon, a igualdad de posesion: con el 60 % se cuenta 5/6 de lo hecho
    assert ajuste.factor_con_balon(pd.Series([0.5, 0.6, 0.25, 0.0])).tolist()[:3] == pytest.approx(
        [1.0, 5 / 6, 2.0])
    assert pd.isna(ajuste.factor_con_balon(pd.Series([0.0]))[0])
    tabla = pd.DataFrame({accion: [6.0, 6.0] for accion in [*ajuste.EXPONENTES, *ajuste.CON_BALON]})
    ajustada = ajuste.ajustar(tabla, pd.Series([0.5, 0.6]))
    assert ajustada["pases_progresivos_ajp"].tolist() == pytest.approx([6.0, 5.0])
    assert ajustada["presiones_aj"].tolist() == pytest.approx([6.0, 6.0 * (0.5 / 0.4) ** 0.7])
    assert ajuste.a_igualdad_de_posesion("toques_area_90") == "toques_area_ajp_90"
    assert ajuste.a_igualdad_de_posesion("entradas_al_area_90") == "entradas_al_area_ajp_90"
    assert ajuste.a_igualdad_de_posesion("npxg_90") is None
    assert ajuste.a_igualdad_de_posesion("precision_pase") is None
    # recupera un exponente conocido: acciones que crecen con la raiz de la posesion rival
    generador = np.random.default_rng(3)
    jugador = np.repeat(np.arange(300), 12)
    nivel = generador.uniform(1.0, 4.0, 300)[jugador]
    rival = generador.uniform(0.3, 0.7, jugador.size)
    cuenta = generador.poisson(nivel * (rival / 0.5) ** 0.5)
    estimado = ajuste.exponente_estimado(cuenta, np.full(jugador.size, 90.0), rival, jugador)
    assert estimado == pytest.approx(0.5, abs=0.08)


@pytest.mark.datos
@pytest.mark.instantanea
def test_el_ajuste_deja_las_acciones_sin_relacion_con_la_posesion(muestra_amplia):
    tabla = ajuste.comprobar(muestra_amplia).set_index(["accion", "grupo"])
    # sin ajustar, quien tiene menos balon presiona y despeja mas
    assert tabla.loc[("presiones", "Todos"), "relacion_sin_ajustar"] < -0.15
    assert tabla.loc[("despejes", "Todos"), "relacion_sin_ajustar"] < -0.05
    en_conjunto = tabla.xs("Todos", level="grupo")
    assert en_conjunto.loc[ajuste.SIN_AJUSTE, "exponente_estimado"].max() < 0.1
    # los exponentes declarados estan cerca de los estimados con todos los jugadores
    declarados = en_conjunto.loc[list(ajuste.EXPONENTES)]
    assert (declarados["exponente"] - declarados["exponente_estimado"]).abs().max() < 0.15
    # en los puestos en cuya plantilla entra cada accion, ajustada ya no depende de la
    # posesion (las presiones llevan el exponente de mediapuntas y delanteros, que son
    # quienes las tienen en la plantilla)
    usos = {"presiones": ["Mediapunta/Extremo", "Delantero"],
            "despejes": ["Central"], "bloqueos": ["Central"],
            "entradas": ["Central", "Lateral", "Centrocampista"],
            "intercepciones": ["Central", "Lateral", "Centrocampista"]}
    usadas = tabla.loc[[(accion, grupo) for accion, grupos in usos.items() for grupo in grupos]]
    assert usadas["relacion_ajustada"].abs().max() < 0.08


@pytest.mark.datos
@pytest.mark.invariante
def test_forma_del_ranking(resultado, jugadores):
    ranking, notas = resultado["ranking"], resultado["notas"]
    # entran quienes jugaron 270 minutos en el torneo y 180 en su puesto
    con_minutos = jugadores[jugadores["minutos"] >= MINUTOS_MINIMOS]
    assert set(ranking["jugador_id"]) <= set(con_minutos["jugador_id"])
    assert ranking["jugador_id"].is_unique
    assert ranking[["nota", "percentil_nota"]].stack().between(0, 100).all()
    assert ranking["minutos_puesto"].between(MINUTOS_EN_EL_PUESTO, ranking["minutos"] + 1e-6).all()
    assert (ranking["muestra_corta"] == (ranking["minutos_puesto"] < MINUTOS_MINIMOS)).all()
    # el ranking describe lo que paso en el torneo: ni indice corregido, ni margen, ni
    # etiquetas
    assert not {"indice", "indice_bajo", "indice_alto", "tramo", "etiqueta"} & set(
        ranking.columns)
    # la nota es la del juego con un 10 % de participacion, que es el percentil de los
    # partidos equivalentes entre los del puesto
    assert PESO_PARTICIPACION == 0.10
    assert np.allclose(ranking["nota"], (1 - PESO_PARTICIPACION) * ranking["nota_juego"]
                       + PESO_PARTICIPACION * ranking["participacion"])
    assert set(ranking["grupo"]) == set(GRUPOS)
    for _, grupo in ranking.groupby("grupo"):
        # el puesto es el orden de la nota, en todos los puestos
        ordenado = grupo.sort_values("puesto")
        assert ordenado["puesto"].tolist() == list(range(1, len(grupo) + 1))
        # (dos notas pueden coincidir salvo en el ultimo decimal: el puesto las trata como
        # un empate y lo deshace con la otra parte de la nota)
        assert ordenado["nota"].round(6).is_monotonic_decreasing
        assert grupo.sort_values("puesto_juego")["nota_juego"].round(6).is_monotonic_decreasing
        jugados = grupo["partidos_equivalentes"]
        assert np.allclose(grupo["participacion"], indice.percentil(jugados, jugados))
        # nadie juega mas partidos que los que cuentan sus minutos a 90 por partido, y la
        # diferencia son las prorrogas
        assert (jugados <= grupo["minutos"] / 90 + 1e-6).all()
        assert (jugados >= grupo["minutos"] / 120 - 1e-6).all()
        # la nota media de un puesto es 50 por construccion
        assert grupo["nota"].mean() == pytest.approx(50.0, abs=1.5)
        # quien tiene la mejor nota del puesto es mejor que casi todos, y al reves
        assert ordenado["percentil_nota"].iloc[0] == pytest.approx(100 - 50 / len(grupo))
        assert ordenado["percentil_nota"].iloc[-1] == pytest.approx(50 / len(grupo))
    assert (ranking["puesto_repartido"] == (ranking["cuota_grupo"] < indice.CUOTA_DE_PUESTO_CLARO)).all()
    assert notas["nota"].between(0, 100).all()
    assert (notas["minutos"] >= indice.MINUTOS_PARTIDO).all()
    # fuera de su puesto: se lista desde 90 minutos y solo hay nota desde 180
    otros = resultado["otros"]
    assert (otros["grupo"] != otros["grupo_principal"]).all()
    assert (otros["minutos"] >= MINUTOS_PARA_LISTAR_PUESTO).all()
    assert (otros["nota_juego"].notna() == (otros["minutos"] >= MINUTOS_EN_EL_PUESTO)).all()


@pytest.mark.datos
@pytest.mark.instantanea
def test_instantanea_del_ranking(resultado, jugadores, jugador_partido):
    ranking = resultado["ranking"]
    # se quedan fuera tres con minutos que repartieron el torneo entre dos puestos
    con_minutos = jugadores[jugadores["minutos"] >= MINUTOS_MINIMOS]
    fuera = set(con_minutos["nombre"]) - set(ranking["nombre"])
    assert len(ranking) == 174 and len(ranking) == len(con_minutos) - 3
    assert fuera == {"Kaan Ayhan", "Joško Gvardiol", "Scott McTominay"}
    # Guler entra por los minutos sueltos de centrocampista, que se suman a su puesto
    guler = ranking.set_index("nombre").loc["Arda Güler"]
    assert guler["grupo"] == "Delantero" and guler["minutos_puesto"] == pytest.approx(180.2, abs=0.1)
    assert guler["puesto_repartido"] and guler["muestra_corta"]
    # se avisa de quien reparte el torneo entre dos puestos (Mbappe, delantero por 14 minutos)
    repartidos = set(ranking.loc[ranking["puesto_repartido"], "nombre"])
    assert {"Kylian Mbappé", "Bukayo Saka"} <= repartidos and len(repartidos) <= 7
    # los dos goles de Bellingham cuentan en su puesto: uno lo marco en un rato suelto en otro
    en_su_puesto = indice.elegibles(jugadores, jugador_partido).set_index("nombre")
    assert en_su_puesto.loc["Jude Bellingham", "goles"] == 2
    assert en_su_puesto.loc["Jude Bellingham", "minutos_puesto"] == pytest.approx(
        en_su_puesto.loc["Jude Bellingham", "minutos"])
    otros = resultado["otros"]
    con_nota = otros[otros["nota_juego"].notna()].set_index("nombre")["grupo"]
    assert con_nota["Bukayo Saka"] == "Lateral" and con_nota["Kyle Walker"] == "Central"


def test_la_participacion_premia_a_quien_mas_jugo():
    # con el mismo juego, queda por delante quien mas partidos jugo
    juego, participacion = pd.Series([70.0, 70.0]), pd.Series([20.0, 90.0])
    nota = indice.con_participacion(juego, participacion)
    assert nota.tolist() == pytest.approx([65.0, 72.0])
    # sin peso, la nota es la del juego
    assert indice.con_participacion(juego, participacion, peso=0.0).tolist() == [70.0, 70.0]


def test_un_partido_entero_vale_uno_con_prorroga_o_sin_ella():
    jugado = pd.DataFrame({
        # partido 1, de 90 minutos; partido 2, con prorroga. El jugador 3 juega el segundo
        # en dos puestos y el 4 solo media hora
        "partido_id": [1, 1, 2, 2, 2, 2, 2],
        "jugador_id": [1, 2, 1, 2, 3, 3, 4],
        "grupo": ["Central", "Lateral", "Central", "Lateral", "Lateral", "Central", "Central"],
        "minutos": [90.0, 45.0, 120.0, 90.0, 60.0, 60.0, 30.0]})
    jugados = indice.partidos_equivalentes(jugado)
    assert jugados[1] == pytest.approx(2.0)             # 210 minutos, dos partidos enteros
    assert jugados[2] == pytest.approx(0.5 + 0.75)
    assert jugados[3] == pytest.approx(1.0)             # un partido entero entre dos puestos
    assert jugados[4] == pytest.approx(0.25)


@pytest.mark.datos
@pytest.mark.hecho_externo
def test_la_prorroga_no_cuenta_como_un_partido_mas(resultado):
    ranking = resultado["ranking"].set_index("nombre")
    jugados = ranking["partidos_equivalentes"]
    # Inglaterra jugo dos prorrogas y Francia una: siete y seis partidos, no mas
    assert jugados["Jordan Pickford"] == pytest.approx(7.0)
    assert jugados["Mike Maignan"] == pytest.approx(6.0)
    # Eslovenia cayo en octavos en la prorroga: cuatro partidos, como Dinamarca en 90 minutos
    assert jugados["Jan Oblak"] == jugados["Kasper Schmeichel"] == pytest.approx(4.0)
    assert ranking.loc["Jan Oblak", "participacion"] == ranking.loc[
        "Kasper Schmeichel", "participacion"]


@pytest.mark.datos
@pytest.mark.instantanea
def test_los_minutos_cambian_el_orden_sin_rehacerlo(resultado):
    ranking = resultado["ranking"].set_index("nombre")
    # Yamal (5,3 partidos equivalentes) pasa por delante de Baumgartner (3,2), que tenia
    # mejor juego
    assert ranking.loc["Christoph Baumgartner", "nota_juego"] > ranking.loc[
        "Lamine Yamal", "nota_juego"]
    assert ranking.loc["Lamine Yamal", "puesto"] < ranking.loc["Christoph Baumgartner", "puesto"]
    # pero el orden sigue saliendo sobre todo del juego: donde mas cambia es entre los
    # delanteros, que son 15 y con notas muy juntas
    cambio = (ranking["puesto"] - ranking["puesto_juego"]).abs()
    assert cambio.mean() < 3 and cambio.max() <= 10
    por_puesto = ranking.groupby("grupo")[["nota", "nota_juego"]].corr(method="spearman")
    parecido = por_puesto.xs("nota_juego", level=1)["nota"]
    assert parecido.min() > 0.8 and parecido.drop("Delantero").min() > 0.9


@pytest.mark.datos
@pytest.mark.invariante
def test_el_detalle_explica_la_nota_del_juego(resultado, jugadores, jugador_partido):
    del_torneo = jugador_partido
    ranking = resultado["ranking"].set_index("jugador_id")
    detalle = indice.detalle(jugadores, del_torneo)
    assert set(detalle["jugador_id"]) == set(ranking.index)
    assert detalle["percentil"].dropna().between(0, 100).all()
    assert detalle["nota_dimension"].between(0, 100).all()
    # una fila por metrica de la plantilla del puesto
    por_jugador = detalle.groupby("jugador_id")
    assert (por_jugador.size() == por_jugador["grupo"].first().map(
        lambda grupo: len(indice.metricas(grupo)))).all()
    # los pesos de las dimensiones de cada jugador suman 1 y sus puntos, su nota del juego
    dimensiones = detalle.drop_duplicates(["jugador_id", "dimension"]).groupby("jugador_id")
    assert np.allclose(dimensiones["peso_dimension"].sum(), 1.0)
    puntos = dimensiones["puntos_dimension"].sum()
    assert np.allclose(puntos, ranking["nota_juego"].reindex(puntos.index))
    # la nota de cada dimension es la que lleva el ranking en su columna
    un_central = detalle[(detalle["grupo"] == "Central") & (detalle["dimension"] == "Defensa")]
    de_la_dimension = un_central.drop_duplicates("jugador_id").set_index("jugador_id")
    assert np.allclose(de_la_dimension["nota_dimension"],
                       ranking.loc[de_la_dimension.index, "Defensa"])
    # en una metrica en la que menos es mejor, quien menos tiene es quien mas percentil saca
    perdidas = detalle[(detalle["metrica"] == "perdidas_90") & (detalle["grupo"] == "Lateral")]
    assert not perdidas["mas_es_mejor"].any()
    assert perdidas.sort_values("valor")["percentil"].is_monotonic_decreasing


@pytest.mark.datos
@pytest.mark.invariante
def test_lo_que_acompana_a_la_nota(resultado, jugadores, jugador_partido):
    ranking = resultado["ranking"]
    # la parte de las diferencias que sale de cada dimension suma 1 en cada puesto
    partes = indice.partes_efectivas(ranking)
    assert np.allclose(partes.groupby("grupo")["parte_efectiva"].sum(), 1.0)
    assert len(partes) == sum(len(PLANTILLAS[grupo]) for grupo in GRUPOS)
    # el puesto a igualdad de posesion es otra ordenacion completa de cada puesto
    for _, grupo in ranking.groupby("grupo"):
        assert sorted(grupo["puesto_posesion"]) == list(range(1, len(grupo) + 1))
    # a los porteros no les cambia: su plantilla no tiene volumen con balon
    porteros = ranking[ranking["grupo"] == "Portero"]
    assert (porteros["puesto_posesion"] == porteros["puesto"]).all()
    assert ranking["posesion"].between(0.2, 0.8).all()
    assert (ranking["minutos_suplente"] <= ranking["minutos"] + 1e-6).all()
    # el percentil dentro del subrol solo se da en subroles con bastantes jugadores
    del_subrol = ranking.groupby(["grupo", "subrol"])["percentil_nota_subrol"].agg(["size", "count"])
    assert (del_subrol.loc[del_subrol["size"] < indice.JUGADORES_DE_UN_SUBROL, "count"] == 0).all()
    assert ranking["percentil_nota_subrol"].dropna().between(0, 100).all()
    # el margen de cada puesto: una fila por puesto, y la misma con la misma semilla
    remuestreo = indice.remuestrear(jugadores, jugador_partido, ranking, replicas=60)
    margen = indice.margenes(remuestreo)
    assert margen["grupo"].tolist() == list(GRUPOS)
    assert (margen["jugadores"] == ranking.groupby("grupo").size().reindex(GRUPOS).to_numpy()).all()
    assert (margen[["margen_nota", "margen_puesto"]] > 0).all().all()
    assert margen[["primero_se_mantiene", "tres_primeros_se_mantienen"]].stack().between(0, 1).all()
    pd.testing.assert_frame_equal(margen, indice.margenes(indice.remuestrear(
        jugadores, jugador_partido, ranking, replicas=60)))
    # la etiqueta de tercio superior: un tercio de cada puesto, sin porteros, y con la parte
    # de las replicas en que cada uno la conserva
    de_campo = ranking[ranking["grupo"] != "Portero"]
    assert ranking.loc[ranking["grupo"] == "Portero",
                       ["tercio_superior", "prob_tercio_superior"]].isna().all().all()
    assert (de_campo["tercio_superior"]
            == (de_campo["percentil_nota"] >= indice.TERCIO_SUPERIOR)).all()
    por_puesto = de_campo.groupby("grupo")["tercio_superior"].agg(["sum", "size"])
    assert ((por_puesto["sum"] / por_puesto["size"]).between(0.30, 0.37)).all()
    assert de_campo["prob_tercio_superior"].between(0, 1).all()
    arriba = de_campo["tercio_superior"].astype(bool)
    assert de_campo.loc[arriba, "prob_tercio_superior"].mean() > de_campo.loc[
        ~arriba, "prob_tercio_superior"].mean() + 0.3
    # quien queda fuera del ranking esta en su lista, con su motivo
    fuera = indice.fuera_del_ranking(jugadores, jugador_partido)
    assert set(fuera["jugador_id"]) == set(jugadores["jugador_id"]) - set(ranking["jugador_id"])
    assert set(fuera["motivo"]) == {indice.POCOS_MINUTOS, indice.POCO_EN_SU_PUESTO}
