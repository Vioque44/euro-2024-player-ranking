"""Huellas de los datos de entrada y de las tablas intermedias.

- Datos descargados: el sha256, el tamano y la fecha de cada fichero se registran en un CSV
  de data/referencia (`registrar_ficheros`) y se comparan con lo que hay en disco
  (`comprobar_ficheros`). Asi se sabe si un resultado se hizo con los mismos datos.
- Tablas intermedias: cada paso de main.py que deja tablas para otros las anota en el
  manifiesto de su carpeta (`manifiesto.json`) con una huella: el sha256 del codigo que las
  produce, de la version de los datos (`COMMIT_DATOS`), de las columnas que se leen de los
  eventos (`lectura.COLUMNAS`) y de las huellas de sus entradas. Una tabla esta vigente si
  su huella es la del codigo actual y sus ficheros son los que se anotaron.
"""
import csv
import hashlib
import inspect
import json
from datetime import datetime
from pathlib import Path

from euro2024.configuracion import COMMIT_DATOS, RAIZ
from euro2024.datos import lectura

NOMBRE = "manifiesto.json"
COLUMNAS_REGISTRO = ["fichero", "fecha", "bytes", "sha256"]


def sha256_fichero(ruta):
    suma = hashlib.sha256()
    with open(ruta, "rb") as fichero:
        for bloque in iter(lambda: fichero.read(1 << 20), b""):
            suma.update(bloque)
    return suma.hexdigest()


def _fecha(ruta):
    return datetime.fromtimestamp(Path(ruta).stat().st_mtime).isoformat(timespec="seconds")


# --- codigo --------------------------------------------------------------------------------

def _nombre(fuente):
    """Nombre estable de un modulo, una funcion o un fichero, se ejecute como se ejecute
    (`main.py` es `__main__` desde la linea de ordenes y `main` en las pruebas)."""
    if isinstance(fuente, (str, Path)):
        ruta = Path(fuente)
    elif inspect.ismodule(fuente):
        ruta = Path(fuente.__file__)
    else:
        return f"{Path(inspect.getsourcefile(fuente)).name}:{fuente.__qualname__}"
    ruta = ruta.resolve()
    return ruta.relative_to(RAIZ).as_posix() if ruta.is_relative_to(RAIZ) else ruta.name


def _texto(fuente):
    """Texto de un modulo, una funcion o un fichero, con fin de linea LF."""
    if isinstance(fuente, (str, Path)):
        texto = Path(fuente).read_text(encoding="utf-8")
    elif inspect.ismodule(fuente):
        texto = Path(fuente.__file__).read_text(encoding="utf-8")
    else:
        texto = inspect.getsource(fuente)
    return texto.replace("\r\n", "\n")


def huella(fuentes, entradas=None, extra=None):
    """sha256 del codigo de `fuentes` (modulos, funciones o rutas de fichero), de
    `COMMIT_DATOS`, de `lectura.COLUMNAS`, de las huellas de las entradas ({nombre: huella})
    y de `extra` (cualquier dato que se pueda pasar a JSON)."""
    partes = {
        "codigo": {_nombre(f): hashlib.sha256(_texto(f).encode("utf-8")).hexdigest()
                   for f in fuentes},
        "commit_datos": COMMIT_DATOS,
        "columnas": lectura.COLUMNAS,
        "entradas": entradas or {},
        "extra": extra or {},
    }
    texto = json.dumps(partes, sort_keys=True, ensure_ascii=True, default=str)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


# --- manifiesto de una carpeta -----------------------------------------------------------

def leer(carpeta):
    ruta = Path(carpeta) / NOMBRE
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}


def entrada(carpeta, clave):
    return leer(carpeta).get(clave)


def registrar(carpeta, clave, huella_, ficheros, **datos):
    """Anota en el manifiesto de `carpeta` la huella con que se hicieron `ficheros` (rutas
    dentro de la carpeta), con el sha256 de cada uno y la fecha."""
    carpeta = Path(carpeta)
    manifiesto = leer(carpeta)
    manifiesto[clave] = {
        "huella": huella_,
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "ficheros": {f: sha256_fichero(carpeta / f) for f in sorted(ficheros)},
        **datos,
    }
    temporal = carpeta / f"{NOMBRE}.parcial"
    temporal.write_text(json.dumps(manifiesto, indent=1, sort_keys=True, ensure_ascii=False)
                        + "\n", encoding="utf-8")
    temporal.replace(carpeta / NOMBRE)


def intactos(carpeta, registro):
    """Los ficheros anotados existen y son los mismos (mismo sha256)."""
    carpeta = Path(carpeta)
    return all((carpeta / f).exists() and sha256_fichero(carpeta / f) == suma
               for f, suma in registro["ficheros"].items())


def vigente(carpeta, clave, huella_):
    """La entrada esta anotada con esa huella y sus ficheros no han cambiado."""
    registro = entrada(carpeta, clave)
    return registro is not None and registro["huella"] == huella_ and intactos(carpeta, registro)


# --- registro de ficheros de datos -------------------------------------------------------

def registrar_ficheros(base, relativas, destino):
    """Escribe en `destino` (CSV) el sha256, el tamano y la fecha de cada fichero de `base`."""
    base, destino = Path(base), Path(destino)
    filas = [{"fichero": r, "fecha": _fecha(base / r), "bytes": (base / r).stat().st_size,
              "sha256": sha256_fichero(base / r)} for r in sorted(relativas)]
    destino.parent.mkdir(parents=True, exist_ok=True)
    with open(destino, "w", encoding="utf-8", newline="") as salida:
        escritor = csv.DictWriter(salida, COLUMNAS_REGISTRO, lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(filas)


def leer_registro(registro):
    with open(registro, encoding="utf-8", newline="") as entrada_:
        return {fila["fichero"]: fila for fila in csv.DictReader(entrada_)}


def comprobar_ficheros(base, registro, solo=None):
    """Problemas de los ficheros de `base` frente al registro: los que faltan en disco, los
    que no estan registrados (de `solo`) y los que han cambiado. Lista vacia si todo cuadra."""
    base = Path(base)
    anotados = leer_registro(registro)
    problemas = []
    for fichero in (solo if solo is not None else sorted(anotados)):
        ruta = base / fichero
        if fichero not in anotados:
            problemas.append(f"{fichero}: no esta en {registro}")
        elif not ruta.exists():
            problemas.append(f"{fichero}: falta en {base}")
        elif sha256_fichero(ruta) != anotados[fichero]["sha256"]:
            problemas.append(f"{fichero}: no es el registrado en {registro} (sha256 distinto)")
    return problemas
