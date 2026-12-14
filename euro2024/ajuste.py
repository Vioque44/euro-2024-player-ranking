"""Ajuste por posesion de las acciones defensivas.

Quien tiene menos el balon tiene mas ocasiones de defender, asi que las acciones defensivas
se corrigen segun la posesion del rival en cada partido:

    accion ajustada = accion * (0,5 / posesion del rival) ^ exponente

Con el 50 % de posesion el factor vale 1. El exponente dice cuanto crece de verdad cada
accion cuando el rival tiene mas balon: 1 seria proporcional (el doble de balon rival, el
doble de acciones) y 0, nada. Medido en la muestra amplia, comparando a cada jugador
consigo mismo en sus distintos partidos, queda muy por debajo de 1, de modo que un ajuste
proporcional (o el factor sigmoide de StatsBomb de 2014, que el proyecto uso al principio)
corrige de mas y acaba premiando a los equipos que dominan. Se declaran valores redondos;
`comprobar` reproduce la evidencia, en conjunto y por puesto. El de las presiones es el de mediapuntas, extremos y delanteros
(0,66 y 0,81 estimados), que son los puestos en cuya plantilla entran.

Con el balon pasa lo contrario: quien juega en una seleccion que tiene mas el balon da mas
pases progresivos, pisa mas el area y participa en mas jugadas, sin ser por eso mejor. La
nota no corrige ese volumen, y el ranking lo ensena de otra forma: junto al puesto de cada
jugador va el que tendria si esas acciones se contaran a igualdad de posesion
(`puesto_posesion`, en `indice.py`):

    accion a igualdad de posesion = accion * (0,5 / posesion propia) ^ 1

El exponente 1 dice que el volumen crece en proporcion a la posesion. Es un valor redondo:
medido igual que los defensivos, queda entre 0,6 y 1,5 segun la accion con todos los
jugadores, por encima de 1 en centrales, laterales y centrocampistas y por debajo en los
delanteros (`comprobar`, en outputs/ajuste_posesion.csv). Solo se
aplica a las acciones de `CON_BALON`: las que miden cantidad de juego. Los goles, el xG, el
xG asistido, los regates y los porcentajes no se tocan.
"""
import numpy as np
import pandas as pd
from scipy.optimize import brentq

# accion -> exponente. Las recuperaciones tras presion no se ajustan porque no dependen de
# la posesion del rival (exponente estimado en torno a cero), y las contrapresiones tampoco:
# son la presion justo despues de perder el balon y, si acaso, crecen con la posesion propia.
EXPONENTES = {
    "presiones": 0.7,
    "despejes": 0.5,
    "bloqueos": 0.5,
    "entradas": 0.3,
    "entradas_ganadas": 0.3,
    "intercepciones": 0.3,
    "intercepciones_ganadas": 0.3,
}
SIN_AJUSTE = ["recuperaciones_presion", "contrapresiones"]

# Volumen con balon: acciones que crecen con la posesion propia. No se corrigen en la nota;
# con ellas a igualdad de posesion (`<accion>_ajp`) se calcula el puesto alternativo.
CON_BALON = ("pases_progresivos", "conducciones_progresivas", "pases_ultimo_tercio",
             "conducciones_ultimo_tercio", "pases_al_area", "conducciones_al_area",
             "xg_elaboracion", "toques_area", "centros_completados",
             "pases_largos_completados")
EXPONENTE_CON_BALON = 1.0
# metricas que suman dos de esas acciones (`jugadores.COMBINADAS`)
SUMAS_CON_BALON = ("progresiones_ultimo_tercio", "entradas_al_area")

MINUTOS = 45.0        # minutos minimos de una actuacion para entrar en la comprobacion
PARTIDOS = 5          # partidos minimos de un jugador


def factor(posesion, exponente):
    """Factor de ajuste para un equipo con esa posesion (entre 0 y 1)."""
    return (0.5 / (1.0 - posesion)) ** exponente


def factor_con_balon(posesion, exponente=EXPONENTE_CON_BALON):
    """Factor que lleva el volumen con balon al de un equipo con el 50 % de posesion. Sin
    posesion no hay factor."""
    posesion = pd.Series(posesion, dtype=float)
    return (0.5 / posesion.where(posesion > 0)) ** exponente


def ajustar(tabla, posesion):
    """Anade a una tabla por jugador y partido las columnas `<accion>_aj` (acciones
    defensivas, segun la posesion del rival) y `<accion>_ajp` (volumen con balon, segun la
    propia)."""
    ajustadas = {f"{accion}_aj": tabla[accion] * factor(posesion, exponente)
                 for accion, exponente in EXPONENTES.items()}
    propia = factor_con_balon(posesion)
    ajustadas.update({f"{accion}_ajp": tabla[accion] * propia for accion in CON_BALON})
    return tabla.assign(**ajustadas)


def a_igualdad_de_posesion(columna):
    """Nombre de la columna por 90 a igualdad de posesion que corresponde a una metrica de
    volumen con balon, o None si la metrica no es de esas."""
    accion = columna.removesuffix("_90")
    if columna.endswith("_90") and accion in CON_BALON + SUMAS_CON_BALON:
        return f"{accion}_ajp_90"
    return None


def exponente_estimado(cuenta, minutos, rival, jugador):
    """Exponente que deja la accion sin relacion con la posesion del rival dentro de cada
    jugador: regresion de Poisson con un nivel propio por jugador (se resuelve la ecuacion
    de verosimilitud condicional, que solo depende del exponente)."""
    x = np.log(np.asarray(rival, dtype=float) / 0.5)
    y, m = np.asarray(cuenta, dtype=float), np.asarray(minutos, dtype=float)
    clave = np.asarray(jugador)

    def ecuacion(b):
        # suma de y * (x - x esperada del jugador con ese exponente): cero en el optimo
        peso = pd.Series(m * np.exp(b * x))
        esperada = ((peso * x).groupby(clave).transform("sum")
                    / peso.groupby(clave).transform("sum")).to_numpy()
        return float((y * (x - esperada)).sum())

    return brentq(ecuacion, -2.0, 4.0)


def _dentro_del_jugador(valor, posesion, jugador):
    """Correlacion entre una metrica y la posesion del equipo, quitando a cada jugador su
    media: si es cero, el jugador no sale mejor ni peor segun la posesion del dia."""
    t = pd.DataFrame({"v": valor, "p": posesion, "j": jugador}).dropna()
    centrada = t[["v", "p"]] - t.groupby("j")[["v", "p"]].transform("mean")
    return float(np.corrcoef(centrada["v"], centrada["p"])[0, 1])


def comprobar(jugador_partido):
    """Para cada accion, en conjunto ("Todos") y por puesto: el exponente estimado en la
    muestra amplia y la correlacion con la posesion dentro del mismo jugador, sin ajustar
    y con el exponente declarado. Las acciones defensivas, frente a la posesion del rival;
    el volumen con balon, frente a la propia."""
    base = jugador_partido[(jugador_partido["minutos"] >= MINUTOS)
                           & jugador_partido["grupo"].ne("Portero")].copy()
    base["jugador"] = (base["competicion"].astype(str) + "_" + base["temporada"].astype(str)
                       + "_" + base["jugador_id"].astype(str) + "_" + base["grupo"])
    base = base[base.groupby("jugador")["partido_id"].transform("size") >= PARTIDOS]
    defensivas = [(accion, EXPONENTES.get(accion, 0.0)) for accion in list(EXPONENTES) + SIN_AJUSTE]
    filas = []
    for grupo in ["Todos"] + sorted(base["grupo"].unique()):
        t = base if grupo == "Todos" else base[base["grupo"] == grupo]
        posesion = t["posesion_x_min"] / t["minutos"]
        casos = ([("del rival", accion, declarado, 1.0 - posesion, factor(posesion, declarado))
                  for accion, declarado in defensivas]
                 + [("propia", accion, EXPONENTE_CON_BALON, posesion, factor_con_balon(posesion))
                    for accion in CON_BALON])
        for de_quien, accion, declarado, referencia, ajuste_ in casos:
            por_90 = t[accion] / t["minutos"] * 90.0
            filas.append({
                "accion": accion,
                "grupo": grupo,
                "posesion": de_quien,
                "exponente": declarado,
                "exponente_estimado": exponente_estimado(t[accion], t["minutos"], referencia,
                                                         t["jugador"]),
                "relacion_sin_ajustar": _dentro_del_jugador(por_90, posesion, t["jugador"]),
                "relacion_ajustada": _dentro_del_jugador(por_90 * ajuste_, posesion,
                                                         t["jugador"]),
                "actuaciones": len(t),
                "jugadores": t["jugador"].nunique(),
            })
    return pd.DataFrame(filas)
