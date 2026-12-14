"""Infravalorados: valor frente al esperado, situacion de cada jugador, categorias y
seguimiento."""
import numpy as np
import pandas as pd
import pytest

from euro2024 import infravalorados
from euro2024.infravalorados import DEPENDE, INFRAVALORADO, SIN_TORNEO, VALOR_NORMAL


def test_nivel_de_liga():
    ligas = pd.Series(["ES1", "GB1", "NL1", "SA1", "segunda", None, "DK1"])
    # cada una de las cinco grandes por separado
    assert infravalorados.nivel_de_liga(ligas).tolist() == [
        "ES1", "GB1", "media", "media", "segunda", "no seguida", "resto"]
    assert set(infravalorados.nivel_de_liga(ligas)) <= set(infravalorados.NIVELES)
    # y en los tres grupos con los que se comprueba la estabilidad
    assert infravalorados.nivel_agrupado(ligas).tolist() == [
        "grande", "grande", "media", "media", "otra", "otra", "otra"]


def _de_campo(n=80):
    """Jugadores inventados cuyo valor depende solo de la edad, el puesto y la liga."""
    generador = np.random.default_rng(7)
    tabla = pd.DataFrame({
        "jugador_id": np.arange(n), "edad": generador.uniform(18, 35, n),
        "grupo": generador.choice(infravalorados.PUESTOS, n),
        "nivel_liga": generador.choice(["ES1", "GB1", "media", "resto"], n)})
    logaritmo = (17.0 - 0.02 * (tabla["edad"] - 26) ** 2
                 + 0.5 * (tabla["grupo"] == "Delantero") - 1.2 * (tabla["nivel_liga"] == "resto")
                 + 0.4 * (tabla["nivel_liga"] == "GB1"))
    return tabla.assign(valor_previo=np.exp(logaritmo))


def test_el_valor_esperado_recupera_una_regla_conocida():
    campo = _de_campo()
    esperado, explicado = infravalorados.valor_esperado(campo)
    assert np.allclose(esperado, campo["valor_previo"])
    assert explicado == pytest.approx(1.0)
    # quien vale la mitad de lo que marca la regla queda en 0,5 veces lo esperado (casi: el
    # tambien entra en la estimacion)
    campo.loc[0, "valor_previo"] /= 2
    esperado, _ = infravalorados.valor_esperado(campo)
    assert campo.loc[0, "valor_previo"] / esperado[0] == pytest.approx(0.5, abs=0.08)


def test_juntar_las_ligas_grandes_cambia_el_valor_esperado():
    """Con la Premier junto a La Liga, un jugador de la Premier parece mas caro de lo
    normal y uno de La Liga, mas barato."""
    campo = _de_campo()
    campo["nivel_agrupado"] = campo["nivel_liga"].replace({"ES1": "grande", "GB1": "grande"})
    agrupado, explicado = infravalorados.valor_esperado(campo, "nivel_agrupado")
    assert explicado < 0.999
    veces = campo["valor_previo"] / agrupado
    assert veces[campo["nivel_liga"] == "GB1"].mean() > 1.05
    assert veces[campo["nivel_liga"] == "ES1"].mean() < 0.95


def test_el_cambio_esperado_descuenta_la_edad_y_el_valor():
    campo = _de_campo()
    # el valor se multiplica por 2 a los 18 anos y baja con la edad; uno no tiene control
    campo["valor_jun_2026"] = campo["valor_previo"] * np.exp(0.7 - 0.08 * (campo["edad"] - 18))
    campo.loc[3, "valor_jun_2026"] = np.nan
    cambio = infravalorados.cambio_esperado(campo)
    assert pd.isna(cambio[3])
    con_control = campo.drop(index=3)
    assert np.allclose(cambio.drop(index=3),
                       con_control["valor_jun_2026"] / con_control["valor_previo"])


def _mercado_inventado():
    """Diez centrales de 25 anos de la misma liga que valen 10 millones, y cuatro casos."""
    valores = pd.Series([10e6] * 10 + [3e6, 3e6, 3e6, None])
    despues = valores * np.linspace(0.8, 2.0, 14)        # cada uno cambia de valor a su manera
    return pd.DataFrame({
        "jugador_id": range(1, 15), "edad": [25.0] * 12 + [31.0, 25.0], "club": "C",
        "liga": ["ES1"] * 14, "valor_previo": valores, "fecha_valor_previo": "2024-06-01",
        "valor_previo_antiguo": [False] * 13 + [None],
        **{control: despues for control in infravalorados.CONTROLES}})


def test_situacion_de_cada_jugador_del_ranking():
    mercado = _mercado_inventado()
    jugadores = pd.DataFrame({"jugador_id": range(1, 16), "grupo": ["Central"] * 14 + ["Portero"]})
    ranking = jugadores.assign(
        nombre="J" + jugadores["jugador_id"].astype(str), equipo="E", puesto=range(1, 16),
        nota=60.0, nota_juego=60.0, percentil_nota=50.0, minutos=300.0,
        # el 11 y el 13 estan en el tercio superior; el 12, no
        tercio_superior=[False] * 10 + [True, False, True, True, None],
        prob_tercio_superior=[0.1] * 10 + [0.8, 0.2, 0.9, 0.7, None])
    tabla = infravalorados.situaciones(ranking, jugadores, mercado).set_index("jugador_id")
    assert len(tabla) == 15                                     # nadie desaparece
    assert tabla.loc[1, "situacion"] == VALOR_NORMAL
    assert tabla.loc[11, "situacion"] == INFRAVALORADO           # barato y en el tercio superior
    assert tabla.loc[11, "veces_lo_esperado"] < infravalorados.TOPE
    assert tabla.loc[11, "prob_tercio_superior"] == 0.8
    assert tabla.loc[12, "situacion"] == SIN_TORNEO              # barato, pero no tan arriba
    assert tabla.loc[13, "situacion"] == infravalorados.MAYOR    # ya tenia 31 anos
    assert tabla.loc[14, "situacion"] == infravalorados.SIN_VALORACION
    assert tabla.loc[15, "situacion"] == infravalorados.PORTERO
    assert pd.isna(tabla.loc[15, "veces_lo_esperado"])
    # la lista son los infravalorados, y va la primera
    lista = infravalorados.tabla(tabla.reset_index())
    assert lista["jugador_id"].tolist() == [11] and "situacion" not in lista.columns
    assert infravalorados.tabla(tabla.reset_index(), DEPENDE).empty


def test_quien_solo_es_barato_con_una_agrupacion_va_aparte():
    """Barato con las ligas juntas y no con su liga por separado: depende de la agrupacion."""
    filas = pd.DataFrame({
        "jugador_id": [1, 2, 3, 4], "nombre": list("ABCD"), "equipo": "E", "grupo": "Central",
        "puesto": [1, 2, 3, 4], "nota": 70.0, "nota_juego": 70.0, "percentil_nota": 80.0,
        "tercio_superior": [True, True, True, False], "prob_tercio_superior": 0.6,
        "minutos": 300.0})
    campo = pd.DataFrame({
        "jugador_id": [1, 2, 3, 4], "veces_lo_esperado": [0.5, 0.8, 0.5, 0.5],
        "veces_lo_esperado_agrupadas": [0.6, 0.5, 0.9, 0.6]})
    situacion = []
    for fila in filas.merge(campo).itertuples():
        separadas = fila.veces_lo_esperado <= infravalorados.TOPE
        agrupadas = fila.veces_lo_esperado_agrupadas <= infravalorados.TOPE
        situacion.append(INFRAVALORADO if separadas and agrupadas and fila.tercio_superior
                         else DEPENDE if fila.tercio_superior else SIN_TORNEO)
    assert situacion == [INFRAVALORADO, DEPENDE, DEPENDE, SIN_TORNEO]


def test_seguimiento_frente_a_los_igual_de_baratos():
    """Tres de la lista que doblan su valor frente a cuatro igual de baratos que lo
    mantienen; quien valia lo normal, o es barato con una sola agrupacion, no entra."""
    situacion = [INFRAVALORADO] * 3 + [SIN_TORNEO] * 5 + [VALOR_NORMAL]
    tabla = pd.DataFrame({"situacion": situacion, "valor_previo": 10.0,
                          "veces_lo_esperado": 0.5, "veces_lo_esperado_agrupadas": 0.5})
    tabla.loc[7, "veces_lo_esperado"] = 0.9          # barato solo con las ligas agrupadas
    en_la_lista = tabla["situacion"] == INFRAVALORADO
    for control, de_la_lista, del_resto in (("valor_dic_2024", 15.0, 10.0),
                                            ("valor_jun_2025", 18.0, 11.0),
                                            ("valor_dic_2025", 19.0, 9.0),
                                            ("valor_jun_2026", 20.0, 10.0)):
        tabla[control] = np.where(en_la_lista, de_la_lista, del_resto)
    tabla.loc[2, "valor_jun_2026"] = np.nan          # uno de la lista ya no tiene valor
    resumen = infravalorados.seguimiento(tabla).set_index(["desde", "hasta"])
    assert list(resumen.index) == [("previo", "dic_2024"), ("previo", "jun_2025"),
                                   ("previo", "dic_2025"), ("previo", "jun_2026"),
                                   ("dic_2024", "jun_2026")]
    primero, ultimo = resumen.loc[("previo", "dic_2024")], resumen.loc[("previo", "jun_2026")]
    assert primero["infravalorados"] == 3 and primero["igual_de_baratos"] == 4
    assert primero["mediana_infravalorados"] == pytest.approx(1.5)
    assert primero["mediana_igual_de_baratos"] == pytest.approx(1.0)
    assert ultimo["infravalorados"] == 2 and ultimo["mediana_infravalorados"] == pytest.approx(2.0)
    despues = resumen.loc[("dic_2024", "jun_2026")]
    assert despues["mediana_infravalorados"] == pytest.approx(20 / 15)
    # describe: no hay ninguna columna de significacion
    assert not [c for c in resumen.columns if c.startswith("p_")]


@pytest.fixture(scope="module")
def infravalorados_del_torneo(resultado, jugadores, mercado_del_torneo):
    _, valores = mercado_del_torneo
    campo = infravalorados.de_campo(jugadores, valores)
    de_cada_jugador = infravalorados.situaciones(resultado["ranking"], jugadores, valores)
    return campo, de_cada_jugador, infravalorados.tabla(de_cada_jugador)


@pytest.mark.datos
@pytest.mark.invariante
def test_infravalorados_del_torneo(infravalorados_del_torneo, resultado):
    campo, de_cada_jugador, tabla = infravalorados_del_torneo
    assert (campo["grupo"] != "Portero").all() and campo["valor_previo"].gt(0).all()
    # ningun jugador del ranking desaparece: cada uno tiene su situacion
    assert de_cada_jugador["jugador_id"].is_unique
    assert set(de_cada_jugador["jugador_id"]) == set(resultado["ranking"]["jugador_id"])
    assert de_cada_jugador["situacion"].notna().all()
    porteros = de_cada_jugador[de_cada_jugador["grupo"] == "Portero"]
    assert (porteros["situacion"] == infravalorados.PORTERO).all()
    assert porteros["veces_lo_esperado"].isna().all()
    # el valor esperado sale de todos los jugadores de campo del torneo, suplentes
    # incluidos, y entre ellos la media del logaritmo de "veces lo esperado" es cero
    for nivel in ("nivel_liga", "nivel_agrupado"):
        veces = campo["valor_previo"] / infravalorados.valor_esperado(campo, nivel)[0]
        assert np.log(veces).mean() == pytest.approx(0.0, abs=1e-9)
    # la lista es la definicion: barato con las dos agrupaciones de ligas, menor de 30 anos
    # y en el tercio superior de su puesto
    assert set(tabla["jugador_id"]) == set(
        de_cada_jugador.loc[de_cada_jugador["situacion"] == INFRAVALORADO, "jugador_id"])
    veces = tabla[["veces_lo_esperado", "veces_lo_esperado_agrupadas"]]
    assert (veces.max(axis=1) <= infravalorados.TOPE).all()
    assert (tabla["edad"] < infravalorados.EDAD_MAXIMA).all()
    assert tabla["tercio_superior"].all() and tabla["prob_tercio_superior"].between(0, 1).all()
    # quien depende de como se agrupen las ligas es barato con una sola de las dos
    aparte = infravalorados.tabla(de_cada_jugador, DEPENDE)
    veces = aparte[["veces_lo_esperado", "veces_lo_esperado_agrupadas"]]
    assert ((veces.min(axis=1) <= infravalorados.TOPE)
            & (veces.max(axis=1) > infravalorados.TOPE)).all()
    assert aparte["tercio_superior"].all() and (aparte["edad"] < infravalorados.EDAD_MAXIMA).all()
    # el seguimiento compara a los de la lista con los demas igual de baratos
    resumen = infravalorados.seguimiento(de_cada_jugador)
    assert (resumen["infravalorados"] <= len(tabla)).all()


@pytest.mark.datos
@pytest.mark.hecho_externo
def test_valor_de_mercado_de_ndoye(infravalorados_del_torneo):
    """Ndoye valia 14 millones antes del torneo y 32 en junio de 2026 (Transfermarkt)."""
    _, de_cada_jugador, _ = infravalorados_del_torneo
    ndoye = de_cada_jugador.set_index("nombre").loc["Dan Ndoye"]
    assert ndoye["valor_previo"] == 14e6
    assert ndoye["cambio_jun_2026"] == pytest.approx(32 / 14)


@pytest.mark.datos
@pytest.mark.instantanea
def test_instantanea_de_los_infravalorados(infravalorados_del_torneo):
    campo, de_cada_jugador, tabla = infravalorados_del_torneo
    assert len(campo) == 449
    # con las ligas separadas el valor esperado explica mas que con ellas agrupadas
    assert infravalorados.valor_esperado(campo)[1] == pytest.approx(0.62, abs=0.01)
    assert infravalorados.valor_esperado(campo, "nivel_agrupado")[1] == pytest.approx(0.56,
                                                                                      abs=0.01)
    assert set(tabla["nombre"]) == {"Giorgi Kochorashvili", "Breel Embolo", "Jaka Bijol"}
    aparte = infravalorados.tabla(de_cada_jugador, DEPENDE).set_index("nombre")
    assert set(aparte.index) == {"Dan Ndoye", "Christoph Baumgartner"}
    # Ndoye se queda fuera con las ligas separadas por una centesima
    assert aparte.loc["Dan Ndoye", "veces_lo_esperado"] == pytest.approx(0.68, abs=0.005)
    assert aparte.loc["Dan Ndoye", "veces_lo_esperado_agrupadas"] == pytest.approx(0.44, abs=0.01)
    por_nombre = de_cada_jugador.set_index("nombre")
    # Vavro rindio, pero valia mas de lo normal para un central de su liga; De Vrij valia
    # poco para su edad, pero tenia 32 anos
    assert por_nombre.loc["Denis Vavro", "situacion"] == VALOR_NORMAL
    assert por_nombre.loc["Stefan de Vrij", "situacion"] == infravalorados.MAYOR
    # de los 106 que podian entrar, 18 eran baratos con las dos agrupaciones y 3 acabaron
    # en el tercio superior de su puesto
    pueden = de_cada_jugador[de_cada_jugador["situacion"].isin(
        [INFRAVALORADO, DEPENDE, SIN_TORNEO, VALOR_NORMAL])]
    baratos = pueden[["veces_lo_esperado", "veces_lo_esperado_agrupadas"]].max(axis=1) <= (
        infravalorados.TOPE)
    assert len(pueden) == 106 and baratos.sum() == 18
