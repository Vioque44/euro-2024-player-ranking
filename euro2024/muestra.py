"""Muestra amplia: las demas competiciones masculinas completas de StatsBomb Open Data,
reducidas a tablas compactas.

Con 51 partidos no se pueden estimar dos herramientas de medida del proyecto: el modelo de
paradas de los porteros (`porteros.py`) y la comprobacion del ajuste por posesion
(`ajuste.comprobar`). Para eso se usa esta muestra. Cada partido se trae (a una carpeta
temporal si no esta ya en disco), se reduce a dos tablas y se escribe por lotes de partidos
en data/intermedio/muestra:

- eventos: una fila por evento con las columnas que usa el proyecto (`compactar`);
- alineaciones: tramos de posicion de cada jugador.

Cada lote se anota en el manifiesto de la carpeta con su huella y sus columnas: un lote
anotado esta hecho. `borrar_originales` borra de data/raw los ficheros originales, solo si
se pide; sin ellos, un lote solo se puede rehacer volviendo a descargarlo.

De los lotes salen las estadisticas de cada jugador en cada partido y las entradas del
modelo de paradas (`estadisticas_de_la_muestra`). El paso `porteros` de main.py entrena el
modelo y deja la tabla completa y las de porteros, que aqui solo se leen.

En la carpeta hay tambien analisis_ajuste.csv, analisis_sesgo.csv y fichas.csv, de un
analisis anterior cuyo codigo ya no esta en el proyecto (fichas.csv es la fuente de
docs/fichas_por_puesto.md). Ningun paso los lee.
"""
import json
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

from euro2024 import metricas
from euro2024.configuracion import (
    COMPETICION,
    MUESTRA,
    MUESTRA_AMPLIA,
    PERIODOS_DE_JUEGO,
    STATSBOMB,
    TEMPORADA,
)
from euro2024.datos import descarga, lectura, manifiesto

CARPETA = MUESTRA
LOTE = 60                  # partidos por fichero
PROCESOS = 6
TABLAS = ("eventos", "alineaciones")
PARTIDOS = "partidos.parquet"
TABLA_COMPLETA = "jugador_partido.parquet"
PORTEROS = ("porteros_partido.parquet", "porteros_altos.parquet", "modelo_paradas.json")
# Columnas de los eventos que un lote puede no tener sin que cambie nada de lo que se calcula
# con la muestra: solo las trae el torneo. El motivo del cambio se lee y hoy no entra en
# ningun calculo.
SOLO_DEL_TORNEO = ("cambio_motivo",)
# Marcas que los lotes, hechos antes de que se leyeran, tampoco traen. Sin ellas, en la
# muestra todo bloqueo cuenta como defensivo y toda falta recibida como recibida atacando
# (`metricas.MARCAS_OPCIONALES`). Con la muestra no se calcula nada con las faltas recibidas;
# los bloqueos solo entran en la comprobacion del ajuste por posesion, y los ofensivos son
# muy pocos: 25 de 2.002 en la Eurocopa 2024.
SIN_MARCA_EN_LOS_LOTES = metricas.MARCAS_OPCIONALES


class ErrorMuestra(RuntimeError):
    """La muestra amplia falta, esta incompleta o no sirve para lo que se le pide."""


def compactar(eventos):
    """Quita lo que mas ocupa y no se usa: el identificador solo se conserva en los tiros
    (para enlazarlos con el pase que los asiste y con la accion del portero) y los eventos
    relacionados solo en las acciones de portero."""
    e = eventos.copy()
    e["id"] = e["id"].where(e["tipo"].eq("Shot"))
    de_portero = e["tipo"].eq("Goal Keeper").to_numpy()
    e["relacionados"] = [r if (p and isinstance(r, list)) else None
                         for r, p in zip(e["relacionados"], de_portero)]
    return e


def _raiz(partido_id, temporal):
    """Carpeta de la que leer el partido: la de datos si ya esta descargado; si no, se trae
    a la carpeta temporal."""
    relativas = [f"events/{partido_id}.json", f"lineups/{partido_id}.json"]
    if all((STATSBOMB / r).exists() for r in relativas):
        return STATSBOMB
    for relativa in relativas:
        descarga.descargar(relativa, carpeta=temporal)
    return temporal


def procesar_partido(partido_id):
    """Las dos tablas de un partido."""
    with tempfile.TemporaryDirectory() as temporal:
        raiz = _raiz(partido_id, Path(temporal))
        eventos = lectura.eventos_partido(partido_id, raiz)
        eventos = eventos[eventos["periodo"].isin(PERIODOS_DE_JUEGO)]
        alineaciones = lectura.aplanar_alineaciones(
            lectura.leer_json(f"lineups/{partido_id}.json", raiz), partido_id)
    return compactar(eventos), alineaciones


# el codigo del que dependen los lotes: si cambia, los lotes son de otra version
CODIGO_DE_LOS_LOTES = (lectura, compactar, _raiz, procesar_partido)


def tabla_partidos(competicion, temporada, carpeta=CARPETA, statsbomb=STATSBOMB):
    """Partidos de una competicion con su resultado: de `partidos.parquet` si ya esta y, si
    no, de la lista de partidos de los datos (que se descarga si falta)."""
    guardados = Path(carpeta) / PARTIDOS
    if guardados.exists():
        todos = pd.read_parquet(guardados)
        suyos = todos[(todos["competicion"] == competicion) & (todos["temporada"] == temporada)]
        if len(suyos):
            return suyos.reset_index(drop=True)
    ruta = descarga.descargar(f"matches/{competicion}/{temporada}.json", statsbomb)
    lista = json.loads(ruta.read_text(encoding="utf-8"))
    return pd.DataFrame([{
        "partido_id": p["match_id"], "competicion": competicion, "temporada": temporada,
        "fecha": p["match_date"],
        "local": p["home_team"]["home_team_name"], "local_id": p["home_team"]["home_team_id"],
        "visitante": p["away_team"]["away_team_name"],
        "visitante_id": p["away_team"]["away_team_id"],
        "goles_local": p["home_score"], "goles_visitante": p["away_score"],
    } for p in lista]).sort_values("partido_id").reset_index(drop=True)


# --- lotes -------------------------------------------------------------------------------

def nombre_de_lote(competicion, temporada, numero):
    return f"{competicion}_{temporada}_{numero:02d}"


def ficheros_de_lote(nombre):
    return [f"{tabla}_{nombre}.parquet" for tabla in TABLAS]


def _clave(nombre):
    return f"lote {nombre}"


def huella_de_los_lotes():
    """Huella del codigo con el que se hace hoy un lote."""
    return manifiesto.huella(CODIGO_DE_LOS_LOTES)


def registrar_lote(nombre, carpeta=CARPETA, nota=None):
    """Anota un lote en el manifiesto con la huella del codigo actual y sus columnas."""
    carpeta = Path(carpeta)
    columnas = pq.read_schema(carpeta / f"eventos_{nombre}.parquet").names
    extra = {"columnas": columnas,
             "faltan": [c for c in lectura.columnas_de_eventos() if c not in columnas]}
    if nota:
        extra["nota"] = nota
    manifiesto.registrar(carpeta, _clave(nombre), huella_de_los_lotes(),
                         ficheros_de_lote(nombre), **extra)


def lote_hecho(nombre, carpeta=CARPETA):
    """El lote esta anotado en el manifiesto y sus ficheros estan en disco."""
    registro = manifiesto.entrada(carpeta, _clave(nombre))
    return registro is not None and all((Path(carpeta) / f).exists() for f in registro["ficheros"])


def _escribir(partes, nombre, carpeta):
    for tabla, tablas in zip(TABLAS, zip(*partes)):
        destino = Path(carpeta) / f"{tabla}_{nombre}.parquet"
        temporal = destino.with_suffix(".parcial")
        pd.concat(tablas, ignore_index=True).to_parquet(temporal, index=False)
        temporal.replace(destino)


def procesar_competicion(competicion, temporada, grupo, avisar=print, carpeta=CARPETA,
                         rehacer=False):
    """Escribe y anota los lotes de una competicion, salvo los que ya estan hechos."""
    partidos = tabla_partidos(competicion, temporada, carpeta)
    lotes = [partidos.iloc[i:i + LOTE] for i in range(0, len(partidos), LOTE)]
    for numero, lote in enumerate(lotes):
        nombre = nombre_de_lote(competicion, temporada, numero)
        if lote_hecho(nombre, carpeta) and not rehacer:
            continue
        _escribir(list(grupo.map(procesar_partido, lote["partido_id"])), nombre, carpeta)
        registrar_lote(nombre, carpeta)
    if avisar:
        avisar(f"  {competicion}/{temporada}: {len(partidos)} partidos")
    return partidos


def construir(competiciones=None, avisar=print, carpeta=CARPETA, rehacer=False):
    """Procesa todas las competiciones de la muestra, la Eurocopa 2024 incluida, y deja
    en `partidos.parquet` la lista de partidos con su resultado. Necesita la red para los
    partidos que no esten en data/raw."""
    competiciones = competiciones or [(COMPETICION, TEMPORADA)] + MUESTRA_AMPLIA
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=PROCESOS) as grupo:
        partidos = [procesar_competicion(c, t, grupo, avisar, carpeta, rehacer)
                    for c, t in competiciones]
    todos = pd.concat(partidos, ignore_index=True)
    todos.to_parquet(carpeta / PARTIDOS, index=False)
    return todos


def adoptar_lotes(carpeta=CARPETA, avisar=print):
    """Anota como hechos con el codigo actual los lotes que hay en disco sin anotar, sin
    rehacerlos (sus originales pueden no estar ya en data/raw). Quedan con sus columnas,
    las que les falten y una nota de que se adoptaron."""
    carpeta = Path(carpeta)
    nombres = sorted(f.name[len("eventos_"):-len(".parquet")]
                     for f in carpeta.glob("eventos_*.parquet"))
    adoptados = [n for n in nombres if not lote_hecho(n, carpeta)]
    for nombre in adoptados:
        registrar_lote(nombre, carpeta, nota="adoptado: hecho con una version anterior del "
                       "codigo y anotado sin rehacerlo")
    if avisar:
        avisar(f"Muestra: {len(adoptados)} lotes adoptados de {len(nombres)}.")
    return adoptados


def comprobar(carpeta=CARPETA, avisar=print):
    """Que la muestra sirve para lo que se calcula con ella: estan todos los lotes de
    `partidos.parquet`, anotados y sin cambios, y tienen las columnas que se usan. Un lote al
    que le falta una columna que la muestra no usa (`SOLO_DEL_TORNEO`), o hecho con otra
    version del codigo, se usa con un aviso: no se puede rehacer sin los originales. Si
    falta una columna que se usa, falla."""
    carpeta = Path(carpeta)
    if not (carpeta / PARTIDOS).exists():
        raise ErrorMuestra(f"falta la muestra amplia en {carpeta}: python main.py --paso muestra")
    partidos = pd.read_parquet(carpeta / PARTIDOS)
    por_competicion = partidos.groupby(["competicion", "temporada"]).size()
    nombres = [nombre_de_lote(c, t, n) for (c, t), cuantos in por_competicion.items()
               for n in range(-(-cuantos // LOTE))]
    registros = manifiesto.leer(carpeta)
    sin_anotar = [n for n in nombres if _clave(n) not in registros]
    if sin_anotar:
        raise ErrorMuestra(
            f"lotes sin anotar en el manifiesto de {carpeta}: {', '.join(sin_anotar)}. Si se "
            "hicieron antes de que existiera el manifiesto: python main.py --adoptar-muestra; "
            "si no, python main.py --paso muestra")
    cambiados = [n for n in nombres if not manifiesto.intactos(carpeta, registros[_clave(n)])]
    if cambiados:
        raise ErrorMuestra(f"lotes que faltan o han cambiado desde que se anotaron: "
                           f"{', '.join(cambiados)}. Rehagalos: python main.py --paso muestra "
                           "--rehacer")
    esperadas = lectura.columnas_de_eventos()
    faltan = {c for n in nombres for c in esperadas if c not in registros[_clave(n)]["columnas"]}
    necesarias = sorted(faltan - set(SOLO_DEL_TORNEO) - set(SIN_MARCA_EN_LOS_LOTES))
    if necesarias:
        raise ErrorMuestra(
            f"a los lotes de la muestra les faltan columnas que se usan: {', '.join(necesarias)}. "
            "Hay que rehacerlos con los originales (python main.py --paso muestra --rehacer, "
            "que descarga los que falten) o, si la muestra no las usa, declararlas en "
            "muestra.SOLO_DEL_TORNEO")
    if faltan and avisar:
        avisar(f"Aviso: a los lotes de la muestra les falta {', '.join(sorted(faltan))}: solo "
               "se usa en el torneo o, si es una marca, se toma como no puesta.")
    otra_version = [n for n in nombres if registros[_clave(n)]["huella"] != huella_de_los_lotes()]
    if otra_version and avisar:
        avisar(f"Aviso: {len(otra_version)} lotes de la muestra se hicieron con otra version "
               "del codigo de lectura; se usan porque tienen las columnas necesarias.")
    return nombres


def huella_de_la_muestra(carpeta=CARPETA):
    """Huella del contenido de la muestra: los ficheros anotados de cada lote y la lista
    de partidos. Cambia si se rehace un lote."""
    carpeta = Path(carpeta)
    registros = manifiesto.leer(carpeta)
    lotes = {clave: registro["ficheros"] for clave, registro in registros.items()
             if clave.startswith("lote ")}
    partidos = carpeta / PARTIDOS
    return manifiesto.huella([], extra={
        "lotes": lotes,
        "partidos": manifiesto.sha256_fichero(partidos) if partidos.exists() else None})


# --- lectura -----------------------------------------------------------------------------

def leer(tabla, competicion=None, temporada=None, columnas=None, carpeta=CARPETA):
    """Lee una de las tablas de la muestra, entera o de una sola competicion."""
    patron = f"{tabla}_{competicion}_{temporada}_*.parquet" if competicion else f"{tabla}_*.parquet"
    ficheros = sorted(Path(carpeta).glob(patron))
    return pd.concat([pd.read_parquet(f, columns=columnas) for f in ficheros],
                     ignore_index=True)


def estadisticas_de_la_muestra(carpeta=CARPETA, avisar=print):
    """Estadisticas de cada jugador en cada partido y cada puesto de toda la muestra, con su
    competicion, y las entradas del modelo de paradas (tiros, pases de portero y balones
    altos), sin escribir nada. Las columnas de portero quedan como salen de los eventos: las
    pone `porteros.sustituir` con el modelo."""
    from euro2024 import jugadores, porteros
    carpeta = Path(carpeta)
    partidos = pd.read_parquet(carpeta / PARTIDOS)
    partes, de_porteros = [], []
    for (competicion, temporada), _ in partidos.groupby(["competicion", "temporada"]):
        alineaciones = leer("alineaciones", competicion, temporada, carpeta=carpeta)
        for fichero in sorted(carpeta.glob(f"eventos_{competicion}_{temporada}_*.parquet")):
            eventos = pd.read_parquet(fichero)
            del_lote = alineaciones[alineaciones["partido_id"].isin(eventos["partido_id"])]
            tabla = jugadores.partido_jugador(eventos, del_lote)
            tabla["competicion"], tabla["temporada"] = competicion, temporada
            partes.append(tabla)
            de_porteros.append(porteros.extraer(eventos, competicion, temporada))
        if avisar:
            avisar(f"  estadisticas de {competicion}/{temporada}")
    entradas = tuple(pd.concat(tablas, ignore_index=True) for tablas in zip(*de_porteros))
    return pd.concat(partes, ignore_index=True), entradas


def jugador_partido(carpeta=CARPETA):
    """Estadisticas de cada jugador en cada partido y cada puesto de toda la muestra, con
    su competicion y las paradas del modelo, tal como las deja el paso `porteros`."""
    ruta = Path(carpeta) / TABLA_COMPLETA
    if not ruta.exists():
        raise ErrorMuestra(f"falta {ruta}: python main.py --paso porteros")
    return pd.read_parquet(ruta)


def de_porteros(carpeta=CARPETA):
    """Las tablas de porteros de toda la muestra, tal como las espera
    `jugadores.tabla_jugadores`, y la calidad del modelo de paradas."""
    carpeta = Path(carpeta)
    return ((pd.read_parquet(carpeta / PORTEROS[0]), pd.read_parquet(carpeta / PORTEROS[1])),
            json.loads((carpeta / PORTEROS[2]).read_text(encoding="utf-8")))


def borrar_originales(conservar=((COMPETICION, TEMPORADA),), avisar=print, carpeta=CARPETA,
                      statsbomb=STATSBOMB):
    """Borra de data/raw los eventos y alineaciones originales de los partidos de la muestra
    cuyo lote esta hecho. Los de la Eurocopa 2024 se conservan: son los datos del torneo.
    Solo se ejecuta si se pide (`python main.py --liberar-espacio`): despues, rehacer un lote
    obliga a descargar otra vez sus partidos."""
    carpeta = Path(carpeta)
    partidos = pd.read_parquet(carpeta / PARTIDOS)
    partidos["lote"] = [nombre_de_lote(c, t, i // LOTE) for c, t, i in zip(
        partidos["competicion"], partidos["temporada"],
        partidos.groupby(["competicion", "temporada"]).cumcount())]
    hechos = {n for n in partidos["lote"].unique() if lote_hecho(n, carpeta)}
    fuera = partidos[~partidos[["competicion", "temporada"]].apply(tuple, axis=1)
                     .isin(list(conservar)) & partidos["lote"].isin(hechos)]
    borrados = 0
    for partido_id in fuera["partido_id"]:
        for subcarpeta in ("events", "lineups"):
            ruta = Path(statsbomb) / subcarpeta / f"{partido_id}.json"
            if ruta.exists():
                ruta.unlink()
                borrados += 1
    if avisar:
        avisar(f"  {borrados} ficheros originales borrados")
    return borrados
