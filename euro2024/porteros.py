"""Porteros: lo que no se puede medir contando eventos de uno en uno.

Al portero se le valora en tres bloques, con metricas elegidas para que hablen de el y no
de cuanto atacan a su equipo ni de como juega su seleccion:

- Paradas: goles evitados por tiro a puerta. Los goles esperados de cada tiro salen de un
  modelo propio posterior al disparo: los datos abiertos solo traen el xG previo al
  disparo, que no sabe si el tiro iba a la escuadra o al centro, y con el casi todos los
  porteros salen en negativo. El modelo es una regresion logistica con el xG previo, la
  colocacion del tiro proyectada sobre la porteria, su altura, la distancia y si fue de
  cabeza. Se entrena con los tiros a puerta de la muestra amplia salvo los del Mundial
  2018, que anota de otra forma donde acaba el tiro, y cada tiro se valora con un modelo
  que no lo ha visto. Un penalti a puerta vale 0,80 goles esperados.
- Dominio del area: parte de los balones altos que el rival mete en el area que el portero
  corta (blocando o de punos), y salidas y achiques por partido.
- Juego con el pie: pases completados por encima de lo esperado segun su dificultad. Lo
  esperado es el acierto medio de los pases de portero de la misma competicion con la
  misma longitud, altura, presion y tipo de saque.

Los porteros se ordenan por su nota, como los demas puestos (`indice.py`). Su nota descansa
en menos datos que la de un jugador de campo: las paradas, que son el 60 % de la nota del
juego, salen de los 10 a 36 tiros a puerta que recibio cada portero en el torneo, mientras
que un jugador de campo deja cientos de acciones. En los demas puestos hay mas datos y la
valoracion es mas firme; en este, entre encajar un gol menos y encajar uno mas el puesto de
un portero recorre una mediana de 8 de los 21. Por eso el ranking publica junto a su nota los tiros a
puerta que recibio, los goles que evito y su margen (lo que varian por puro azar los goles
encajados en esos tiros). Ninguno evito mas de dos veces su margen, y las diferencias entre
los 21 son menores que las que daria el azar si fueran todos igual de buenos: el orden
describe estos partidos, no dice quien es mejor portero, y por eso los porteros no llevan
la etiqueta de tercio superior.
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

from euro2024 import metricas
from euro2024.configuracion import (
    AREA_X,
    AREA_Y_MAX,
    AREA_Y_MIN,
    MUNDIAL_2018,
    PORTERIA_RIVAL,
)

ALTO_PORTERIA = 2.67                       # yardas (2,44 m): StatsBomb da la altura en yardas
POSTES = (36.0, 44.0)
TRAMOS_PASE = [15.0, 25.0, 35.0, 45.0, 55.0, 65.0]     # limites de longitud del pase
PASES_MINIMOS = 30                         # pases minimos de una casilla para usarla
PLIEGUES = 10
PARTIDO_PORTERO = ["partido_id", "jugador_id"]
EQUIPO = ["partido_id", "equipo"]


# --- lo que se extrae de los eventos ---------------------------------------------------

def extraer(ev, competicion, temporada):
    """De los eventos de unos partidos: los tiros a puerta enlazados con su portero, los
    pases de portero y los balones altos al area que recibe cada equipo."""
    marca = {"competicion": competicion, "temporada": temporada}
    tiros = metricas.tiros_enlazados(ev).assign(**marca)

    pase = ev["tipo"].eq("Pass")
    de_portero = ev[pase & ev["posicion"].eq("Goalkeeper") & ev["jugador_id"].notna()]
    pases = pd.DataFrame({
        "partido_id": de_portero["partido_id"], "jugador_id": de_portero["jugador_id"],
        "tramo": np.searchsorted(TRAMOS_PASE, de_portero["pase_longitud"].fillna(0.0)),
        "alto": de_portero["pase_altura"].eq("High Pass"),
        "presion": de_portero["bajo_presion"],
        "saque": np.select([de_portero["pase_tipo"].eq("Goal Kick"),
                            de_portero["pase_tipo"].eq("Free Kick")], ["puerta", "falta"],
                           default="resto"),
        "completado": de_portero["pase_resultado"].isna()}).assign(**marca)

    al_area = (pase & (ev["pase_centro"] | ev["pase_altura"].eq("High Pass"))
               & (ev["pase_fin_x"] >= AREA_X) & ev["pase_fin_y"].between(AREA_Y_MIN, AREA_Y_MAX))
    lanzados = ev[al_area].groupby(EQUIPO).size().rename("lanzados").reset_index()
    equipos = ev[["partido_id", "equipo"]].dropna().drop_duplicates()
    # los balones que lanza un equipo los recibe el otro equipo del partido
    cruce = equipos.merge(lanzados.rename(columns={"equipo": "rival"}), on="partido_id")
    altos = (cruce[cruce["equipo"] != cruce["rival"]]
             .rename(columns={"lanzados": "balones_altos_al_area"})
             [EQUIPO + ["balones_altos_al_area"]])
    return tiros, pases, altos


# --- modelo de paradas -----------------------------------------------------------------

def variables(tiros):
    """Variables del modelo posterior al disparo. El punto final de un tiro parado es donde
    el portero toca el balon, asi que la trayectoria se alarga hasta la linea de gol."""
    xg = tiros["tiro_xg"].clip(0.005, 0.995)
    avance = (tiros["tiro_fin_x"] - tiros["x"]).clip(lower=0.5)
    hasta_la_linea = ((PORTERIA_RIVAL[0] - tiros["x"]) / avance).clip(1.0, 3.0)
    y_gol = (tiros["y"] + hasta_la_linea * (tiros["tiro_fin_y"] - tiros["y"])).clip(*POSTES)
    z_gol = (tiros["tiro_fin_z"].fillna(0.0) * hasta_la_linea).clip(0.0, ALTO_PORTERIA)
    lado = (y_gol - PORTERIA_RIVAL[1]).abs() / 4.0          # 0 en el centro, 1 en el poste
    altura = z_gol / ALTO_PORTERIA                          # 0 a ras de suelo, 1 en el larguero
    return pd.DataFrame({
        "xg": np.log(xg / (1.0 - xg)),
        "lado": lado, "altura": altura,
        "lado2": lado ** 2, "altura2": altura ** 2, "lado_altura": lado * altura,
        "distancia": np.hypot(PORTERIA_RIVAL[0] - tiros["x"], PORTERIA_RIVAL[1] - tiros["y"]),
        "cabeza": tiros["cabeza"].astype(float)})


def goles_esperados(tiros, solo_xg_previo=False):
    """Probabilidad de gol de cada tiro a puerta segun el modelo posterior al disparo,
    siempre con un modelo que no ha visto ese tiro: los tiros que entrenan se predicen por
    pliegues de partidos, y los del Mundial 2018 con el modelo de todos los demas. Los
    penaltis valen 0,80.

    Con `solo_xg_previo`, el modelo solo conoce el xG previo al disparo: es ese xG
    recalibrado para tiros que van a puerta, la referencia justa con la que comparar el
    modelo (`calidad_del_modelo`)."""
    esperado = pd.Series(metricas.PENALTI_A_PUERTA, index=tiros.index)
    jugada = ~tiros["penalti"].to_numpy()
    de_jugada = tiros[jugada]
    del_modelo = variables(de_jugada)
    datos = (del_modelo[["xg"]] if solo_xg_previo else del_modelo).to_numpy()
    gol = de_jugada["gol"].to_numpy()
    partido = de_jugada["partido_id"].to_numpy()
    entrena = ~((de_jugada["competicion"] == MUNDIAL_2018[0])
                & (de_jugada["temporada"] == MUNDIAL_2018[1])).to_numpy()
    prediccion = np.full(len(datos), np.nan)

    def modelo(filas):
        # alpha es 1 / C: la regularizacion habitual de antes con C = 10 (scikit-learn 1.10)
        return LogisticRegression(alpha=0.1, max_iter=3000).fit(datos[filas], gol[filas])

    donde = np.flatnonzero(entrena)
    for dentro, fuera in GroupKFold(PLIEGUES).split(donde, groups=partido[donde]):
        prediccion[donde[fuera]] = modelo(donde[dentro]).predict_proba(datos[donde[fuera]])[:, 1]
    if (~entrena).any():
        prediccion[~entrena] = modelo(donde).predict_proba(datos[~entrena])[:, 1]
    esperado[jugada] = prediccion
    return esperado


def _perdida(gol, p):
    """Perdida logaritmica media."""
    p = np.clip(np.asarray(p, dtype=float), 1e-6, 1 - 1e-6)
    return float(-(gol * np.log(p) + (1 - gol) * np.log(1 - p)).mean())


def _brier(gol, p):
    return float(((np.asarray(p, dtype=float) - gol) ** 2).mean())


def calidad_del_modelo(tiros, esperado, de_referencia):
    """Cuanto mejor explica el modelo que tiros a puerta de jugada acaban en gol, en toda la
    muestra y en cada competicion.

    - `esperado`: probabilidad de gol de cada tiro segun el modelo.
    - `de_referencia`: la del xG previo recalibrado para tiros a puerta
      (`goles_esperados(tiros, solo_xg_previo=True)`). Es con lo que hay que comparar: el xG
      previo tal cual esta pensado para todos los tiros, tambien los que van fuera, y con
      los que van a puerta se queda corto siempre, asi que su perdida
      (`perdida_xg_previo`) exagera la mejora.

    Por competicion van ademas los goles y los goles esperados: si no coinciden, los goles
    evitados de sus porteros estan desplazados todos en el mismo sentido."""
    jugada = ~tiros["penalti"]
    datos = pd.DataFrame({
        "competicion": tiros["competicion"], "temporada": tiros["temporada"],
        "gol": tiros["gol"].astype(float), "modelo": esperado,
        "recalibrado": de_referencia, "previo": tiros["tiro_xg"]})[jugada]

    def resumen(t):
        gol = t["gol"].to_numpy()
        return {"tiros": len(t), "goles": int(gol.sum()),
                "goles_esperados": float(t["modelo"].sum()),
                "perdida_modelo": _perdida(gol, t["modelo"]),
                "perdida_xg_recalibrado": _perdida(gol, t["recalibrado"]),
                "perdida_xg_previo": _perdida(gol, t["previo"]),
                "brier_modelo": _brier(gol, t["modelo"]),
                "brier_xg_recalibrado": _brier(gol, t["recalibrado"])}

    por_competicion = [{"competicion": int(c), "temporada": int(t), **resumen(suyos)}
                       for (c, t), suyos in datos.groupby(["competicion", "temporada"])]
    return {**resumen(datos), "por_competicion": por_competicion}


def tabla_de_calidad(calidad, nombres=None):
    """La calidad del modelo como tabla: una fila para toda la muestra y otra por
    competicion. `nombres` da el de cada (competicion, temporada)."""
    nombres = nombres or {}
    filas = [{"competicion": "Toda la muestra",
              **{c: v for c, v in calidad.items() if c != "por_competicion"}}]
    for fila in calidad["por_competicion"]:
        clave = (fila["competicion"], fila["temporada"])
        resto = {c: v for c, v in fila.items() if c not in ("competicion", "temporada")}
        filas.append({"competicion": nombres.get(clave, f"{clave[0]}/{clave[1]}"), **resto})
    return pd.DataFrame(filas)


# --- pase esperado ---------------------------------------------------------------------

def pases_por_portero(pases):
    """Pases, pases completados y pases esperados de cada portero en cada partido. Lo
    esperado es el acierto medio de los pases de portero de la misma casilla: competicion,
    longitud, altura, presion y tipo de saque. Las casillas con pocos pases se juntan
    entre competiciones."""
    casilla = ["tramo", "alto", "presion", "saque"]
    competicion = ["competicion", "temporada"]
    propia = pases.groupby(competicion + casilla)["completado"].agg(["mean", "size"])
    comun = pases.groupby(casilla)["completado"].mean().rename("comun")
    t = pases.join(propia, on=competicion + casilla).join(comun, on=casilla)
    esperado = t["mean"].where(t["size"] >= PASES_MINIMOS, t["comun"])
    t = t.assign(pases_portero=1.0, pases_portero_completados=t["completado"].astype(float),
                 pases_portero_esperados=esperado)
    return t.groupby(PARTIDO_PORTERO)[["pases_portero", "pases_portero_completados",
                                       "pases_portero_esperados"]].sum()


# --- union con la tabla de jugadores ---------------------------------------------------

COLUMNAS = ["xg_a_puerta", "varianza_paradas", "pases_portero", "pases_portero_completados",
            "pases_portero_esperados", "balones_altos_al_area"]


def construir(tiros, pases, altos):
    """Las tres tablas de porteros de toda la muestra: paradas con el modelo posterior al
    disparo, pases esperados y balones altos recibidos por equipo. Devuelve tambien la
    calidad del modelo."""
    esperado = goles_esperados(tiros)
    paradas = (metricas.paradas_por_portero(tiros, esperado).droplevel("grupo")
               .groupby(level=PARTIDO_PORTERO).sum())
    por_portero = paradas[["xg_a_puerta", "varianza_paradas"]].join(
        pases_por_portero(pases), how="outer").fillna(0.0).reset_index()
    por_portero["jugador_id"] = por_portero["jugador_id"].astype("int64")
    calidad = calidad_del_modelo(tiros, esperado, goles_esperados(tiros, solo_xg_previo=True))
    return por_portero, altos.reset_index(drop=True), calidad


def sustituir(tabla, por_portero, altos):
    """Pone en una tabla por jugador, partido y puesto las columnas de portero: goles
    esperados del modelo en lugar del xG previo, pases esperados y balones altos al area
    (los de su equipo en el partido, repartidos por minutos si hubo mas de un portero)."""
    t = tabla.drop(columns=[c for c in COLUMNAS if c in tabla.columns])
    t = t.merge(por_portero, on=PARTIDO_PORTERO, how="left").merge(altos, on=EQUIPO, how="left")
    es_portero = t["grupo"].eq("Portero")
    minutos = t["minutos"].where(es_portero, 0.0)
    cuota = minutos / minutos.groupby([t[c] for c in EQUIPO]).transform("sum").replace(0.0, 1.0)
    t["balones_altos_al_area"] = t["balones_altos_al_area"] * cuota
    t.loc[~es_portero, COLUMNAS] = 0.0
    t[COLUMNAS] = t[COLUMNAS].fillna(0.0)
    return t

