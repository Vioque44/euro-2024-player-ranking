"""Tiempo de juego de cada jugador, reconstruido a partir de los eventos.

Los tramos de las alineaciones de StatsBomb traen horas de reloj incoherentes en algunos
partidos con prorroga, asi que el tiempo en el campo se calcula con los eventos: titular o
sustitucion de entrada, y sustitucion de salida o expulsion. Las salidas momentaneas para
ser atendido no se descuentan, igual que en los minutos oficiales.

Los minutos se expresan en escala nominal: la fraccion de cada periodo que el jugador
estuvo en el campo por la duracion reglamentaria del periodo (45, 45, 15 y 15). Un partido
completo son 90 minutos (120 con prorroga) con independencia del tiempo anadido. Dentro de
un periodo los minutos son proporcionales al tiempo real; entre partidos no: un periodo
cuenta siempre 45 (o 15), dure 47 minutos o 55.
"""
import pandas as pd

from euro2024.configuracion import DURACION_NOMINAL, PERIODOS_DE_JUEGO

EXPULSION = {"Red Card", "Second Yellow"}


def duracion_periodos(eventos):
    """Segundos reales que duro cada periodo de cada partido (marca de su ultimo evento)."""
    juego = eventos[eventos["periodo"].isin(PERIODOS_DE_JUEGO)]
    return (juego.groupby(["partido_id", "periodo"])["t"].max()
            .rename("duracion").reset_index())


def _primera(tabla):
    """Primer suceso de cada jugador en cada partido, como {(partido, jugador): (periodo, t)}."""
    orden = tabla.sort_values(["partido_id", "periodo", "t"])
    primeros = orden.drop_duplicates(["partido_id", "jugador_id"])
    return {(f.partido_id, f.jugador_id): (f.periodo, f.t) for f in primeros.itertuples()}


def titulares(alineaciones):
    """Pares (partido, jugador) que empezaron el partido: quien tiene un tramo de posicion
    que empieza con el. El motivo "Starting XI" no sirve: en dos partidos de la muestra
    amplia falta en 13 titulares."""
    desde_el_inicio = alineaciones["desde"].eq("00:00") & alineaciones["periodo_desde"].eq(1)
    return set(alineaciones.loc[desde_el_inicio, ["partido_id", "jugador_id"]]
               .itertuples(index=False, name=None))


def tramos_en_campo(eventos, alineaciones):
    """Intervalo en que cada jugador estuvo en el campo: una fila por jugador, partido y
    periodo, con `inicio` y `fin` en segundos desde el comienzo del periodo."""
    juego = eventos[eventos["periodo"].isin(PERIODOS_DE_JUEGO)]
    duracion = duracion_periodos(juego).set_index(["partido_id", "periodo"])["duracion"]

    cambios = juego[juego["tipo"] == "Substitution"]
    entra = _primera(cambios.assign(jugador_id=cambios["cambio_entra_id"]))
    sale = _primera(cambios)
    roja = juego["falta_tarjeta"].isin(EXPULSION) | juego["conducta_tarjeta"].isin(EXPULSION)
    expulsado = _primera(juego[roja & juego["jugador_id"].notna()])

    de_inicio = titulares(alineaciones)
    participantes = (alineaciones[["partido_id", "equipo", "jugador_id"]]
                     .drop_duplicates(["partido_id", "jugador_id"]))

    filas = []
    for p in participantes.itertuples():
        clave = (p.partido_id, p.jugador_id)
        if clave in de_inicio:
            entrada = (1, 0.0)
        elif clave in entra:
            entrada = entra[clave]
        else:
            continue                      # en la lista del partido, pero no llego a jugar
        salidas = [s for s in (sale.get(clave), expulsado.get(clave))
                   if s is not None and s >= entrada]
        salida = min(salidas) if salidas else None
        for periodo in PERIODOS_DE_JUEGO:
            if (p.partido_id, periodo) not in duracion.index:
                continue
            if periodo < entrada[0] or (salida and periodo > salida[0]):
                continue
            inicio = entrada[1] if periodo == entrada[0] else 0.0
            fin = duracion[(p.partido_id, periodo)]
            if salida and periodo == salida[0]:
                fin = salida[1]
            if fin > inicio:
                filas.append((p.partido_id, p.equipo, p.jugador_id, periodo, inicio, fin))
    return pd.DataFrame(filas, columns=["partido_id", "equipo", "jugador_id", "periodo",
                                        "inicio", "fin"])


def minutos_por_partido(tramos, duraciones):
    """Minutos de cada jugador en cada partido: `minutos` en escala nominal y
    `minutos_reales` con el tiempo anadido."""
    t = tramos.merge(duraciones, on=["partido_id", "periodo"])
    segundos = t["fin"] - t["inicio"]
    t["minutos_reales"] = segundos / 60
    t["minutos"] = segundos / t["duracion"] * t["periodo"].map(DURACION_NOMINAL)
    return (t.groupby(["partido_id", "equipo", "jugador_id"], as_index=False)
            [["minutos", "minutos_reales"]].sum())
