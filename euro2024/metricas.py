"""Estadisticas de cada jugador en cada partido y cada puesto, a partir de los eventos.

Todo se cuenta por jugador, partido y grupo de posicion: cada evento trae la posicion que
ocupaba el jugador en ese momento, de modo que lo que hace un extremo el rato que juega de
lateral se suma a su cuenta de lateral. Las definiciones siguen las publicadas por los
proveedores cuando existen; cuando una definicion es del proyecto, se dice.

- xG sin penaltis y xG asistido: definiciones de StatsBomb.
- xGChain y xGBuildup: adaptaciones de las de StatsBomb. Varios tiros de una posesion se
  combinan como la probabilidad de marcar al menos uno, no se suman; y la elaboracion deja
  fuera la intervencion entera que acaba en el tiro o en el pase que lo asiste, no solo ese
  ultimo evento (`cadenas_xg`).
- Penaltis: cuentan, porque deciden partidos y eliminatorias, pero como gol menos lo
  esperado. Un penalti acaba en gol casi cuatro de cada cinco veces (xG de 0,78), asi que
  marcarlo suma 0,22 goles y fallarlo resta 0,78 (`goles_netos` en `jugadores.py`). Contar
  el gol entero premiaria ser el lanzador designado y dejaria sin coste el fallo. El xG y
  los tiros siguen sin penaltis: miden las ocasiones que el jugador se procura. `goles` es
  el recuento real, con penaltis. La tanda no cuenta.
- Pase y conduccion progresivos: distancias de Wyscout (acercan el balon a la porteria
  rival al menos 30 m si empiezan y acaban en campo propio, 15 m si cruzan el centro del
  campo y 10 m si empiezan y acaban en campo rival). Es un hibrido: Wyscout cuenta tambien
  los pases fallados y aqui solo los completados.
- Progresion al ultimo tercio ("deep progression"), perdidas ("turnovers") y entrada
  frente a regateado: definiciones de StatsBomb.
- Recuperacion tras presion ("pressure regain"): aproximacion de la de StatsBomb. Cuenta la
  presion tras la que el equipo del jugador tiene un evento con balon en los 5 segundos
  siguientes, sin comprobar que la posesion cambie de manos de forma duradera.
- Intercepciones: StatsBomb anota la intercepcion al primer toque como un pase de tipo
  "Interception", sin evento de intercepcion aparte. Se cuentan las dos formas.
- Toques en el area: definicion del proyecto. Veces que el jugador interviene con el balon
  dentro del area rival, una por intervencion (recibirlo dentro o entrar con el).
- Acierto de pase: pases completados entre pases intentados. No es un intento el balon que
  se echa fuera para que atiendan a un lesionado ("Injury Clearance") ni el pase cuyo
  resultado no se anoto ("Unknown"); los dos siguen contando en `pases`.
- Faltas recibidas atacando: las que no llevan la marca "defensive" de StatsBomb, que
  senala la falta que recibe quien esta defendiendo (el central al que cargan en un
  despeje). Son las que hablan de desborde o de juego de espaldas. `faltas_recibidas` es el
  total.
- Bloqueos: los defensivos. Los que llevan la marca "offensive" (el atacante que se cruza
  en un despeje o en un pase del rival) no son una accion de defensa y se cuentan aparte.
- Goles evitados del portero: goles esperados de los tiros a puerta que recibe menos goles
  encajados. Aqui se calculan con el xG previo al disparo, que es lo que traen los datos
  abiertos; `porteros.py` lo sustituye despues por un modelo propio posterior al disparo,
  que es el que usa el ranking. Un penalti a puerta vale 0,80 goles esperados (388 de 485
  en la muestra amplia): pararlo suma 0,80 y encajarlo resta 0,20.
"""
import numpy as np
import pandas as pd

from euro2024.configuracion import (
    AREA_PROPIA_X,
    AREA_X,
    AREA_Y_MAX,
    AREA_Y_MIN,
    GRUPO_DE_POSICION,
    METROS_POR_UNIDAD_X,
    METROS_POR_UNIDAD_Y,
    PORTERIA_RIVAL,
    ULTIMO_TERCIO_X,
)

BALON_PARADO = ["Corner", "Free Kick", "Throw-in", "Goal Kick", "Kick Off"]
GANADO = ["Won", "Success", "Success In Play", "Success Out"]
PASE_LARGO = 35.0                 # definicion del proyecto: 35 unidades de campo, unos 30 m
VENTANA_PRESION = 5.0             # segundos para contar una recuperacion tras presion
PARADA = ["Shot Saved", "Shot Saved to Post", "Save"]
PENALTI_AL_PORTERO = ["Penalty Saved", "Penalty Saved to Post", "Penalty Conceded"]
PENALTI_A_PUERTA = 0.80           # goles esperados de un penalti que va a puerta
TIRO_A_PUERTA = ["Goal", "Saved", "Saved to Post"]
CON_BALON = ["Pass", "Carry", "Ball Receipt*", "Dribble", "Shot"]
NO_ES_UN_INTENTO = ["Injury Clearance", "Unknown"]      # resultados de pase que no se juzgan
# Marcas que StatsBomb solo escribe cuando son ciertas y que los lotes de la muestra amplia,
# hechos antes de leerlas, no traen: sin la columna, ningun evento la lleva.
MARCAS_OPCIONALES = ("falta_recibida_defensiva", "bloqueo_ofensivo")

CLAVES = ["partido_id", "jugador_id", "grupo"]


def con_grupo(ev):
    """Anade a los eventos el grupo de la posicion que ocupaba el jugador en ese momento."""
    if "grupo" in ev.columns:
        return ev
    return ev.assign(grupo=ev["posicion"].map(GRUPO_DE_POSICION))


def _distancia_a_porteria(x, y):
    """Metros hasta el centro de la porteria rival."""
    return np.hypot((PORTERIA_RIVAL[0] - x) * METROS_POR_UNIDAD_X,
                    (PORTERIA_RIVAL[1] - y) * METROS_POR_UNIDAD_Y)


def _progresivo(x0, y0, x1, y1):
    """Criterio de Wyscout para pases y conducciones progresivos."""
    ganancia = _distancia_a_porteria(x0, y0) - _distancia_a_porteria(x1, y1)
    propio0, propio1 = x0 < 60, x1 < 60
    umbral = np.select([propio0 & propio1, propio0 & ~propio1, ~propio0 & ~propio1],
                       [30.0, 15.0, 10.0], default=np.inf)
    return ganancia >= umbral


def _en_area(x, y):
    return (x >= AREA_X) & (y >= AREA_Y_MIN) & (y <= AREA_Y_MAX)


def _en_area_propia(x, y):
    return (x <= AREA_PROPIA_X) & (y >= AREA_Y_MIN) & (y <= AREA_Y_MAX)


def _marca(ev, columna):
    """Una de las `MARCAS_OPCIONALES`: falsa en todos los eventos si la tabla no la trae."""
    if columna in ev.columns:
        return ev[columna].eq(True)
    return pd.Series(False, index=ev.index)


def conteos(ev):
    """Estadisticas que son una suma de eventos del propio jugador."""
    ev = con_grupo(ev)
    tipo = ev["tipo"]
    x, y = ev["x"], ev["y"]

    pase = tipo.eq("Pass")
    completado = pase & ev["pase_resultado"].isna()
    intento = pase & ~ev["pase_resultado"].isin(NO_ES_UN_INTENTO)
    en_juego = pase & ~ev["pase_tipo"].isin(BALON_PARADO)
    px, py = ev["pase_fin_x"], ev["pase_fin_y"]
    largo = pase & (ev["pase_longitud"] >= PASE_LARGO)
    clave = pase & (ev["pase_asiste_tiro"] | ev["pase_asiste_gol"])

    conduccion = tipo.eq("Carry")
    cx, cy = ev["conduccion_fin_x"], ev["conduccion_fin_y"]

    tiro = tipo.eq("Shot") & ev["tiro_tipo"].ne("Penalty")
    penalti = tipo.eq("Shot") & ev["tiro_tipo"].eq("Penalty")
    regate = tipo.eq("Dribble")
    entrada = tipo.eq("Duel") & ev["duelo_tipo"].eq("Tackle")
    intercepcion = tipo.eq("Interception")
    al_primer_toque = pase & ev["pase_tipo"].eq("Interception")
    aereo_ganado = (ev["pase_aereo_ganado"] | ev["tiro_aereo_ganado"]
                    | ev["despeje_aereo_ganado"] | ev["control_aereo_ganado"])
    portero = tipo.eq("Goal Keeper")
    ptipo = ev["portero_tipo"]
    salida = portero & ptipo.eq("Keeper Sweeper")

    marcas = pd.DataFrame({
        # tiro
        "tiros": tiro,
        "goles": tipo.eq("Shot") & ev["tiro_resultado"].eq("Goal"),
        "goles_sin_penalti": tiro & ev["tiro_resultado"].eq("Goal"),
        "npxg": ev["tiro_xg"].where(tiro, 0.0),
        "penaltis": penalti,
        "goles_penalti": penalti & ev["tiro_resultado"].eq("Goal"),
        "xg_penaltis": ev["tiro_xg"].where(penalti, 0.0),
        "recepciones_area": tipo.eq("Ball Receipt*") & ev["recepcion_resultado"].isna()
                            & _en_area(x, y),
        # pase
        "pases": pase,
        "pases_intentados": intento,
        "pases_completados": completado,
        "pases_presion": pase & ev["bajo_presion"],
        "pases_presion_intentados": intento & ev["bajo_presion"],
        "pases_presion_completados": completado & ev["bajo_presion"],
        "pases_largos": largo,
        "pases_largos_completados": largo & completado,
        "pases_progresivos": completado & en_juego & _progresivo(x, y, px, py),
        "pases_ultimo_tercio": completado & en_juego & (x < ULTIMO_TERCIO_X)
                               & (px >= ULTIMO_TERCIO_X),
        "pases_al_area": completado & en_juego & _en_area(px, py) & ~_en_area(x, y),
        "pases_clave": clave & en_juego,
        "asistencias": pase & ev["pase_asiste_gol"],
        "centros": pase & ev["pase_centro"] & en_juego,
        "centros_completados": completado & ev["pase_centro"] & en_juego,
        "pases_filtrados": completado & ev["pase_filtrado"],
        # conduccion y regate
        "conducciones_progresivas": conduccion & _progresivo(x, y, cx, cy),
        "conducciones_ultimo_tercio": conduccion & (x < ULTIMO_TERCIO_X)
                                      & (cx >= ULTIMO_TERCIO_X),
        "conducciones_al_area": conduccion & _en_area(cx, cy) & ~_en_area(x, y),
        "regates": regate,
        "regates_completados": regate & ev["regate_resultado"].eq("Complete"),
        # seguridad con balon
        "controles_fallidos": tipo.eq("Miscontrol"),
        "desposesiones": tipo.eq("Dispossessed"),
        "faltas_recibidas": tipo.eq("Foul Won"),
        "faltas_recibidas_ataque": tipo.eq("Foul Won")
                                   & ~_marca(ev, "falta_recibida_defensiva"),
        # defensa
        "entradas": entrada,
        "entradas_ganadas": entrada & ev["duelo_resultado"].isin(GANADO),
        "regateado": tipo.eq("Dribbled Past"),
        "intercepciones": intercepcion | al_primer_toque,
        "intercepciones_ganadas": (intercepcion & ev["intercepcion_resultado"].isin(GANADO))
                                  | al_primer_toque,
        "presiones": tipo.eq("Pressure"),
        "contrapresiones": tipo.eq("Pressure") & ev["contrapresion"],
        "recuperaciones": tipo.eq("Ball Recovery") & ~ev["recuperacion_fallida"],
        "despejes": tipo.eq("Clearance"),
        "bloqueos": tipo.eq("Block") & ~_marca(ev, "bloqueo_ofensivo"),
        "bloqueos_ofensivos": tipo.eq("Block") & _marca(ev, "bloqueo_ofensivo"),
        "aereos_ganados": aereo_ganado,
        "aereos_perdidos": tipo.eq("Duel") & ev["duelo_tipo"].eq("Aerial Lost"),
        "faltas_cometidas": tipo.eq("Foul Committed"),
        # portero (lo que no depende de enlazar con el tiro)
        "blocajes": portero & ptipo.eq("Collected") & ev["portero_resultado"].ne("Fail"),
        "punos": portero & ptipo.eq("Punch"),
        "achiques": portero & ptipo.eq("Smother"),
        "salidas": salida,
        "salidas_fuera_area": salida & ~_en_area_propia(x, y),
    }).astype(float)
    marcas["perdidas"] = (marcas["controles_fallidos"]
                          + (regate & ev["regate_resultado"].eq("Incomplete")))
    marcas[CLAVES] = ev[CLAVES]
    return marcas.dropna(subset=["jugador_id", "grupo"]).groupby(CLAVES).sum()


def xg_asistido(ev):
    """xG de los tiros que siguen a un pase del jugador (xA). `xa_juego` excluye los pases
    a balon parado."""
    ev = con_grupo(ev)
    xg_tiro = ev.loc[ev["tipo"].eq("Shot"), ["id", "tiro_xg"]].set_index("id")["tiro_xg"]
    pases = ev[ev["pase_tiro_asistido"].notna()].copy()
    pases["xa"] = pases["pase_tiro_asistido"].map(xg_tiro).fillna(0.0)
    pases["xa_juego"] = pases["xa"].where(~pases["pase_tipo"].isin(BALON_PARADO), 0.0)
    return pases.groupby(CLAVES)[["xa", "xa_juego"]].sum()


def intervenciones(ev):
    """Eventos con balon del equipo que tiene la posesion, numerados por intervencion: una
    intervencion es una racha de eventos seguidos del mismo jugador en la misma posesion
    (recibir, conducir y pasar es una sola). Un pase que no llega no es una intervencion de
    quien iba a recibirlo. Los tiros cuentan siempre: unos pocos estan anotados dentro de
    la posesion del rival."""
    ev = con_grupo(ev)
    propios = ev[ev["tipo"].isin(CON_BALON) & ev["jugador_id"].notna()
                 & (ev["equipo"].eq(ev["equipo_posesion"]) | ev["tipo"].eq("Shot"))
                 & ~(ev["tipo"].eq("Ball Receipt*") & ev["recepcion_resultado"].notna())]
    propios = propios.sort_values(["partido_id", "indice"])
    racha = propios[["partido_id", "posesion", "jugador_id"]].astype("float64")
    cambia = (racha != racha.shift()).any(axis=1)
    return propios.assign(intervencion=cambia.cumsum())


def toques_en_el_area(toques):
    """Intervenciones de cada jugador dentro del area rival: recibe el balon dentro, entra
    con el conduciendo o lo juega desde dentro. El penalti no cuenta."""
    dentro = (_en_area(toques["x"], toques["y"])
              | (toques["tipo"].eq("Carry")
                 & _en_area(toques["conduccion_fin_x"], toques["conduccion_fin_y"])))
    dentro &= toques["tiro_tipo"].ne("Penalty") & ~toques["pase_tipo"].isin(BALON_PARADO)
    unicas = toques[dentro].drop_duplicates("intervencion")
    return unicas.groupby(CLAVES).size().rename("toques_area").to_frame()


def cadenas_xg(toques):
    """xGChain y xGBuildup de StatsBomb. xGChain: xG de las posesiones con tiro en las que
    el jugador interviene. xGBuildup: lo mismo sin contar el tiro ni el pase que lo
    asiste, de modo que mide la participacion en la elaboracion. Quedan fuera las
    intervenciones enteras que acaban en el tiro o en el pase de asistencia: el control y
    la conduccion previos son parte del remate, no de la elaboracion. Varios tiros de una
    misma posesion se combinan como probabilidad de marcar al menos uno."""
    tiros = toques[toques["tipo"].eq("Shot") & toques["tiro_tipo"].ne("Penalty")]
    indice = ["partido_id", "posesion", "equipo"]
    valor = (1 - (1 - tiros["tiro_xg"]).groupby(
        [tiros[c] for c in indice]).prod()).rename("valor")
    remata_o_asiste = toques["tipo"].eq("Shot") | toques["pase_tiro_asistido"].notna()
    final = remata_o_asiste.groupby(toques["intervencion"]).transform("any")

    def repartir(tabla, nombre):
        unicos = tabla[indice + ["jugador_id", "grupo"]].drop_duplicates(
            indice + ["jugador_id"])
        con_valor = unicos.join(valor, on=indice, how="inner")
        return con_valor.groupby(CLAVES)["valor"].sum().rename(nombre)

    return pd.concat([repartir(toques, "xg_cadena"),
                      repartir(toques[~final], "xg_elaboracion")], axis=1).fillna(0.0)


def recuperaciones_tras_presion(ev):
    """Presiones tras las que el equipo del jugador tiene el balon en los 5 segundos
    siguientes (misma parte del partido)."""
    orden = con_grupo(ev).sort_values(["partido_id", "periodo", "t", "indice"])
    presiones = orden[orden["tipo"].eq("Pressure") & orden["jugador_id"].notna()
                      & orden["equipo"].ne(orden["equipo_posesion"])]
    propias = orden[orden["equipo"].eq(orden["equipo_posesion"])
                    & orden["tipo"].isin(CON_BALON + ["Ball Recovery", "Interception"])]
    propias = propias[["partido_id", "periodo", "equipo", "t"]].rename(columns={"t": "t_balon"})
    unidas = pd.merge_asof(
        presiones.sort_values("t"), propias.sort_values("t_balon"),
        left_on="t", right_on="t_balon", by=["partido_id", "periodo", "equipo"],
        direction="forward", allow_exact_matches=False)
    exito = (unidas["t_balon"] - unidas["t"]) <= VENTANA_PRESION
    return unidas[exito].groupby(CLAVES).size().rename("recuperaciones_presion").to_frame()


def tiros_enlazados(ev):
    """Tiros a puerta, penaltis incluidos, cada uno con el portero que estaba bajo palos:
    una fila por tiro con el portero (partido, jugador y grupo), si fue penalti, si acabo
    en gol y los datos del tiro. El enlace sale de los eventos relacionados de la accion
    del portero."""
    ev = con_grupo(ev)
    tiros = ev[ev["tipo"].eq("Shot") & ev["tiro_resultado"].isin(TIRO_A_PUERTA)].set_index("id")
    acciones = ev[ev["tipo"].eq("Goal Keeper") & ev["relacionados"].notna()
                  & ev["portero_tipo"].isin(PARADA + ["Goal Conceded"] + PENALTI_AL_PORTERO)]
    pares = acciones[CLAVES + ["relacionados"]].explode("relacionados")
    pares = pares[pares["relacionados"].isin(tiros.index)]
    pares = pares.drop_duplicates(["relacionados"]).rename(columns={"relacionados": "tiro"})
    del_tiro = tiros.loc[pares["tiro"], ["tiro_xg", "x", "y", "tiro_fin_x", "tiro_fin_y",
                                         "tiro_fin_z"]].reset_index(drop=True)
    pares = pd.concat([pares.reset_index(drop=True), del_tiro], axis=1)
    pares["penalti"] = pares["tiro"].map(tiros["tiro_tipo"]).eq("Penalty").to_numpy()
    pares["gol"] = pares["tiro"].map(tiros["tiro_resultado"]).eq("Goal").to_numpy()
    pares["cabeza"] = pares["tiro"].map(tiros["tiro_parte"]).eq("Head").to_numpy()
    return pares


def paradas_por_portero(enlazados, esperado):
    """Suma por portero y partido de los tiros enlazados. `esperado` es la probabilidad de
    gol de cada tiro. `varianza_paradas` es la suma de p (1 - p): lo que varian por puro
    azar los goles encajados en esos tiros. Su raiz es el margen de los goles evitados."""
    t = enlazados.assign(
        xg_a_puerta=esperado, varianza_paradas=esperado * (1.0 - esperado),
        goles_encajados=enlazados["gol"].astype(float),
        paradas=(~enlazados["gol"]).astype(float), tiros_a_puerta_recibidos=1.0,
        penaltis_a_puerta_recibidos=enlazados["penalti"].astype(float),
        penaltis_parados=(enlazados["penalti"] & ~enlazados["gol"]).astype(float))
    return t.groupby(CLAVES)[["xg_a_puerta", "varianza_paradas", "goles_encajados", "paradas",
                              "tiros_a_puerta_recibidos", "penaltis_a_puerta_recibidos",
                              "penaltis_parados"]].sum()


def tiros_al_portero(ev):
    """Paradas, goles encajados y goles esperados de los tiros a puerta recibidos por cada
    portero, con el xG previo al disparo (0,80 en los penaltis). `porteros.py` sustituye
    despues esos goles esperados por los de un modelo posterior al disparo."""
    enlazados = tiros_enlazados(ev)
    return paradas_por_portero(
        enlazados, enlazados["tiro_xg"].where(~enlazados["penalti"], PENALTI_A_PUERTA))


def por_partido(ev):
    """Todas las estadisticas de cada jugador en cada partido y cada puesto, en una
    tabla."""
    ev = con_grupo(ev)
    toques = intervenciones(ev)
    partes = [conteos(ev), xg_asistido(ev), cadenas_xg(toques), toques_en_el_area(toques),
              recuperaciones_tras_presion(ev), tiros_al_portero(ev)]
    tabla = pd.concat(partes, axis=1).fillna(0.0)
    tabla.index.names = CLAVES
    return tabla.reset_index()


def posesion_por_partido(ev):
    """Parte de los pases de cada partido que dio cada equipo: la aproximacion habitual a
    la posesion cuando solo hay eventos."""
    pases = ev[ev["tipo"].eq("Pass")].groupby(["partido_id", "equipo"]).size().rename("pases")
    total = pases.groupby("partido_id").transform("sum")
    return (pases / total).rename("posesion").reset_index()
