"""Cifras del README, calculadas con las salidas del proyecto.

El README no se escribe a mano: sale de `docs/README.plantilla.md`, en la que cada cifra es
una marca `{{clave}}`, y este modulo calcula el valor de cada clave con las tablas
publicadas en outputs/ (y, para dos recuentos, con las tablas por partido de
data/intermedio). Asi ninguna cifra del README se queda sin el codigo que la genera, y si el
metodo cambia, el README cambia con el. `python main.py --paso cifras` publica las cifras en
outputs/cifras_readme.csv y rehace el README.

Las cifras van como texto, con el formato con el que se leen en el README (en ingles: punto
decimal y coma de millares).
"""
import re

import numpy as np
import pandas as pd

from euro2024 import indice, infravalorados
from euro2024.configuracion import GRUPOS, PESO_PARTICIPACION

MARCA = re.compile(r"\{\{(\w+)\}\}")
# nombre corto de cada puesto en las claves
CLAVE_DE_GRUPO = {"Portero": "portero", "Central": "central", "Lateral": "lateral",
                  "Centrocampista": "centrocampista", "Mediapunta/Extremo": "mediapunta",
                  "Delantero": "delantero"}
DE_CAMPO = [grupo for grupo in GRUPOS if grupo != "Portero"]
# como se nombra en el README a los jugadores de cada puesto
EN_INGLES = {"Portero": "goalkeepers", "Central": "centre backs", "Lateral": "full backs",
             "Centrocampista": "midfielders",
             "Mediapunta/Extremo": "attacking midfielders and wingers", "Delantero": "strikers"}
# hasta cuanto pueden separarse el peso declarado y la parte efectiva de una dimension para
# decir que en un puesto los pesos se cumplen
PESOS_CERCA = 0.10


def n(valor, decimales=0):
    """Numero con el formato del README."""
    return f"{valor:,.{decimales}f}"


def por_ciento(proporcion):
    return f"{100 * proporcion:.0f}%"


def ordinal(numero):
    """"1st", "2nd", "3rd", "4th"..."""
    numero = int(numero)
    if 10 <= numero % 100 <= 20:
        return f"{numero}th"
    return f"{numero}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(numero % 10, 'th') }"


def parte(proporcion):
    """Parte de las diferencias que explica una dimension; "nothing" si no llega al 1 %."""
    return por_ciento(proporcion) if proporcion >= 0.005 else "nothing"


def millones(euros):
    """Valor de mercado en millones, sin decimales si es entero."""
    return f"{euros / 1e6:g}"


def _del_ranking(ranking, margen, pesos):
    """Los primeros de cada puesto, el margen y lo que acompana a la nota."""
    c = {"jugadores_ranking": n(len(ranking))}
    for grupo in GRUPOS:
        clave = CLAVE_DE_GRUPO[grupo]
        suyos = ranking[ranking["grupo"] == grupo].sort_values("puesto")
        del_margen = margen.set_index("grupo").loc[grupo]
        c[f"jugadores_{clave}"] = n(len(suyos))
        for fila in suyos.head(3).itertuples():
            c[f"{clave}_{fila.puesto}"] = f"{fila.nombre} ({fila.nota:.0f})"
        c[f"margen_nota_{clave}"] = n(del_margen["margen_nota"])
        c[f"margen_puesto_{clave}"] = n(del_margen["margen_puesto"])
        c[f"primero_se_mantiene_{clave}"] = por_ciento(del_margen["primero_se_mantiene"])
    c["margen_nota_min"] = n(margen["margen_nota"].min())
    c["margen_nota_max"] = n(margen["margen_nota"].max())
    c["margen_puesto_min"] = n(margen["margen_puesto"].min())
    c["margen_puesto_max"] = n(margen["margen_puesto"].max())
    de_campo = ranking[ranking["grupo"] != "Portero"]
    c["mejor_nota_de_campo"] = n(de_campo["nota"].max())
    c["en_el_tercio_superior"] = n(de_campo["tercio_superior"].eq(True).sum())
    arriba = de_campo[de_campo["tercio_superior"].eq(True)]
    c["tercio_superior_poco_firmes"] = n((arriba["prob_tercio_superior"] < 0.5).sum())
    abajo = de_campo[de_campo["tercio_superior"].eq(False)]
    c["fuera_del_tercio_que_lo_alcanzan"] = n((abajo["prob_tercio_superior"] > 0.5).sum())
    # los dos primeros laterales, con un decimal: estan empatados
    laterales = ranking[ranking["grupo"] == "Lateral"].sort_values("puesto")
    c["lateral_1_nota"] = n(laterales["nota"].iloc[0], 1)
    c["lateral_2_nota"] = n(laterales["nota"].iloc[1], 1)
    c["laterales_diferencia"] = n(laterales["nota"].iloc[0] - laterales["nota"].iloc[1], 2)
    c["lateral_1_sigue_arriba"] = por_ciento(laterales["prob_tercio_superior"].iloc[0])
    c["lateral_2_sigue_arriba"] = por_ciento(laterales["prob_tercio_superior"].iloc[1])

    # la participacion: cuanto mueve la nota y a quien
    partes, cambios, primeros_distintos = [], [], []
    for grupo, suyos in ranking.groupby("grupo", sort=False):
        covarianza = np.cov(suyos["participacion"], suyos["nota"], ddof=0)[0, 1]
        partes.append(PESO_PARTICIPACION * covarianza / suyos["nota"].var(ddof=0))
        cambios.append((suyos["puesto"] - suyos["puesto_juego"]).abs())
        if suyos.loc[suyos["puesto"] == 1, "puesto_juego"].iloc[0] != 1:
            primeros_distintos.append(grupo)
    cambios = pd.concat(cambios)
    c["participacion_parte_min"] = por_ciento(min(partes))
    c["participacion_parte_max"] = por_ciento(max(partes))
    c["participacion_cambio_medio"] = n(cambios.mean(), 1)
    c["participacion_cambio_max"] = n(cambios.max())
    c["participacion_primeros_distintos"] = n(len(primeros_distintos))
    c["participacion_primeros_distintos_nombres"] = _enumerar(
        EN_INGLES[grupo] for grupo in primeros_distintos)

    # la posesion
    correlaciones, movidos = [], []
    for grupo in DE_CAMPO:
        suyos = ranking[ranking["grupo"] == grupo]
        correlaciones.append(suyos["nota_juego"].corr(suyos["posesion"]))
        movidos.append((suyos["puesto"] - suyos["puesto_posesion"]).abs())
    movidos = pd.concat(movidos)
    c["posesion_correlacion_min"] = n(min(correlaciones), 2)
    c["posesion_correlacion_max"] = n(max(correlaciones), 2)
    c["posesion_cambio_medio"] = n(movidos.mean(), 1)
    c["posesion_cambio_max"] = n(movidos.max())

    # lo que decide de verdad cada dimension, frente a lo declarado
    efectiva = pesos.drop_duplicates(["grupo", "dimension"]).set_index(["grupo", "dimension"])
    for grupo, dimension, clave in (
            ("Delantero", "Finalizacion", "delantero_finalizacion"),
            ("Portero", "Paradas", "portero_paradas"),
            ("Centrocampista", "Progresion", "centrocampista_progresion"),
            # y las que deciden mucho menos de lo que pesan
            ("Centrocampista", "Creacion y llegada", "centrocampista_creacion"),
            ("Portero", "Dominio del area", "portero_dominio"),
            ("Delantero", "Juego de espaldas", "delantero_espaldas"),
            ("Delantero", "Asociacion", "delantero_asociacion")):
        c[f"efectiva_{clave}"] = parte(efectiva.loc[(grupo, dimension), "parte_efectiva"])
        c[f"declarada_{clave}"] = por_ciento(efectiva.loc[(grupo, dimension), "peso_dimension"])
    # lo que explicaria la dimension que mas pesa si las dimensiones no tuvieran relacion
    # entre si: su peso al cuadrado entre la suma de los cuadrados
    for grupo, dimension, clave in (("Delantero", "Finalizacion", "delantero_finalizacion"),
                                    ("Portero", "Paradas", "portero_paradas"),
                                    ("Centrocampista", "Progresion", "centrocampista_progresion")):
        al_cuadrado = indice.pesos_de_las_dimensiones(grupo) ** 2
        c[f"independiente_{clave}"] = por_ciento(al_cuadrado[dimension] / al_cuadrado.sum())
    # y la dimension que va al reves que otra: en los centrocampistas, crear frente a recuperar
    centrocampistas = ranking[ranking["grupo"] == "Centrocampista"]
    c["correlacion_centrocampista_creacion"] = n(
        centrocampistas["Creacion y llegada"].corr(centrocampistas["Recuperacion"]), 2)
    diferencia = (efectiva["parte_efectiva"] - efectiva["peso_dimension"]).abs()
    cerca = diferencia.groupby("grupo").max() <= PESOS_CERCA
    c["puestos_con_pesos_cumplidos"] = n(cerca.sum())
    c["puestos_con_pesos_cumplidos_nombres"] = _enumerar(
        EN_INGLES[grupo] for grupo in GRUPOS if cerca[grupo])
    c["puestos_sin_pesos_cumplidos"] = n((~cerca).sum())
    return c


def _de_los_porteros(ranking):
    porteros = ranking[ranking["grupo"] == "Portero"].sort_values("puesto").reset_index(drop=True)
    tiros = porteros["tiros_a_puerta_recibidos"]
    por_tiro = porteros["goles_evitados"] / tiros
    veces = porteros["goles_evitados"] / porteros["margen_goles_evitados"]
    c = {"porteros_tiros_min": n(tiros.min()), "porteros_tiros_max": n(tiros.max()),
         "porteros_tiros_mediana": n(tiros.median()),
         "porteros_varianza_observada": n(por_tiro.var(ddof=1), 4),
         "porteros_varianza_por_azar": n(((porteros["margen_goles_evitados"] / tiros) ** 2).mean(), 4),
         "porteros_max_veces_margen": n(veces.abs().max(), 2),
         "porteros_max_veces_margen_nombre": porteros.loc[veces.abs().idxmax(), "nombre"],
         "porteros_evitados_de_media": n(porteros["goles_evitados"].mean(), 2)}
    # un gol encajado de mas o de menos: el puesto de cada portero con los demas como estan
    pesos = indice.pesos_de_las_dimensiones("Portero")
    horquillas = []
    for i in range(len(porteros)):
        puestos = []
        for gol in (-1.0, 1.0):
            otros = por_tiro.copy()
            otros[i] = (porteros.loc[i, "goles_evitados"] - gol) / tiros[i]
            paradas = indice.percentil(otros, otros)
            juego = (pesos["Paradas"] * paradas
                     + pesos["Dominio del area"] * porteros["Dominio del area"]
                     + pesos["Juego con el pie"] * porteros["Juego con el pie"])
            nota = indice.con_participacion(juego, porteros["participacion"])
            puestos.append(int((nota > nota[i]).sum()) + 1)
        horquillas.append((puestos[1] - puestos[0], puestos[0], puestos[1]))
    c["porteros_un_gol_mediana"] = n(np.median([h[0] for h in horquillas]))
    actual = porteros["puesto"].to_numpy()
    c["porteros_un_gol_menos_mediana"] = n(np.median(actual - [h[1] for h in horquillas]))
    c["porteros_un_gol_mas_mediana"] = n(np.median([h[2] for h in horquillas] - actual))
    ejemplo = int(tiros.idxmin())            # el que menos tiros recibio
    c["porteros_ejemplo_nombre"] = porteros.loc[ejemplo, "nombre"]
    c["porteros_ejemplo_puesto"] = ordinal(porteros.loc[ejemplo, "puesto"])
    c["porteros_ejemplo_tiros"] = n(tiros[ejemplo])
    c["porteros_ejemplo_mejor"] = ordinal(horquillas[ejemplo][1])
    c["porteros_ejemplo_peor"] = ordinal(horquillas[ejemplo][2])
    mamardashvili = porteros[porteros["nombre"] == "Giorgi Mamardashvili"].iloc[0]
    c["mamardashvili_puesto"] = ordinal(mamardashvili["puesto"])
    c["mamardashvili_tiros"] = n(mamardashvili["tiros_a_puerta_recibidos"])
    c["mamardashvili_evitados_puesto"] = ordinal(
        (porteros["goles_evitados"] > mamardashvili["goles_evitados"]).sum() + 1)
    return c


def _de_las_estadisticas(ranking, detalle, jugadores, jugador_partido, fuera):
    """Minutos, ratos sueltos, minimo de intentos y definiciones."""
    c = {"jugadores_con_minutos": n(len(jugadores)),
         "fuera_por_repartir_puestos": n((fuera["motivo"] == indice.POCO_EN_SU_PUESTO).sum())}
    en_puesto = indice.en_sus_puestos(jugadores, jugador_partido)
    sueltos = jugador_partido.loc[en_puesto["grupo"] != jugador_partido["grupo"]]
    del_ranking = sueltos[sueltos["jugador_id"].isin(ranking["jugador_id"])]
    c["con_ratos_sueltos"] = n(del_ranking["jugador_id"].nunique())
    c["faltas_recibidas_defendiendo"] = n(
        (jugadores["faltas_recibidas"] - jugadores["faltas_recibidas_ataque"]).sum())
    c["faltas_recibidas"] = n(jugadores["faltas_recibidas"].sum())
    c["bloqueos_ofensivos"] = n(jugadores["bloqueos_ofensivos"].sum())
    c["pases_que_no_son_intentos"] = n((jugadores["pases"] - jugadores["pases_intentados"]).sum())
    # porcentajes que no cuentan por tener menos de cinco intentos
    minimo = min(indice.INTENTOS_MINIMOS.values())
    c["intentos_minimos"] = n(minimo)
    sin_contar = detalle[detalle["metrica"].isin(indice.INTENTOS_MINIMOS)
                         & (detalle["intentos"] < minimo)]
    c["jugadores_con_un_porcentaje_sin_contar"] = n(sin_contar["jugador_id"].nunique())
    centrales = detalle[(detalle["grupo"] == "Central")
                        & (detalle["metrica"] == "entrada_frente_regateado")]
    c["centrales_sin_entradas"] = n((centrales["intentos"] < minimo).sum())
    c["centrales_con_menos_de_10"] = n((centrales["intentos"] < 10).sum())
    # los pases de un jugador de campo del ranking, frente a los tiros de un portero
    pases = jugadores.set_index("jugador_id").loc[
        ranking.loc[ranking["grupo"] != "Portero", "jugador_id"], "pases"]
    c["pases_min"], c["pases_mediana"], c["pases_max"] = (
        n(pases.min()), n(pases.median()), n(pases.max()))
    tiros = jugadores.set_index("jugador_id").loc[
        ranking.loc[ranking["grupo"] == "Delantero", "jugador_id"], "tiros"]
    c["delanteros_tiros_min"], c["delanteros_tiros_mediana"], c["delanteros_tiros_max"] = (
        n(tiros.min()), n(tiros.median(), 1), n(tiros.max()))
    theo = detalle[(detalle["nombre"] == "Theo Hernández") & (detalle["metrica"] == "exito_aereo")]
    c["theo_aereos_disputados"] = n(theo["intentos"].iloc[0])
    c["theo_aereos_ganados"] = n(theo["valor"].iloc[0] * theo["intentos"].iloc[0])
    return c


def _del_remuestreo(remuestreo):
    """Cuantas replicas tiene el remuestreo y, del segundo lateral del ranking, en que parte
    de ellas es el primero."""
    suyos, _, puestos = remuestreo["Lateral"]
    segundo = int(np.flatnonzero(suyos["puesto"].to_numpy() == 2)[0])
    return {"replicas": n(len(puestos)),
            "lateral_2_veces_primero": por_ciento((puestos[:, segundo] == 1).mean())}


def _de_los_subroles(ranking):
    """Diferencias de nota del juego entre subroles del mismo puesto, y casos con nombre."""
    media = ranking.groupby(["grupo", "subrol"])["nota_juego"].mean()
    c = {"carrilero_menos_que_lateral": n(media[("Lateral", "Lateral")]
                                         - media[("Lateral", "Carrilero")]),
         "interior_menos_que_doble_pivote": n(media[("Centrocampista", "Doble pivote")]
                                             - media[("Centrocampista", "Interior")]),
         "dos_puntas_menos_que_punta": n(media[("Delantero", "Punta unico")]
                                         - media[("Delantero", "Dos puntas")]),
         "repartidos": n(ranking["puesto_repartido"].sum())}
    por_nombre = ranking.set_index("nombre")
    for nombre, clave in (("William Saliba", "saliba"), ("Robin Le Normand", "le_normand"),
                          ("Kylian Mbappé", "mbappe")):
        c[f"{clave}_puesto"] = ordinal(por_nombre.loc[nombre, "puesto"])
    # minutos saliendo del banquillo de un jugador de los primeros de su puesto
    olmo = por_nombre.loc["Daniel Olmo"]
    c["olmo_puesto"] = ordinal(olmo["puesto"])
    c["olmo_suplente"] = por_ciento(olmo["minutos_suplente"] / olmo["minutos"])
    mbappe = por_nombre.loc["Kylian Mbappé"]
    c["mbappe_minutos_de_mas"] = n(mbappe["minutos"] * (2 * mbappe["cuota_grupo"] - 1))
    return c


def _de_los_infravalorados(lista, aparte, de_cada_jugador, seguimiento, mercado, jugadores):
    campo = infravalorados.de_campo(jugadores, mercado)
    c = {"valor_jugadores_de_la_regresion": n(len(campo)),
         "valor_explicado_separadas": por_ciento(infravalorados.valor_esperado(campo)[1]),
         "valor_explicado_agrupadas": por_ciento(
             infravalorados.valor_esperado(campo, "nivel_agrupado")[1])}
    pueden = de_cada_jugador[de_cada_jugador["situacion"].isin(
        [infravalorados.INFRAVALORADO, infravalorados.DEPENDE, infravalorados.SIN_TORNEO,
         infravalorados.VALOR_NORMAL])]
    veces = pueden[["veces_lo_esperado", "veces_lo_esperado_agrupadas"]]
    baratos = pueden[veces.max(axis=1) <= infravalorados.TOPE]
    resto = pueden[veces.max(axis=1) > infravalorados.TOPE]
    c["pueden_entrar"] = n(len(pueden))
    c["baratos"] = n(len(baratos))
    c["baratos_arriba"] = por_ciento(baratos["tercio_superior"].eq(True).mean())
    c["no_baratos_arriba"] = por_ciento(resto["tercio_superior"].eq(True).mean())
    c["veces_lo_esperado_mediana"] = n(pueden["veces_lo_esperado"].median(), 2)
    c["baratos_arriba_jugadores"] = n(baratos["tercio_superior"].eq(True).sum())
    c["no_baratos"] = n(len(resto))
    c["no_baratos_arriba_jugadores"] = n(resto["tercio_superior"].eq(True).sum())
    c["baratos_que_subieron"] = n((baratos["cambio_jun_2026"] > 1).sum())
    c["no_baratos_que_subieron"] = n((resto["cambio_jun_2026"] > 1).sum())
    c["infravalorados"] = n(len(lista))
    c["infravalorados_nombres"] = _enumerar(
        f"{f.nombre} ({millones(f.valor_previo)} million)" for f in lista.itertuples())
    c["infravalorados_sigue_arriba"] = _enumerar(
        f"{f.nombre.split()[-1]} {por_ciento(f.prob_tercio_superior)}" for f in lista.itertuples())
    c["dependen_nombres"] = _enumerar(aparte["nombre"])
    c["dependen"] = n(len(aparte))
    ndoye = aparte.set_index("nombre").loc["Dan Ndoye"]
    c["ndoye_veces"] = n(ndoye["veces_lo_esperado"], 2)
    c["ndoye_veces_agrupadas"] = n(ndoye["veces_lo_esperado_agrupadas"], 2)
    c["ndoye_valor_previo"] = millones(ndoye["valor_previo"])
    c["ndoye_valor_final"] = millones(ndoye["valor_jun_2026"])
    ultimo = seguimiento[(seguimiento["desde"] == "previo")].iloc[-1]
    c["seguimiento_lista"] = n(ultimo["mediana_infravalorados"], 1)
    c["seguimiento_resto"] = n(ultimo["mediana_igual_de_baratos"], 1)
    c["seguimiento_resto_jugadores"] = n(ultimo["igual_de_baratos"])
    c["sin_cruzar"] = n((mercado["estado_cruce"] == "no está en la fuente").sum())
    c["revisados_en_julio"] = n(mercado["valor_jul_2024"].notna().sum())
    return c


def _de_los_onces(onces, resumen):
    todos = resumen.set_index("once").loc["Todos los jugadores"]
    varios = onces[onces["onces"] >= 3]
    de_campo = varios[varios["grupo"] != "Portero"]
    mamardashvili = onces.set_index("nombre").loc["Giorgi Mamardashvili"]
    return {"mamardashvili_onces": n(mamardashvili["onces"]),
            "onces_jugadores": n(todos["jugadores"]),
            "onces_en_el_ranking": n(todos["en_el_ranking"]),
            "onces_de_campo": n(todos["de_campo_en_el_ranking"]),
            "onces_tercio_superior": n(todos["en_el_tercio_superior"]),
            "onces_por_minutos": n(todos["tercio_superior_por_minutos"]),
            "onces_por_partidos": n(todos["tercio_superior_por_partidos"]),
            "onces_por_juego": n(todos["tercio_superior_por_juego"]),
            "onces_al_azar": n(todos["tercio_superior_al_azar"]),
            "onces_de_campo_en_tres_o_mas": n(len(de_campo)),
            "onces_de_campo_en_tres_o_mas_arriba": n(de_campo["en_el_tercio_superior"].eq(True).sum())}


def _de_las_herramientas(modelo, ajuste):
    toda = modelo.set_index("competicion").loc["Toda la muestra"]
    euro = modelo.set_index("competicion").loc["Eurocopa 2024"]
    presiones = ajuste.set_index(["accion", "grupo"]).loc[("presiones", "Mediapunta/Extremo")]
    con_balon = ajuste[(ajuste["posesion"] == "propia") & (ajuste["grupo"] == "Todos")]
    return {"modelo_tiros": n(toda["tiros"]), "modelo_perdida": n(toda["perdida_modelo"], 3),
            "modelo_perdida_recalibrado": n(toda["perdida_xg_recalibrado"], 3),
            "modelo_perdida_previo": n(toda["perdida_xg_previo"], 3),
            "modelo_euro_goles": n(euro["goles"]),
            "modelo_euro_esperados": n(euro["goles_esperados"]),
            "presiones_sin_ajustar": n(presiones["relacion_sin_ajustar"], 2),
            "presiones_ajustadas": f"{presiones['relacion_ajustada']:+.2f}",
            "con_balon_exponente_min": n(con_balon["exponente_estimado"].min(), 1),
            "con_balon_exponente_max": n(con_balon["exponente_estimado"].max(), 1)}


def _enumerar(elementos):
    """"a, b and c"."""
    elementos = list(elementos)
    if len(elementos) <= 1:
        return "".join(elementos)
    return ", ".join(elementos[:-1]) + " and " + elementos[-1]


def calcular(salidas, intermedio):
    """Todas las cifras del README, como {clave: texto}."""
    def leer(nombre):
        return pd.read_csv(salidas / f"{nombre}.csv")

    ranking, jugadores = leer("ranking"), leer("jugadores")
    de_cada_jugador = leer("valor_esperado")
    del_torneo = pd.read_parquet(intermedio / "jugadores.parquet")
    por_partido = pd.read_parquet(intermedio / "jugador_partido.parquet")
    cifras = {"partidos": n(len(leer("partidos")))}
    cifras.update(_del_ranking(ranking, leer("margen_por_puesto"), leer("pesos")))
    cifras.update(_de_los_porteros(ranking))
    cifras.update(_de_las_estadisticas(ranking, leer("detalle"), del_torneo, por_partido,
                                       leer("fuera_del_ranking")))
    cifras.update(_del_remuestreo(
        indice.remuestrear(del_torneo, por_partido, pd.read_parquet(intermedio / "ranking.parquet"))))
    cifras.update(_de_los_subroles(ranking))
    cifras.update(_de_los_infravalorados(
        leer("infravalorados"), leer("infravalorados_segun_ligas"), de_cada_jugador,
        leer("infravalorados_seguimiento"), leer("mercado"), jugadores))
    cifras.update(_de_los_onces(leer("onces"), leer("onces_resumen")))
    cifras.update(_de_las_herramientas(leer("modelo_paradas"), leer("ajuste_posesion")))
    return cifras


def tabla(cifras):
    return pd.DataFrame({"clave": list(cifras), "valor": list(cifras.values())})


def rellenar(plantilla, cifras):
    """El texto de la plantilla con cada marca `{{clave}}` sustituida por su cifra. Una
    marca sin cifra es un error."""
    faltan = sorted({clave for clave in MARCA.findall(plantilla) if clave not in cifras})
    if faltan:
        raise KeyError(f"la plantilla pide cifras que no se calculan: {', '.join(faltan)}")
    return MARCA.sub(lambda marca: cifras[marca.group(1)], plantilla)
