"""Tabla de jugadores: minutos, grupo de posicion y estadisticas por 90 minutos.

El calculo va en tres pasos para que se pueda repetir con cualquier conjunto de partidos:
`partido_jugador` (una fila por jugador, partido y puesto, con las acciones defensivas ya
ajustadas por la posesion de ese partido), `totales` (suma por jugador, o por jugador y
puesto) y `derivadas` (valores por 90 y porcentajes).
"""
import pandas as pd

from euro2024 import ajuste, metricas, minutos, porteros, posiciones

# numerador, denominador (o suma de columnas que forman el denominador)
PORCENTAJES = {
    "precision_pase": ("pases_completados", ["pases_intentados"]),
    "precision_pase_presion": ("pases_presion_completados", ["pases_presion_intentados"]),
    "precision_pase_largo": ("pases_largos_completados", ["pases_largos"]),
    "precision_centro": ("centros_completados", ["centros"]),
    "exito_regate": ("regates_completados", ["regates"]),
    "exito_aereo": ("aereos_ganados", ["aereos_ganados", "aereos_perdidos"]),
    "entrada_frente_regateado": ("entradas", ["entradas", "regateado"]),
    "xg_por_tiro": ("npxg", ["tiros"]),
    "porcentaje_paradas": ("paradas", ["paradas", "goles_encajados"]),
    "goles_evitados_por_tiro": ("goles_evitados", ["tiros_a_puerta_recibidos"]),
    "cuota_pases_largos": ("pases_largos", ["pases"]),
    "balones_altos_cortados": ("acciones_aereas_portero", ["balones_altos_al_area"]),
    "pases_sobre_lo_esperado": ("pases_portero_sobre_esperado", ["pases_portero"]),
}

# Combinaciones de otras columnas: (lo que suma, lo que resta).
# - Goles netos: los de jugada mas el saldo de los penaltis, gol menos lo esperado.
# - Goles evitados: goles esperados de los tiros a puerta menos goles encajados.
# - Entradas e intercepciones: todas, como las cuenta el glosario de StatsBomb, y solo las
#   que ganan el balon; cada una tambien ajustada por posesion.
COMBINADAS = {
    "goles_netos": (["goles_sin_penalti", "goles_penalti"], ["xg_penaltis"]),
    "goles_evitados": (["xg_a_puerta"], ["goles_encajados"]),
    "progresiones_ultimo_tercio": (["pases_ultimo_tercio", "conducciones_ultimo_tercio"], []),
    "entradas_al_area": (["pases_al_area", "conducciones_al_area"], []),
    # las dos, a igualdad de posesion (`ajuste.CON_BALON`)
    "progresiones_ultimo_tercio_ajp": (["pases_ultimo_tercio_ajp",
                                        "conducciones_ultimo_tercio_ajp"], []),
    "entradas_al_area_ajp": (["pases_al_area_ajp", "conducciones_al_area_ajp"], []),
    "entradas_intercepciones": (["entradas", "intercepciones"], []),
    "entradas_intercepciones_aj": (["entradas_aj", "intercepciones_aj"], []),
    "entradas_intercepciones_ganadas": (["entradas_ganadas", "intercepciones_ganadas"], []),
    "entradas_intercepciones_ganadas_aj": (["entradas_ganadas_aj",
                                            "intercepciones_ganadas_aj"], []),
    "acciones_aereas_portero": (["blocajes", "punos"], []),
    "salidas_achiques": (["salidas", "achiques"], []),
    "pases_portero_sobre_esperado": (["pases_portero_completados"],
                                     ["pases_portero_esperados"]),
}

NO_SON_ESTADISTICAS = ["partido_id", "jugador_id", "equipo", "minutos", "minutos_suplente",
                       "posesion_x_min", "partidos", "grupo", "competicion", "temporada",
                       "varianza_paradas"]
PUESTO = ["partido_id", "equipo", "jugador_id", "grupo"]


def partido_jugador(ev, alineaciones, tiempo=None):
    """Una fila por jugador, partido y grupo de posicion: los minutos que jugo en ese
    puesto (y cuantos de ellos saliendo desde el banquillo), la posesion de su equipo y lo
    que hizo mientras lo ocupaba. `tiempo` es la salida de
    `posiciones.tiempo_por_posicion`, si ya esta calculada."""
    if tiempo is None:
        tramos = minutos.tramos_en_campo(ev, alineaciones)
        tiempo = posiciones.tiempo_por_posicion(alineaciones, tramos,
                                                minutos.duracion_periodos(ev))
    tabla = tiempo.groupby(PUESTO, as_index=False)["minutos"].sum()
    de_inicio = minutos.titulares(alineaciones)
    titular = [par in de_inicio for par in zip(tabla["partido_id"], tabla["jugador_id"])]
    tabla["minutos_suplente"] = tabla["minutos"].mask(titular, 0.0)
    tabla = tabla.merge(metricas.posesion_por_partido(ev), on=["partido_id", "equipo"],
                        how="left")
    tabla = tabla.merge(metricas.por_partido(ev), on=metricas.CLAVES, how="left")
    tabla = ajuste.ajustar(tabla.fillna(0.0), tabla["posesion"])
    tabla["posesion_x_min"] = tabla.pop("posesion") * tabla["minutos"]
    # las columnas de portero que no salen de contar eventos las pone `porteros.sustituir`
    return tabla.assign(**{c: 0.0 for c in porteros.COLUMNAS if c not in tabla.columns})


def totales(pj, por=("jugador_id",)):
    """Suma de la tabla por partido y puesto, con el numero de partidos. Por defecto, por
    jugador; con `por=("jugador_id", "grupo")`, por jugador y puesto."""
    por = list(por)
    numericas = [c for c in pj.select_dtypes("number").columns
                 if c not in ("partido_id", "jugador_id", "temporada", "competicion")]
    suma = pj.groupby(por)[numericas].sum()
    suma["partidos"] = pj.groupby(por)["partido_id"].nunique()
    return suma.reset_index()


def estadisticas(tabla):
    """Nombres de las columnas que son sumas de eventos."""
    return [c for c in tabla.columns
            if c not in NO_SON_ESTADISTICAS and not c.endswith("_90")
            and c not in PORCENTAJES and c != "posesion"]


def derivadas(tot):
    """Anade a los totales las metricas comparables: por 90 minutos (las ajustadas por
    posesion acaban en `_aj_90`) y porcentajes. Un porcentaje sin intentos queda vacio, y
    sin minutos no hay valores por 90 ni posesion."""
    t = tot.copy()
    jugados = t["minutos"].where(t["minutos"] > 0)
    t["posesion"] = t["posesion_x_min"] / jugados
    for nombre, (suman, restan) in COMBINADAS.items():
        t[nombre] = t[suman].sum(axis=1) - t[restan].sum(axis=1)
    por_90 = {f"{c}_90": t[c] / jugados * 90.0 for c in estadisticas(t)}
    porcentajes = {}
    for nombre, (numerador, denominador) in PORCENTAJES.items():
        base = t[denominador].sum(axis=1)
        porcentajes[nombre] = (t[numerador] / base).where(base > 0)
    return pd.concat([t, pd.DataFrame({**por_90, **porcentajes})], axis=1)


def como_cociente(metrica):
    """Una metrica de `derivadas` como cociente de totales: las columnas que suman y las
    que restan en el numerador, las que suman el denominador y el factor. Una metrica por
    90 es su total entre los minutos, por 90. Sirve para calcularla de muchas tablas de
    totales a la vez sin pasar por `derivadas` (`indice.margenes`)."""
    if metrica in PORCENTAJES:
        numerador, denominador = PORCENTAJES[metrica]
        factor = 1.0
    elif metrica.endswith("_90"):
        numerador, denominador, factor = metrica.removesuffix("_90"), ["minutos"], 90.0
    else:
        raise ValueError(f"{metrica} no es un porcentaje ni un valor por 90")
    suman, restan = COMBINADAS.get(numerador, ([numerador], []))
    return list(suman), list(restan), list(denominador), factor


def tabla_jugadores(ev, alineaciones, de_porteros=None):
    """Todos los jugadores con minutos en el torneo: identidad, grupo de posicion
    principal, minutos y metricas de todo lo que jugo. Devuelve tambien la tabla por
    partido y puesto de la que sale. `de_porteros` son las tablas de `porteros.construir`
    (goles esperados del modelo, pases esperados y balones altos); sin ellas, las paradas
    se quedan con el xG previo al disparo."""
    tramos = minutos.tramos_en_campo(ev, alineaciones)
    tiempo = posiciones.tiempo_por_posicion(alineaciones, tramos, minutos.duracion_periodos(ev))
    pj = partido_jugador(ev, alineaciones, tiempo)
    if de_porteros is not None:
        pj = porteros.sustituir(pj, *de_porteros)
    tabla = (posiciones.identidad(alineaciones)
             .merge(posiciones.grupo_principal(tiempo), on="jugador_id")
             .merge(derivadas(totales(pj)), on="jugador_id"))
    return tabla.sort_values("minutos", ascending=False).reset_index(drop=True), pj
