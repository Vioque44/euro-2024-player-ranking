"""Descarga de StatsBomb Open Data a data/raw/statsbomb.

Los ficheros se guardan con la misma estructura que la carpeta data/ del repositorio
(matches/, events/, lineups/), de modo que cualquier herramienta que sepa leer una copia
local de los datos abiertos puede usar esta carpeta. Solo se descarga lo que falta; los
datos no se suben al repositorio porque su licencia no permite redistribuirlos.

`pedir` y `guardar` son tambien los de la otra fuente, Transfermarkt
(`datos/transfermarkt.py`): reintentos, validacion del contenido y escritura atomica.
"""
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

from euro2024.configuracion import (
    COMPETICION,
    MUESTRA_AMPLIA,
    REFERENCIA,
    STATSBOMB,
    TEMPORADA,
    URL_DATOS,
)
from euro2024.datos import manifiesto

REINTENTOS = 4
HILOS = 8
# sha256 de los ficheros de StatsBomb con los que se hicieron las salidas
REGISTRO = REFERENCIA / "manifiesto_statsbomb.csv"


class ErrorDescarga(RuntimeError):
    """No se pudo obtener un fichero de datos tras varios intentos."""


def pedir(url, validar=None, opcional=False):
    """Contenido de una URL, con varios intentos. `validar` recibe los bytes y lanza
    ValueError si no sirven (un fichero truncado, por ejemplo). Con `opcional`, un 404
    devuelve None en vez de fallar."""
    ultimo_error = None
    for intento in range(REINTENTOS):
        try:
            respuesta = requests.get(url, timeout=120)
            if respuesta.status_code == 404 and opcional:
                return None
            respuesta.raise_for_status()
            if validar is not None:
                validar(respuesta.content)
            return respuesta.content
        except (requests.RequestException, ValueError) as error:
            ultimo_error = error
            time.sleep(2 * (intento + 1))
    raise ErrorDescarga(f"No se pudo descargar {url}: {ultimo_error}")


def guardar(destino, contenido):
    """Escribe el fichero de una vez: primero en `.parcial` y despues lo renombra, para que
    una escritura a medias no quede en disco con el nombre bueno."""
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = destino.with_suffix(".parcial")
    temporal.write_bytes(contenido)
    temporal.replace(destino)
    return destino


def descargar(relativa, carpeta=STATSBOMB, url_base=URL_DATOS, opcional=False):
    """Devuelve la ruta local de `relativa` (por ejemplo "events/3943043.json"),
    descargandola si no esta. Con `opcional`, un 404 devuelve None en vez de fallar."""
    destino = Path(carpeta) / relativa
    if destino.exists() and destino.stat().st_size > 0:
        return destino
    # un fichero truncado no debe quedar en disco
    contenido = pedir(f"{url_base}/{relativa}", validar=json.loads, opcional=opcional)
    return None if contenido is None else guardar(destino, contenido)


def traer(relativa, carpeta=STATSBOMB, url_base=URL_DATOS):
    """Contenido de un fichero de datos, ya interpretado, sin guardarlo: si esta en disco
    se lee de ahi y, si no, se pide y se queda solo en memoria. Es lo que usa la muestra
    amplia, de la que solo se conservan las tablas ya procesadas."""
    local = Path(carpeta) / relativa
    if local.exists() and local.stat().st_size > 0:
        return json.loads(local.read_text(encoding="utf-8"))
    return json.loads(pedir(f"{url_base}/{relativa}", validar=json.loads))


def partidos(competicion=COMPETICION, temporada=TEMPORADA, carpeta=STATSBOMB):
    """Lista de partidos de una competicion y temporada, tal como viene en los datos."""
    ruta = descargar(f"matches/{competicion}/{temporada}.json", carpeta)
    return json.loads(ruta.read_text(encoding="utf-8"))


def asegurar_torneo(competicion=COMPETICION, temporada=TEMPORADA, con_360=False,
                    carpeta=STATSBOMB, avisar=print):
    """Deja en disco los eventos y las alineaciones de todos los partidos de la
    competicion. Devuelve los identificadores de partido. Los fotogramas 360 no los usa
    ningun calculo y solo se descargan si se piden (`con_360`)."""
    ids = sorted(p["match_id"] for p in partidos(competicion, temporada, carpeta))
    tareas = [(f"events/{i}.json", False) for i in ids]
    tareas += [(f"lineups/{i}.json", False) for i in ids]
    if con_360:
        tareas += [(f"three-sixty/{i}.json", True) for i in ids]
    pendientes = [t for t in tareas if not (Path(carpeta) / t[0]).exists()]
    if pendientes and avisar:
        avisar(f"Descargando {len(pendientes)} ficheros de {competicion}/{temporada}...")
    with ThreadPoolExecutor(max_workers=HILOS) as grupo:
        list(grupo.map(lambda t: descargar(t[0], carpeta, opcional=t[1]), pendientes))
    return ids


def usados(carpeta=STATSBOMB):
    """Ficheros de StatsBomb que lee el proyecto: la lista de partidos de cada competicion
    (la de la muestra amplia sale de ahi) y los eventos y alineaciones del torneo. Los de
    las demas competiciones solo pasan por los lotes de la muestra."""
    ids = sorted(p["match_id"] for p in partidos(carpeta=carpeta))
    return ([f"matches/{c}/{t}.json" for c, t in [(COMPETICION, TEMPORADA)] + MUESTRA_AMPLIA]
            + [f"events/{i}.json" for i in ids] + [f"lineups/{i}.json" for i in ids])


def registrar(carpeta=STATSBOMB, registro=REGISTRO):
    """Registra la fecha, el tamano y el sha256 de los ficheros que usa el proyecto."""
    manifiesto.registrar_ficheros(carpeta, usados(carpeta), registro)
