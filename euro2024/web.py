"""Datos y pagina de la web de resultados (carpeta web/).

    python main.py --paso web

La web no calcula ningun resultado: ensena las tablas de outputs/. Este modulo las reune en
un solo fichero (`web/datos/datos.js`), con los nombres en ingles que lee quien visita la
pagina, y rellena la plantilla (`web/plantilla.html` -> `web/index.html`) con las cifras del
proyecto, como hace `cifras.py` con el README: ninguna cifra de la pagina esta escrita a
mano, y `web/index.html` no se edita; se edita la plantilla.

Aqui solo se decide que se ensena y como se nombra, con una excepcion: el once del ranking,
que el proyecto no publicaba (D33 de docs/decisiones.md).

El once del ranking. El proyecto ordena a los jugadores dentro de su puesto y no hace una
clasificacion general (D22), asi que un once no puede ser "los once mejores". Una formacion
es una lista de huecos, cada uno de un puesto y de un lado del campo; en cada hueco entra el
jugador del ranking con mejor nota de ese puesto que jugo sobre todo en ese lado. El lado
sale de la posicion de StatsBomb en la que mas minutos jugo (columna `posicion`); quien jugo
por el centro vale para los dos lados cuando la linea no tiene hueco central. Nadie cambia
de puesto ni de lado: el segundo mejor lateral se queda fuera si jugo en el mismo lado que
el primero. La unica excepcion esta puesta a mano (`A_MANO`, D35). El hueco no es el papel
que tuvo: un interior de un medio de tres entra en un medio de dos, porque su nota se
calcula entre todos los centrocampistas. Si un jugador vale para dos huecos, elige primero
el de mejor nota.

Se ensena una sola formacion, el 4-2-3-1, que es la mas parecida a como jugaron los
jugadores del ranking, y solo si todos sus huecos tienen al menos `CANDIDATOS_MINIMOS`
jugadores entre los que elegir. Cada hueco lleva tambien los dos siguientes, porque el
orden de un puesto no es firme (`margen_por_puesto.csv`).
"""
import html
import json

import pandas as pd

from euro2024 import cifras, indice, onces
from euro2024.configuracion import GRUPOS, MINUTOS_EN_EL_PUESTO, MINUTOS_MINIMOS

# Direccion del repositorio en GitHub. Si se deja vacia, la pagina no ensena ningun enlace
# al codigo.
REPOSITORIO = "https://github.com/Vioque44/euro-2024-player-ranking"

# --- nombres en ingles ---------------------------------------------------------------------

# puesto -> (singular, plural, abreviatura)
PUESTOS = {
    "Portero": ("Goalkeeper", "Goalkeepers", "GK"),
    "Central": ("Centre back", "Centre backs", "CB"),
    "Lateral": ("Full back", "Full backs", "FB"),
    "Centrocampista": ("Midfielder", "Midfielders", "MF"),
    "Mediapunta/Extremo": ("Attacking midfielder or winger", "Attacking midfielders and wingers",
                           "AM/W"),
    "Delantero": ("Striker", "Strikers", "ST"),
}
SUBROLES = {
    "Portero": "Goalkeeper", "Lateral": "Full back", "Carrilero": "Wing back",
    "Central en defensa de cuatro": "Centre back in a back four",
    "Central en defensa de tres": "Centre back in a back three",
    "Pivote unico": "Single pivot", "Doble pivote": "Double pivot", "Interior": "Interior midfielder",
    "Banda": "Wide midfielder", "Extremo": "Winger", "Mediapunta": "Attacking midfielder",
    "Punta unico": "Lone striker", "Dos puntas": "Front two", "Segundo delantero": "Second striker",
}
DIMENSIONES = {
    "Paradas": "Shot stopping", "Dominio del area": "Command of the box",
    "Juego con el pie": "Passing", "Defensa": "Defending", "Juego aereo": "Aerial play",
    "Salida de balon": "Passing out", "Progresion": "Progression", "Creacion": "Chance creation",
    "Seguridad con balon": "Ball security", "Recuperacion": "Ball winning",
    "Creacion y llegada": "Creation and arrival", "Finalizacion": "Finishing",
    "Desborde": "Dribbling", "Trabajo sin balon": "Work off the ball", "Asociacion": "Link play",
    "Juego de espaldas": "Hold-up play", "Presion": "Pressing",
}
# estadistica -> (nombre, nombre corto para los ejes, formato). Formatos: "d1", "d2", "d3"
# (decimales), "p" (proporcion que se ensena como porcentaje) y "pp" (la misma, con signo)
METRICAS = {
    "goles_evitados_por_tiro": ("Goals prevented per shot on target", "Goals prevented / shot", "d3"),
    "balones_altos_cortados": ("High balls into the box claimed", "High balls claimed", "p"),
    "salidas_achiques_90": ("Sweeper actions and smothers per 90", "Sweeping / 90", "d2"),
    "pases_sobre_lo_esperado": ("Passes completed above expected, per pass", "Passing vs expected",
                                "pp"),
    "entradas_intercepciones_aj_90": ("Tackles and interceptions per 90, possession-adjusted",
                                      "Tackles + int. / 90", "d2"),
    "entrada_frente_regateado": ("Tackles against times dribbled past", "Tackles vs dribbled past",
                                 "p"),
    "despejes_aj_90": ("Clearances per 90, possession-adjusted", "Clearances / 90", "d2"),
    "bloqueos_aj_90": ("Blocks per 90, possession-adjusted", "Blocks / 90", "d2"),
    "faltas_cometidas_90": ("Fouls committed per 90", "Fouls committed / 90", "d2"),
    "aereos_ganados_90": ("Aerial duels won per 90", "Aerials won / 90", "d2"),
    "exito_aereo": ("Aerial duels won", "Aerial success", "p"),
    "precision_pase": ("Pass accuracy", "Pass accuracy", "p"),
    "precision_pase_presion": ("Pass accuracy under pressure", "Accuracy under pressure", "p"),
    "pases_progresivos_90": ("Progressive passes per 90", "Progressive passes / 90", "d2"),
    "pases_largos_completados_90": ("Long passes completed per 90", "Long passes / 90", "d2"),
    "conducciones_progresivas_90": ("Progressive carries per 90", "Progressive carries / 90", "d2"),
    "recuperaciones_presion_90": ("Pressure regains per 90", "Pressure regains / 90", "d2"),
    "progresiones_ultimo_tercio_90": ("Passes and carries into the final third per 90",
                                      "Into final third / 90", "d2"),
    "xg_elaboracion_90": ("xG build-up per 90", "xG build-up / 90", "d2"),
    "xa_juego_90": ("Open-play xA per 90", "Open-play xA / 90", "d2"),
    "entradas_al_area_90": ("Passes and carries into the box per 90", "Into the box / 90", "d2"),
    "centros_completados_90": ("Crosses completed per 90", "Crosses / 90", "d2"),
    "regates_completados_90": ("Dribbles completed per 90", "Dribbles / 90", "d2"),
    "exito_regate": ("Dribbles completed", "Dribble success", "p"),
    "perdidas_90": ("Turnovers per 90", "Turnovers / 90", "d2"),
    "npxg_90": ("Non-penalty xG per 90", "npxG / 90", "d2"),
    "goles_netos_90": ("Net goals per 90", "Net goals / 90", "d2"),
    "xg_por_tiro": ("Non-penalty xG per shot", "xG per shot", "d3"),
    "toques_area_90": ("Touches in the box per 90", "Box touches / 90", "d2"),
    "faltas_recibidas_ataque_90": ("Fouls won when attacking per 90", "Fouls won / 90", "d2"),
    "presiones_aj_90": ("Pressures per 90, possession-adjusted", "Pressures / 90", "d2"),
}
MOTIVOS = {
    indice.POCOS_MINUTOS: "Fewer than 270 minutes in the tournament",
    indice.POCO_EN_SU_PUESTO: "Fewer than 180 minutes in his position: he split the tournament "
                              "between several",
}
SITUACIONES = {
    "Infravalorado": ("undervalued", "Undervalued"),
    "Depende de cómo se agrupen las ligas": ("depends", "Cheap under only one league grouping"),
    "Valía poco, pero no acabó en el tercio superior de su puesto":
        ("cheap", "Cheap, but did not finish in the top third of his position"),
    "Valía lo normal o más": ("normal", "Worth what was normal for his profile, or more"),
    "Tenía 30 años o más": ("older", "Aged 30 or over"),
    "Valoración anterior a mayo de 2024": ("old", "Last valuation older than May 2024"),
    "Sin valoración previa al torneo": ("none", "No valuation before the tournament"),
    "Portero: sin modelo de valor": ("goalkeeper", "Goalkeeper: no value model"),
}
COMPETICIONES = {
    "Toda la muestra": "Whole sample", "Eurocopa 2024": "Euro 2024", "Eurocopa 2020": "Euro 2020",
    "Mundial 2018": "World Cup 2018", "Mundial 2022": "World Cup 2022",
    "Copa America 2024": "Copa América 2024", "Copa Africa 2023": "Africa Cup of Nations 2023",
    "La Liga 2015/16": "La Liga 2015/16", "Premier League 2015/16": "Premier League 2015/16",
    "Serie A 2015/16": "Serie A 2015/16", "Ligue 1 2015/16": "Ligue 1 2015/16",
    "Bundesliga 2015/16": "Bundesliga 2015/16 (Bayer Leverkusen only)",
}
ACCIONES = {
    "presiones": "Pressures", "despejes": "Clearances", "bloqueos": "Blocks", "entradas": "Tackles",
    "entradas_ganadas": "Tackles won", "intercepciones": "Interceptions",
    "intercepciones_ganadas": "Interceptions won", "recuperaciones_presion": "Pressure regains",
    "contrapresiones": "Counterpressures", "pases_progresivos": "Progressive passes",
    "conducciones_progresivas": "Progressive carries",
    "pases_ultimo_tercio": "Passes into the final third",
    "conducciones_ultimo_tercio": "Carries into the final third",
    "pases_al_area": "Passes into the box", "conducciones_al_area": "Carries into the box",
    "xg_elaboracion": "xG build-up", "toques_area": "Touches in the box",
    "centros_completados": "Crosses completed", "pases_largos_completados": "Long passes completed",
}
# seleccion -> codigo de su bandera (web/img/banderas)
EQUIPOS = {
    "Albania": "al", "Austria": "at", "Belgium": "be", "Croatia": "hr", "Czech Republic": "cz",
    "Denmark": "dk", "England": "gb-eng", "France": "fr", "Georgia": "ge", "Germany": "de",
    "Hungary": "hu", "Italy": "it", "Netherlands": "nl", "Poland": "pl", "Portugal": "pt",
    "Romania": "ro", "Scotland": "gb-sct", "Serbia": "rs", "Slovakia": "sk", "Slovenia": "si",
    "Spain": "es", "Switzerland": "ch", "Turkey": "tr", "Ukraine": "ua",
}

# --- el once del ranking -------------------------------------------------------------------

IZQUIERDA, CENTRO, DERECHA = "izquierda", "centro", "derecha"

# formacion -> huecos: (clave, nombre, puesto, lado, subroles que jugaron asi, x, y). Sin lado,
# el hueco es de cualquiera del puesto. El campo se mira desde detras de la porteria propia:
# x de 0 (banda izquierda) a 100; y de 0 (porteria propia) a 100.
FORMACIONES = {
    "4-2-3-1": [
        ("GK", "Goalkeeper", "Portero", None, ("Portero",), 50, 5),
        ("LB", "Left back", "Lateral", IZQUIERDA, ("Lateral",), 12, 28),
        ("LCB", "Left centre back", "Central", IZQUIERDA, ("Central en defensa de cuatro",), 36, 22),
        ("RCB", "Right centre back", "Central", DERECHA, ("Central en defensa de cuatro",), 64, 22),
        ("RB", "Right back", "Lateral", DERECHA, ("Lateral",), 88, 28),
        ("LCM", "Left central midfielder", "Centrocampista", IZQUIERDA, ("Doble pivote",), 36, 45),
        ("RCM", "Right central midfielder", "Centrocampista", DERECHA, ("Doble pivote",), 64, 45),
        ("LW", "Left attacking midfielder or winger", "Mediapunta/Extremo", IZQUIERDA,
         ("Extremo", "Banda", "Mediapunta"), 13, 68),
        ("CAM", "Central attacking midfielder", "Mediapunta/Extremo", CENTRO, ("Mediapunta",), 50, 65),
        ("RW", "Right attacking midfielder or winger", "Mediapunta/Extremo", DERECHA,
         ("Extremo", "Banda", "Mediapunta"), 87, 68),
        ("CF", "Striker", "Delantero", None, ("Punta unico",), 50, 87),
    ],
}
SIGUIENTES = 2          # candidatos que se ensenan detras del elegido de cada hueco
# Una formacion solo se ensena si en todos sus huecos hay al menos estos jugadores del
# ranking entre los que elegir. Con menos, el hueco lo ocupa casi cualquiera: un 4-3-3
# elegiria a su pivote unico entre los pocos que jugaron por el centro (`PIVOTE_UNICO`).
CANDIDATOS_MINIMOS = 6
PIVOTE_UNICO = ("Centrocampista", CENTRO)
CASI_EMPATE = 0.2       # puntos de nota por debajo de los cuales un hueco se decide por nada
# Huecos puestos a mano, fuera de la regla del lado (D35): formacion -> hueco -> (jugador_id,
# por que, en el ingles de la pagina). Pepe, segundo central del ranking, jugo casi todo el
# torneo de central izquierdo, como Laporte; es diestro y puede jugar por la derecha, asi que
# ocupa el hueco de central derecho en vez de quedarse fuera. No cambia ninguna nota.
A_MANO = {
    "4-2-3-1": {"RCB": (20016, ("he is right-footed and can play on the right, although "
                                "most of his minutes were at left centre back"))},
}


def lado(posicion):
    """Lado del campo de una posicion de StatsBomb, por como empieza su nombre."""
    if posicion.startswith("Left"):
        return IZQUIERDA
    return DERECHA if posicion.startswith("Right") else CENTRO


def candidatos(ranking, grupo, lado_, con_hueco_central=True):
    """Jugadores del ranking que valen para un hueco, de mejor a peor nota: los de ese puesto
    que jugaron sobre todo en ese lado. Sin lado, todos los del puesto. Quien jugo por el
    centro vale para los dos lados si la linea no tiene hueco central."""
    suyos = ranking[ranking["grupo"] == grupo]
    if lado_ is not None:
        lados = suyos["posicion"].map(lado)
        vale = lados == lado_
        if lado_ != CENTRO and not con_hueco_central:
            vale |= lados == CENTRO
        suyos = suyos[vale]
    return suyos.sort_values(["nota", "jugador_id"], ascending=[False, True])


def once_del_ranking(ranking):
    """De cada formacion, quien ocupa cada hueco y los que le siguen. Una fila por formacion,
    hueco y jugador ensenado (`orden` 1 es el elegido), con los candidatos que tenia el
    hueco. Si un jugador vale para dos huecos, se reparte de mejor a peor nota: el mejor
    disponible elige primero. Antes se ocupan los huecos de `A_MANO`: su jugador entra en la
    lista del hueco aunque jugase en el otro lado y ya no vale para ningun otro; si no esta
    en el ranking, o no es de ese puesto, el hueco sigue la regla."""
    filas = []
    for formacion, huecos in FORMACIONES.items():
        con_centro = {grupo for _, _, grupo, lado_, *_ in huecos if lado_ == CENTRO}
        del_hueco, a_mano = {}, {}
        for clave, _, grupo, lado_, *_ in huecos:
            suyos = candidatos(ranking, grupo, lado_, grupo in con_centro)
            puesto = A_MANO.get(formacion, {}).get(clave)
            if puesto is not None:
                suyo = ranking[(ranking["jugador_id"] == puesto[0]) & (ranking["grupo"] == grupo)]
                if len(suyo):
                    a_mano[clave] = int(puesto[0])
                    suyos = (pd.concat([suyos[suyos["jugador_id"] != puesto[0]], suyo])
                             .sort_values(["nota", "jugador_id"], ascending=[False, True]))
            del_hueco[clave] = suyos
        elegidos = dict(a_mano)
        pendientes = [clave for clave in del_hueco if len(del_hueco[clave]) and clave not in elegidos]
        while pendientes:
            libres = {clave: del_hueco[clave][~del_hueco[clave]["jugador_id"].isin(
                set(elegidos.values()))] for clave in pendientes}
            pendientes = [clave for clave in pendientes if len(libres[clave])]
            if not pendientes:
                break
            # el hueco cuyo mejor candidato libre tiene mas nota; a igualdad, el primero
            clave = max(pendientes, key=lambda c: (libres[c]["nota"].iloc[0], -pendientes.index(c)))
            elegidos[clave] = int(libres[clave]["jugador_id"].iloc[0])
            pendientes.remove(clave)
        for clave, _, grupo, lado_, *_ in huecos:
            if clave not in elegidos:
                continue
            suyos = del_hueco[clave]
            siguientes = suyos[~suyos["jugador_id"].isin(set(elegidos.values()))].head(SIGUIENTES)
            ensenados = pd.concat([suyos[suyos["jugador_id"] == elegidos[clave]], siguientes])
            for orden, jugador in enumerate(ensenados.itertuples(), start=1):
                filas.append({"formacion": formacion, "hueco": clave, "grupo": grupo,
                              "lado": lado_ or "", "candidatos": len(suyos), "orden": orden,
                              "jugador_id": jugador.jugador_id, "nombre": jugador.nombre,
                              "posicion": jugador.posicion, "nota": jugador.nota,
                              "a_mano": bool(a_mano.get(clave) == jugador.jugador_id)})
    return pd.DataFrame(filas)


# --- lectura -------------------------------------------------------------------------------

TABLAS = ["ranking", "detalle", "jugadores", "pesos", "margen_por_puesto", "fuera_del_ranking",
          "notas_partido", "otros_puestos", "partidos", "onces", "onces_resumen",
          "valor_esperado", "infravalorados", "infravalorados_segun_ligas",
          "infravalorados_seguimiento", "modelo_paradas", "ajuste_posesion", "cifras_readme"]


def leer(salidas):
    """Las tablas publicadas que ensena la web."""
    tablas = {nombre: pd.read_csv(salidas / f"{nombre}.csv") for nombre in TABLAS
              if nombre != "cifras_readme"}
    tablas["cifras_readme"] = pd.read_csv(salidas / "cifras_readme.csv", dtype=str)
    return tablas


# --- cifras de la pagina -------------------------------------------------------------------

def _fecha(texto):
    """"14 June 2024"."""
    fecha = pd.Timestamp(texto)
    return f"{fecha.day} {fecha.month_name()} {fecha.year}"


def cifras_de_la_web(tablas, de_las_fotos):
    """Cifras que pide la plantilla de la pagina y no estan entre las del README."""
    ranking, partidos, pesos = tablas["ranking"], tablas["partidos"], tablas["pesos"]
    final = partidos[partidos["fase"] == "Final"].iloc[0]
    con_foto = de_las_fotos[de_las_fotos["fichero"].fillna("") != ""]
    once = once_del_ranking(ranking)
    c = {
        "web_repositorio": REPOSITORIO,
        "web_equipos": cifras.n(pd.concat([partidos["local"], partidos["visitante"]]).nunique()),
        "web_inicio": _fecha(partidos["fecha"].min()),
        "web_fin": _fecha(partidos["fecha"].max()),
        "web_final": f"{final['local']} {final['goles_local']}–{final['goles_visitante']} "
                     f"{final['visitante']}",
        "web_puestos": cifras.n(len(GRUPOS)),
        "web_bloques": cifras.n(len(pesos.drop_duplicates(["grupo", "dimension"]))),
        "web_estadisticas": cifras.n(pesos["metrica"].nunique()),
        "web_estadisticas_en_plantillas": cifras.n(len(pesos)),
        "web_replicas": cifras.n(indice.REPLICAS),
        "web_semilla": str(indice.SEMILLA),
        "web_minutos_minimos": cifras.n(MINUTOS_MINIMOS),
        "web_minutos_en_el_puesto": cifras.n(MINUTOS_EN_EL_PUESTO),
        "web_sin_ranking": cifras.n(len(tablas["fuera_del_ranking"])),
        "web_primero_min": cifras.por_ciento(tablas["margen_por_puesto"]["primero_se_mantiene"].min()),
        "web_primero_max": cifras.por_ciento(tablas["margen_por_puesto"]["primero_se_mantiene"].max()),
        "web_fichas": cifras.n(len(de_las_fotos)),
        "web_fotos": cifras.n(len(con_foto)),
        "web_sin_foto": cifras.n(len(de_las_fotos) - len(con_foto)),
    }
    c.update(_cifras_del_once(once, ranking, tablas["margen_por_puesto"]))
    c.update(_cifras_de_las_simulaciones(ranking))
    por_equipo = ranking.groupby("equipo").size()
    c["web_min_por_equipo"] = cifras.n(por_equipo.min())
    c["web_max_por_equipo"] = cifras.n(por_equipo.max())
    return c


def _cifras_de_las_simulaciones(ranking):
    """Lo que la pagina necesita para contar el remuestreo con palabras llanas: con cuantos
    partidos se hace una nota y, de los jugadores con la etiqueta de tercio superior, el que
    la conserva en mas replicas y el que la conserva en menos (a igualdad, el de mejor
    puesto). Las replicas se dan en numero, no en porcentaje: 399 de 400 no es «el 100 %»."""
    etiquetados = ranking[ranking["tercio_superior"].eq(True)]
    orden = ["prob_tercio_superior", "puesto", "jugador_id"]
    firme = etiquetados.sort_values(orden, ascending=[False, True, True]).iloc[0]
    dudoso = etiquetados.sort_values(orden).iloc[0]
    c = {"web_partidos_min": cifras.n(ranking["partidos_puesto"].min()),
         "web_partidos_max": cifras.n(ranking["partidos_puesto"].max())}
    for clave, fila in (("firme", firme), ("dudoso", dudoso)):
        c[f"web_{clave}_nombre"] = fila["nombre"]
        c[f"web_{clave}_puesto"] = PUESTOS[fila["grupo"]][1].lower()
        c[f"web_{clave}_veces"] = cifras.n(round(fila["prob_tercio_superior"] * indice.REPLICAS))
    return c


def _cifras_del_once(once, ranking, margen):
    """Lo que la pagina dice del once: cuantos candidatos tiene el hueco con menos, cuantos
    huecos se deciden por menos que el margen del puesto, cuales casi por nada, quien se
    queda fuera con mejor nota que uno de dentro, quien ocupa un hueco con otro papel del
    que tuvo, quien esta puesto a mano y cuantos jugadores del ranking jugaron como pide la
    formacion."""
    formacion = next(iter(FORMACIONES))
    huecos = FORMACIONES[formacion]
    suyos = once[once["formacion"] == formacion]
    elegidos = suyos[suyos["orden"] == 1].set_index("hueco")
    segundos = suyos[suyos["orden"] == 2].set_index("hueco")["nota"]
    ventaja = (elegidos["nota"] - segundos).dropna()
    del_margen = margen.set_index("grupo")["margen_nota"]
    dentro_del_margen = ventaja < elegidos.loc[ventaja.index, "grupo"].map(del_margen)
    nombres = {clave: nombre.lower() for clave, nombre, *_ in huecos}
    casi = [f"the {nombres[hueco]}" for hueco in ventaja.index if ventaja[hueco] < CASI_EMPATE]
    # fuera del once con mejor nota que alguno de los elegidos de su puesto
    dentro = ranking[ranking["jugador_id"].isin(elegidos["jugador_id"])]
    corte = dentro.groupby("grupo")["nota"].min()
    fuera = ranking[~ranking["jugador_id"].isin(elegidos["jugador_id"])
                    & (ranking["nota"] > ranking["grupo"].map(corte))]
    # elegidos que en el torneo tuvieron otro papel que el del hueco
    subrol = ranking.set_index("jugador_id")["subrol"]
    otro_papel = [f"{elegidos.loc[clave, 'nombre']} ({SUBROLES[subrol[elegidos.loc[clave, 'jugador_id']]].lower()})"
                  for clave, _, _, _, papeles, _, _ in huecos
                  if clave in elegidos.index and subrol[elegidos.loc[clave, "jugador_id"]] not in papeles]
    # puestos a mano (D35)
    a_mano = [f"{f.nombre} at {nombres[f.hueco]} ({A_MANO[formacion][f.hueco][1]})"
              for f in suyos[(suyos["orden"] == 1) & suyos["a_mano"]].itertuples()]
    cuantos = ranking["subrol"].value_counts()
    c = {"web_formaciones": cifras._enumerar(FORMACIONES),
         "web_huecos": cifras.n(len(elegidos)),
         "web_candidatos_minimos": cifras.n(CANDIDATOS_MINIMOS),
         "web_once_candidatos_min": cifras.n(elegidos["candidatos"].min()),
         "web_once_dentro_del_margen": cifras.n(dentro_del_margen.sum()),
         "web_once_casi_empates": cifras._enumerar(casi),
         "web_once_fuera": cifras._enumerar(fuera.sort_values(["grupo", "puesto"])["nombre"]),
         "web_once_otro_papel": cifras._enumerar(otro_papel) or "none",
         "web_once_a_mano": cifras._enumerar(a_mano) or "nobody",
         "web_candidatos_pivote": cifras.n(len(candidatos(ranking, *PIVOTE_UNICO))),
         # como jugaron los del ranking: lo que hace del 4-2-3-1 la formacion que se ensena
         "web_centrales_de_cuatro": cifras.n(cuantos.get("Central en defensa de cuatro", 0)),
         "web_laterales_no_carrileros": cifras.n(cuantos.get("Lateral", 0)),
         "web_doble_pivote": cifras.n(cuantos.get("Doble pivote", 0)),
         "web_punta_unico": cifras.n(cuantos.get("Punta unico", 0)),
         # y los que jugaron con defensa de tres, que es por lo que no se ensena
         "web_centrales_de_tres": cifras.n(cuantos.get("Central en defensa de tres", 0)),
         "web_carrileros": cifras.n(cuantos.get("Carrilero", 0))}
    return c


# --- datos ---------------------------------------------------------------------------------

def _n(valor, decimales=2):
    """Numero para la pagina: None si falta, redondeado si no."""
    if valor is None or pd.isna(valor):
        return None
    if decimales == 0:
        return round(float(valor))
    return round(float(valor), decimales)


def _t(valor):
    return None if valor is None or pd.isna(valor) else str(valor)


def _si(valor):
    return None if valor is None or pd.isna(valor) else bool(valor)


def _grupos(pesos, margen, ranking):
    del_margen = margen.set_index("grupo")
    lista = []
    for grupo in GRUPOS:
        dimensiones = []
        for dimension, suyas in pesos[pesos["grupo"] == grupo].groupby("dimension", sort=False):
            primera = suyas.iloc[0]
            dimensiones.append({
                "id": dimension, "nombre": DIMENSIONES[dimension],
                "peso": _n(primera["peso_dimension"], 4),
                "peso_iguales": _n(primera["peso_dimension_dimensiones_iguales"], 4),
                "peso_metricas": _n(primera["peso_dimension_metricas_iguales"], 4),
                "efectiva": _n(primera["parte_efectiva"], 4),
                "metricas": [{"id": m.metrica, "nombre": METRICAS[m.metrica][0],
                              "corto": METRICAS[m.metrica][1], "formato": METRICAS[m.metrica][2],
                              "mas": bool(m.mas_es_mejor),
                              "minimo": indice.INTENTOS_MINIMOS.get(m.metrica)}
                             for m in suyas.itertuples()]})
        singular, plural, corto = PUESTOS[grupo]
        suyo = del_margen.loc[grupo]
        lista.append({
            "id": grupo, "nombre": singular, "plural": plural, "corto": corto,
            "jugadores": int((ranking["grupo"] == grupo).sum()),
            "margen_nota": _n(suyo["margen_nota"]), "margen_puesto": _n(suyo["margen_puesto"]),
            "primero": _n(suyo["primero_se_mantiene"], 4),
            "tres_primeros": _n(suyo["tres_primeros_se_mantienen"], 4),
            "dimensiones": dimensiones})
    return lista


def tendria(detalle):
    """El percentil que tendria cada porcentaje que no cuenta por tener menos intentos de los
    pedidos (`indice.INTENTOS_MINIMOS`), entre los jugadores del puesto para los que si
    cuenta y con el mismo calculo que el indice. Solo lo dibuja el radar de la web, marcado
    como fuera de la nota: no entra en ninguna nota ni cambia ningun puesto. Vacio en el
    resto de filas."""
    orientado = detalle["valor"].where(detalle["mas_es_mejor"].astype(bool), -detalle["valor"])
    fuera = detalle["percentil"].isna() & detalle["valor"].notna() & detalle["intentos"].gt(0)
    cuentan = detalle["percentil"].notna()
    resultado = pd.Series(float("nan"), index=detalle.index)
    for clave, suyas in detalle[fuera].groupby(["grupo", "dimension", "metrica"]):
        referencia = orientado[cuentan & (detalle[["grupo", "dimension", "metrica"]]
                                          == clave).all(axis=1)]
        if len(referencia):
            resultado[suyas.index] = indice.percentil(orientado[suyas.index], referencia)
    return resultado


def _medidas(detalle, grupos):
    """De cada jugador de una tabla de detalle, [valor, percentil, intentos] de cada
    estadistica de la plantilla de su puesto, en el orden de la plantilla. Un porcentaje que
    no cuenta por tener pocos intentos lleva un cuarto valor: el percentil que tendria
    (`tendria`), que solo dibuja el radar."""
    orden = {g["id"]: [(d["id"], m["id"]) for d in g["dimensiones"] for m in d["metricas"]]
             for g in grupos}
    detalle = detalle.assign(tendria=tendria(detalle))
    medidas = {}
    for (jugador, grupo), suyas in detalle.groupby(["jugador_id", "grupo"], sort=False):
        por_clave = suyas.set_index(["dimension", "metrica"])
        medidas[int(jugador)] = [
            [_n(por_clave.loc[clave, "valor"], 4), _n(por_clave.loc[clave, "percentil"], 1),
             _n(por_clave.loc[clave, "intentos"], 0)]
            + ([_n(por_clave.loc[clave, "tendria"], 1)]
               if pd.notna(por_clave.loc[clave, "tendria"]) else [])
            for clave in orden[grupo]]
    return medidas


def _dimensiones(detalle, grupos):
    """Nota de cada jugador en cada dimension de su puesto, en el orden de la plantilla."""
    orden = {g["id"]: [d["id"] for d in g["dimensiones"]] for g in grupos}
    notas = {}
    for (jugador, grupo), suyas in detalle.groupby(["jugador_id", "grupo"], sort=False):
        por_dimension = suyas.drop_duplicates("dimension").set_index("dimension")["nota_dimension"]
        notas[int(jugador)] = [_n(por_dimension[d], 1) for d in orden[grupo]]
    return notas


def _partidos_de_cada_jugador(notas, partidos, ranking):
    """Actuaciones puntuadas de cada jugador del ranking en su puesto: fecha, rival, fase,
    minutos y nota del juego de la actuacion."""
    grupo = ranking.set_index("jugador_id")["grupo"]
    suyas = notas[notas["jugador_id"].map(grupo) == notas["grupo"]].merge(partidos, on="partido_id")
    suyas["rival"] = suyas["visitante"].where(suyas["equipo"] == suyas["local"], suyas["local"])
    suyas = suyas.sort_values(["jugador_id", "fecha", "partido_id"])
    return {int(jugador): [[f.fecha, f.rival, f.fase, _n(f.minutos, 0), _n(f.nota, 1)]
                           for f in de_el.itertuples()]
            for jugador, de_el in suyas.groupby("jugador_id", sort=False)}


def _valores(fila):
    return [_n(fila[columna], 0) for columna in
            ("valor_previo", "valor_jul_2024", "valor_dic_2024", "valor_jun_2025",
             "valor_dic_2025", "valor_jun_2026")]


def _del_ranking(tablas, grupos):
    ranking = tablas["ranking"].sort_values(["grupo", "puesto"])
    medidas = _medidas(tablas["detalle"], grupos)
    dimensiones = _dimensiones(tablas["detalle"], grupos)
    de_cada_partido = _partidos_de_cada_jugador(tablas["notas_partido"], tablas["partidos"],
                                                ranking)
    del_torneo = tablas["jugadores"].set_index("jugador_id")
    del_mercado = tablas["valor_esperado"].set_index("jugador_id")
    de_los_onces = tablas["onces"].set_index("jugador_id")["listas"]
    otros = tablas["otros_puestos"]
    lista = []
    for fila in ranking.to_dict("records"):
        jugador = int(fila["jugador_id"])
        torneo, mercado = del_torneo.loc[jugador], del_mercado.loc[jugador]
        registro = {
            "id": jugador, "nombre": fila["nombre"], "completo": _t(torneo["nombre_completo"]),
            "equipo": fila["equipo"], "grupo": fila["grupo"], "subrol": SUBROLES[fila["subrol"]],
            "posicion": fila["posicion"], "puesto": int(fila["puesto"]),
            "nota": _n(fila["nota"]), "percentil": _n(fila["percentil_nota"], 1),
            "tercio": _si(fila["tercio_superior"]), "prob": _n(fila["prob_tercio_superior"], 4),
            "juego": _n(fila["nota_juego"]), "participacion": _n(fila["participacion"], 1),
            "partidos_eq": _n(fila["partidos_equivalentes"]), "minutos": _n(fila["minutos"], 0),
            "min_puesto": _n(fila["minutos_puesto"], 0),
            "min_suplente": _n(fila["minutos_suplente"], 0), "partidos": int(fila["partidos"]),
            "posesion": _n(fila["posesion"], 3), "cuota": _n(fila["cuota_grupo"], 3),
            "repartido": bool(fila["puesto_repartido"]), "corta": bool(fila["muestra_corta"]),
            "pct_subrol": _n(fila["percentil_nota_subrol"], 1),
            "p_juego": int(fila["puesto_juego"]), "p_dim": int(fila["puesto_dimensiones_iguales"]),
            "p_met": int(fila["puesto_metricas_iguales"]), "p_pos": int(fila["puesto_posesion"]),
            "dims": dimensiones[jugador], "mets": medidas[jugador],
            "goles": _n(torneo["goles"], 0), "asistencias": _n(torneo["asistencias"], 0),
            "tiros": _n(torneo["tiros"], 0), "npxg": _n(torneo["npxg"]), "xa": _n(torneo["xa"]),
            "edad": _n(mercado["edad"], 1), "club": _t(mercado["club"]),
            "liga": _t(mercado["nivel_liga"]), "valores": _valores(mercado),
            "esperado": _n(mercado["valor_esperado"], 0),
            "veces": _n(mercado["veces_lo_esperado"]),
            "veces_agr": _n(mercado["veces_lo_esperado_agrupadas"]),
            "situacion": SITUACIONES[mercado["situacion"]][0],
            "cambio": _n(mercado["cambio_jun_2026"]),
            "cambio_esperado": _n(mercado["cambio_esperado_jun_2026"]),
            "onces": de_los_onces[jugador].split(", ") if jugador in de_los_onces.index else [],
            "partidos_lista": de_cada_partido.get(jugador, []),
            "otros": [[o.grupo, _n(o.minutos, 0), int(o.partidos), _n(o.nota_juego, 1)]
                      for o in otros[otros["jugador_id"] == jugador].itertuples()],
        }
        if fila["grupo"] == "Portero":
            registro["portero"] = [_n(fila["tiros_a_puerta_recibidos"], 0),
                                   _n(fila["goles_evitados"]),
                                   _n(fila["margen_goles_evitados"])]
        lista.append(registro)
    return lista


def _sin_ranking(fuera):
    """Quien jugo y no entra en el ranking: [id, nombre, seleccion, puesto, minutos, minutos
    en su puesto, motivo]. El motivo es un indice de `motivos`."""
    motivos = list(dict.fromkeys(fuera["motivo"]))
    filas = [[int(f.jugador_id), f.nombre, f.equipo, f.grupo, _n(f.minutos, 0),
              _n(f.minutos_puesto, 0), motivos.index(f.motivo)]
             for f in fuera.sort_values(["equipo", "nombre"]).itertuples()]
    return {"motivos": [MOTIVOS[m] for m in motivos], "jugadores": filas}


def _de_los_onces(tablas):
    resumen = tablas["onces_resumen"]
    return {
        "listas": [{"id": nombre, "fuente": direccion} for nombre, direccion in onces.FUENTES.items()],
        "jugadores": [{"id": int(f.jugador_id), "nombre": f.nombre, "listas": f.listas.split(", ")}
                      for f in tablas["onces"].itertuples()],
        "resumen": [{"once": "All players" if f.once == "Todos los jugadores" else f.once,
                     "jugadores": int(f.jugadores), "de_campo": int(f.de_campo_en_el_ranking),
                     "tres_primeros": int(f.entre_los_tres_primeros),
                     "tercio": int(f.en_el_tercio_superior),
                     "por_minutos": int(f.tercio_superior_por_minutos),
                     "por_partidos": int(f.tercio_superior_por_partidos),
                     "por_juego": int(f.tercio_superior_por_juego),
                     "al_azar": _n(f.tercio_superior_al_azar, 1)} for f in resumen.itertuples()],
    }


def _del_once(ranking):
    once = once_del_ranking(ranking)
    formaciones = []
    for formacion, huecos in FORMACIONES.items():
        suyos = once[once["formacion"] == formacion]
        a_mano = set(suyos.loc[suyos["a_mano"], "hueco"])
        formaciones.append({"id": formacion, "huecos": [
            {"id": clave, "nombre": nombre, "x": x, "y": y,
             "candidatos": int(suyos.loc[suyos["hueco"] == clave, "candidatos"].iloc[0]),
             "jugadores": [int(j) for j in suyos.loc[suyos["hueco"] == clave, "jugador_id"]],
             # por que su elegido esta puesto a mano (D35); vacio si sigue la regla
             "a_mano": A_MANO[formacion][clave][1] if clave in a_mano else None}
            for clave, nombre, _, _, _, x, y in huecos if (suyos["hueco"] == clave).any()]})
    return formaciones


def _de_las_fotos(de_las_fotos):
    con_foto = de_las_fotos[de_las_fotos["fichero"].fillna("") != ""]
    return {str(int(f.jugador_id)): {"fichero": f.fichero, "encuadre": _t(f.encuadre),
                                     "autor": _t(f.autor) or "Unknown author",
                                     "licencia": _t(f.licencia), "url_licencia": _t(f.url_licencia),
                                     "url": _t(f.url_commons)}
            for f in con_foto.sort_values("jugador_id").itertuples()}


def datos(tablas, de_las_fotos, valores):
    """Todo lo que lee la pagina, como un diccionario que se escribe en JSON."""
    ranking = tablas["ranking"]
    grupos = _grupos(tablas["pesos"], tablas["margen_por_puesto"], ranking)
    del_ranking = _del_ranking(tablas, grupos)
    partidos = tablas["partidos"]
    modelo, ajuste = tablas["modelo_paradas"], tablas["ajuste_posesion"]
    return {
        "repositorio": REPOSITORIO,
        "cifras": valores,
        "grupos": grupos,
        "equipos": [{"id": equipo, "bandera": EQUIPOS[equipo],
                     "jugadores": int((ranking["equipo"] == equipo).sum())}
                    for equipo in sorted(set(partidos["local"]) | set(partidos["visitante"]))],
        "jugadores": del_ranking,
        "sin_ranking": _sin_ranking(tablas["fuera_del_ranking"]),
        "situaciones": {clave: nombre for clave, nombre in SITUACIONES.values()},
        "once": _del_once(ranking),
        "onces": _de_los_onces(tablas),
        "seguimiento": [{"desde": f.desde, "hasta": f.hasta, "lista": int(f.infravalorados),
                         "mediana_lista": _n(f.mediana_infravalorados),
                         "resto": int(f.igual_de_baratos),
                         "mediana_resto": _n(f.mediana_igual_de_baratos)}
                        for f in tablas["infravalorados_seguimiento"].itertuples()],
        "modelo": [{"competicion": COMPETICIONES[f.competicion], "tiros": int(f.tiros),
                    "goles": int(f.goles), "esperados": _n(f.goles_esperados, 1),
                    "modelo": _n(f.perdida_modelo, 4),
                    "recalibrado": _n(f.perdida_xg_recalibrado, 4),
                    "previo": _n(f.perdida_xg_previo, 4)} for f in modelo.itertuples()],
        "ajuste": [{"accion": ACCIONES[f.accion], "grupo": f.grupo,
                    "propia": f.posesion == "propia", "exponente": _n(f.exponente),
                    "estimado": _n(f.exponente_estimado), "antes": _n(f.relacion_sin_ajustar, 3),
                    "despues": _n(f.relacion_ajustada, 3)} for f in ajuste.itertuples()],
        "partidos": [{"fecha": f.fecha, "fase": f.fase, "local": f.local, "visitante": f.visitante,
                      "goles": [int(f.goles_local), int(f.goles_visitante)]}
                     for f in partidos.itertuples()],
        "fotos": _de_las_fotos(de_las_fotos),
    }


def texto_js(contenido):
    """El fichero de datos de la pagina: una asignacion, para que la pagina se pueda abrir
    tambien desde el disco, sin servidor."""
    return ("// Generado por `python main.py --paso web` con las tablas de outputs/. No se edita.\n"
            "window.EURO2024 = "
            + json.dumps(contenido, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            + ";\n")


def pagina(plantilla, valores):
    """La pagina con cada marca `{{clave}}` de la plantilla sustituida por su cifra."""
    return cifras.rellenar(plantilla, {clave: html.escape(str(valor), quote=True)
                                       for clave, valor in valores.items()})


def construir(salidas, de_las_fotos, plantilla, carpeta):
    """Escribe `datos/datos.js` e `index.html` en `carpeta` y devuelve las cifras usadas."""
    tablas = leer(salidas)
    valores = dict(zip(tablas["cifras_readme"]["clave"], tablas["cifras_readme"]["valor"]))
    valores.update(cifras_de_la_web(tablas, de_las_fotos))
    (carpeta / "datos").mkdir(parents=True, exist_ok=True)
    (carpeta / "datos" / "datos.js").write_text(
        texto_js(datos(tablas, de_las_fotos, valores)), encoding="utf-8", newline="\n")
    (carpeta / "index.html").write_text(
        pagina(plantilla.read_text(encoding="utf-8"), valores), encoding="utf-8", newline="\n")
    return valores
