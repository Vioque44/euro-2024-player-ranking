"""Puesto de cada jugador: cuanto tiempo juega en cada posicion.

Cada jugador se compara solo con los de su grupo, asi que hace falta saber donde jugo. Las
alineaciones de StatsBomb dan un tramo por cada posicion que ocupa un jugador en un partido,
con la hora de reloj a la que empieza. La hora de fin no se usa: en los partidos con
prorroga viene cambiada entre tramos. Cada tramo se cierra donde empieza el siguiente del
mismo jugador y se recorta con el tiempo que estuvo en el campo segun los eventos
(`minutos.tramos_en_campo`), de modo que el tiempo por posicion suma exactamente los minutos
del jugador, en la misma escala nominal.
"""
import numpy as np
import pandas as pd

from euro2024.configuracion import (
    CENTRAL_DE_CUATRO,
    CENTRAL_DE_TRES,
    DURACION_NOMINAL,
    GRUPO_DE_POSICION,
    INICIO_RELOJ,
    SUBROL_DE_POSICION,
)

PARTIDO_JUGADOR = ["partido_id", "jugador_id"]
# Un equipo juega con tres centrales cuando la posicion "Center Back", que solo existe en
# ese dibujo, esta ocupada mas de la mitad del partido.
MITAD = 0.5


def _reloj(texto):
    """"67:13" -> minutos de reloj."""
    minutos, segundos = texto.split(":")
    return int(minutos) + int(segundos) / 60


def _tramos_de_posicion(alineaciones):
    """Tramos de posicion ordenados, con su comienzo y su final como (periodo, segundos
    dentro del periodo). El primero de cada jugador se abre al empezar el partido y el
    ultimo no se cierra: los limites reales los pone el tiempo en el campo."""
    t = alineaciones[PARTIDO_JUGADOR + ["equipo", "posicion", "desde", "periodo_desde"]].copy()
    t["p0"] = t["periodo_desde"].astype(int)
    comienzo = t["desde"].map(_reloj) - t["p0"].map(INICIO_RELOJ)
    t["s0"] = (comienzo * 60.0).clip(lower=0.0)
    # Si un suplente entra en el mismo instante en que su equipo cambia de dibujo, tiene dos
    # tramos con la misma hora: la posicion del sustituido y la que pasa a ocupar. Vale la
    # segunda, asi que el tramo del cambio tactico se ordena despues.
    motivo = alineaciones.get("motivo_inicio", pd.Series("", index=alineaciones.index))
    t["tactico"] = motivo.eq("Tactical Shift")
    t = (t.sort_values(PARTIDO_JUGADOR + ["p0", "s0", "tactico"], kind="stable")
         .drop(columns="tactico").reset_index(drop=True))
    siguiente = t.groupby(PARTIDO_JUGADOR)[["p0", "s0"]].shift(-1).fillna(np.inf)
    t["p1"], t["s1"] = siguiente["p0"], siguiente["s0"]
    primero = t.groupby(PARTIDO_JUGADOR).cumcount().eq(0)
    t.loc[primero, "p0"] = 1
    t.loc[primero, "s0"] = 0.0
    return t.drop(columns=["desde", "periodo_desde"])


def tiempo_por_posicion(alineaciones, tramos, duraciones):
    """Minutos nominales de cada jugador en cada posicion de cada partido. `tramos` y
    `duraciones` son las salidas de `minutos.tramos_en_campo` y `minutos.duracion_periodos`."""
    cruce = tramos.merge(_tramos_de_posicion(alineaciones).drop(columns="equipo"),
                         on=PARTIDO_JUGADOR)
    periodo = cruce["periodo"]
    desde = np.select([periodo.eq(cruce["p0"]), periodo.gt(cruce["p0"])],
                      [cruce["s0"], 0.0], default=np.inf)
    hasta = np.select([periodo.eq(cruce["p1"]), periodo.lt(cruce["p1"])],
                      [cruce["s1"], np.inf], default=0.0)
    cruce["segundos"] = (np.minimum(cruce["fin"], hasta)
                         - np.maximum(cruce["inicio"], desde)).clip(lower=0.0)
    cruce = cruce.merge(duraciones, on=["partido_id", "periodo"])
    cruce["minutos"] = cruce["segundos"] / cruce["duracion"] * periodo.map(DURACION_NOMINAL)
    tiempo = (cruce.groupby(PARTIDO_JUGADOR + ["equipo", "posicion"], as_index=False)["minutos"]
              .sum())
    tiempo = tiempo[tiempo["minutos"] > 0].reset_index(drop=True)
    tiempo["grupo"] = tiempo["posicion"].map(GRUPO_DE_POSICION)
    tiempo["subrol"] = tiempo["posicion"].map(SUBROL_DE_POSICION)
    return subrol_de_central(tiempo)


def subrol_de_central(tiempo):
    """Rellena el subrol de los centrales segun el dibujo de su equipo en cada partido:
    defensa de tres si la posicion del central del medio estuvo ocupada mas de la mitad
    del tiempo, defensa de cuatro si no."""
    claves = ["partido_id", "equipo"]
    del_medio = tiempo[tiempo["posicion"].eq("Center Back")].groupby(claves)["minutos"].sum()
    # duracion del partido para el equipo: lo que jugo quien mas jugo
    partido = tiempo.groupby(claves + ["jugador_id"])["minutos"].sum().groupby(claves).max()
    de_tres = (del_medio.reindex(partido.index).fillna(0.0) > MITAD * partido).rename("de_tres")
    marca = tiempo[claves].join(de_tres, on=claves)["de_tres"].eq(True)
    es_central = tiempo["grupo"].eq("Central")
    tiempo = tiempo.copy()
    tiempo.loc[es_central, "subrol"] = np.where(marca[es_central], CENTRAL_DE_TRES,
                                                CENTRAL_DE_CUATRO)
    return tiempo


def _mas_tiempo(tiempo, columna, dentro_de=None):
    """Valor de `columna` en el que cada jugador acumula mas minutos."""
    claves = ["jugador_id"] + ([dentro_de] if dentro_de else [])
    suma = tiempo.groupby(claves + [columna], as_index=False)["minutos"].sum()
    return (suma.sort_values(claves + ["minutos"], ascending=[True] * len(claves) + [False])
            .drop_duplicates(claves))


def grupo_principal(tiempo):
    """Grupo, posicion y subrol principales de cada jugador, con la parte de su tiempo que
    paso en ese grupo (`cuota_grupo`): por debajo de 0,6 el jugador reparte su torneo
    entre dos puestos y su comparacion con el grupo es menos limpia."""
    principal = _mas_tiempo(tiempo, "grupo")
    total = tiempo.groupby("jugador_id")["minutos"].sum()
    principal["cuota_grupo"] = principal["minutos"] / principal["jugador_id"].map(total)
    principal = principal[["jugador_id", "grupo", "cuota_grupo"]]
    en_su_grupo = tiempo.merge(principal[["jugador_id", "grupo"]], on=["jugador_id", "grupo"])
    for columna in ("posicion", "subrol"):
        principal = principal.merge(
            _mas_tiempo(en_su_grupo, columna)[["jugador_id", columna]], on="jugador_id")
    return principal.reset_index(drop=True)


def identidad(alineaciones):
    """Nombre, apodo y seleccion de cada jugador. `nombre` es el apodo si existe (asi llama
    StatsBomb a "Rodri" o "Pepe") y, si no, el nombre completo."""
    unicos = alineaciones.drop_duplicates("jugador_id")[
        ["jugador_id", "jugador", "apodo", "equipo"]].copy()
    unicos["nombre"] = unicos["apodo"].fillna(unicos["jugador"])
    return unicos.rename(columns={"jugador": "nombre_completo"})[
        ["jugador_id", "nombre", "nombre_completo", "equipo"]].reset_index(drop=True)
