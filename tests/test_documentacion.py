"""La documentacion que se publica con las tablas: el diccionario de datos y el README."""
import re

import pandas as pd

from euro2024 import cifras
from euro2024.configuracion import RAIZ, SALIDAS

DICCIONARIO = RAIZ / "docs" / "diccionario_de_datos.md"
PLANTILLA = RAIZ / "docs" / "README.plantilla.md"


def _estadistica(columna):
    """Nombre de la estadistica de una columna de jugadores.csv, sin los sufijos que el
    diccionario explica una sola vez."""
    columna = columna.removesuffix("_90")
    for sufijo in ("_ajp", "_aj"):
        columna = columna.removesuffix(sufijo)
    return columna


def test_el_diccionario_explica_todas_las_columnas_de_todas_las_salidas():
    texto = DICCIONARIO.read_text(encoding="utf-8")
    nombradas = set(re.findall(r"`([^`]+)`", texto))
    salidas = sorted(SALIDAS.glob("*.csv"))
    assert salidas, "no hay salidas publicadas en outputs/"
    sin_explicar = {}
    for ruta in salidas:
        assert ruta.name in nombradas, f"el diccionario no habla de {ruta.name}"
        columnas = pd.read_csv(ruta, nrows=0).columns
        faltan = [c for c in columnas if c not in nombradas and _estadistica(c) not in nombradas]
        if faltan:
            sin_explicar[ruta.name] = faltan
    assert not sin_explicar, f"columnas sin explicar en el diccionario: {sin_explicar}"


def test_la_plantilla_del_readme_solo_pide_cifras_que_se_calculan():
    plantilla = PLANTILLA.read_text(encoding="utf-8")
    pedidas = set(cifras.MARCA.findall(plantilla))
    calculadas = set(pd.read_csv(SALIDAS / "cifras_readme.csv")["clave"])
    assert pedidas and pedidas <= calculadas, sorted(pedidas - calculadas)
    # y no queda ninguna marca sin rellenar en el README publicado
    assert not cifras.MARCA.search((RAIZ / "README.md").read_text(encoding="utf-8"))


def test_rellenar_la_plantilla():
    assert cifras.rellenar("Hay {{a}} y {{b}}; otra vez {{a}}.", {"a": "1", "b": "dos"}) == (
        "Hay 1 y dos; otra vez 1.")
    try:
        cifras.rellenar("Falta {{c}}.", {"a": "1"})
    except KeyError as error:
        assert "c" in str(error)
    else:
        raise AssertionError("una marca sin cifra tiene que ser un error")
    assert [cifras.ordinal(n) for n in (1, 2, 3, 4, 11, 12, 13, 21, 22, 43)] == [
        "1st", "2nd", "3rd", "4th", "11th", "12th", "13th", "21st", "22nd", "43rd"]
    assert cifras.n(15027) == "15,027" and cifras.n(0.4267, 3) == "0.427"
    assert cifras.por_ciento(0.166) == "17%" and cifras.millones(14e6) == "14"
