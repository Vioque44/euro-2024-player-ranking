"""Tablas de Transfermarkt: descarga, huella y lectura.

Salen de `dcaribou/transfermarkt-datasets`, que publica tablas extraidas de Transfermarkt.
Sus actualizaciones estan en pausa desde julio de 2026: la ultima valoracion es del 12 de
junio de 2026. La fuente no tiene versiones, asi que la fecha de descarga y el sha256 de
cada tabla que se usa estan registrados en `data/referencia/transfermarkt.csv`, y al leerla
se comprueba que el fichero en disco es el registrado: si no lo es, la lectura falla en vez
de dar otro resultado.

Se usan `players`, `player_valuations` y `games`. En la carpeta queda tambien
`transfers.csv.gz`, que no lee ningun calculo: el proyecto no usa importes de traspaso.
"""
import gzip
import io
from pathlib import Path

import pandas as pd

from euro2024.configuracion import REFERENCIA, TRANSFERMARKT
from euro2024.datos import manifiesto
from euro2024.datos.descarga import guardar, pedir

URL = "https://pub-e682421888d945d684bcae8890b0ec20.r2.dev/data"
CARPETA = TRANSFERMARKT
REGISTRO = REFERENCIA / "transfermarkt.csv"
# columnas que el proyecto lee de cada tabla: una descarga sin ellas no se acepta
COLUMNAS = {
    "players": ["player_id", "name", "country_of_citizenship", "date_of_birth", "position",
                "sub_position", "last_season", "international_caps"],
    "player_valuations": ["player_id", "date", "market_value_in_eur", "current_club_name",
                          "current_club_id", "player_club_domestic_competition_id"],
    "games": ["season", "competition_type", "competition_id", "home_club_id"],
}
TABLAS = tuple(COLUMNAS)


class ErrorTransfermarkt(RuntimeError):
    """Una tabla de Transfermarkt falta, esta incompleta o no es la registrada."""


def fichero(tabla):
    return f"{tabla}.csv.gz"


def validar(contenido, tabla):
    """Lanza ValueError si `contenido` no es un CSV comprimido completo con las columnas
    que se usan de la tabla."""
    try:
        datos = gzip.decompress(contenido)
    except (OSError, EOFError) as error:          # truncado o no comprimido
        raise ValueError(f"{fichero(tabla)} no es un gzip completo: {error}") from error
    cabecera = pd.read_csv(io.BytesIO(datos), nrows=0).columns
    faltan = [c for c in COLUMNAS.get(tabla, []) if c not in cabecera]
    if faltan:
        raise ValueError(f"a {fichero(tabla)} le faltan columnas: {', '.join(faltan)}")


def descargar(tabla, carpeta=CARPETA, url_base=URL):
    """Ruta local de una tabla, descargandola si falta. La descarga se valida y se escribe
    de una vez: un fichero truncado no queda en disco."""
    ruta = Path(carpeta) / fichero(tabla)
    if ruta.exists() and ruta.stat().st_size > 0:
        return ruta
    contenido = pedir(f"{url_base}/{fichero(tabla)}",
                      validar=lambda bytes_: validar(bytes_, tabla))
    return guardar(ruta, contenido)


def comprobar(tabla, carpeta=CARPETA, registro=REGISTRO):
    """Falla con un error claro si el fichero en disco no es el registrado."""
    if not Path(registro).exists():
        raise ErrorTransfermarkt(f"falta el registro de Transfermarkt {registro}")
    problemas = manifiesto.comprobar_ficheros(carpeta, registro, solo=[fichero(tabla)])
    if problemas:
        raise ErrorTransfermarkt(
            f"{'; '.join(problemas)}. Las salidas de mercado se hicieron con los ficheros "
            "registrados. Si el nuevo es el bueno, registrelo con "
            "`transfermarkt.registrar()` y regenere las salidas de mercado e "
            "infravalorados.")


def leer(tabla, carpeta=CARPETA, registro=REGISTRO, **opciones):
    """Una tabla como DataFrame, descargandola si falta y comprobando que es la registrada."""
    ruta = descargar(tabla, carpeta)
    comprobar(tabla, carpeta, registro)
    return pd.read_csv(ruta, **opciones)


def registrar(carpeta=CARPETA, registro=REGISTRO, tablas=TABLAS):
    """Registra la fecha, el tamano y el sha256 de las tablas que hay en disco."""
    manifiesto.registrar_ficheros(carpeta, [fichero(t) for t in tablas], registro)
