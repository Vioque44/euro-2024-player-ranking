"""Reproducibilidad: con los datos en disco, el codigo actual rehace byte a byte las salidas
publicadas en outputs/, y dos ejecuciones dan lo mismo.

Se ejecutan los pasos de main.py desde `datos` hasta `web`, con sus tablas
intermedias y sus salidas en una carpeta temporal. Los eventos y las alineaciones son los de
las demas pruebas, leidos de los JSON; la muestra amplia y las tablas de porteros, las de
data/intermedio/muestra, que tienen que estar vigentes. Si una salida no coincide, el codigo
ha cambiado sin regenerarla: hay que ejecutar el paso que la produce. Nada de esto descarga:
la red esta bloqueada para toda la suite (`conftest.sin_red`).
"""
import pytest
import requests

import main
from euro2024 import muestra
from euro2024.configuracion import SALIDAS
from euro2024.datos import descarga
from tests.conftest import TABLAS_DE_MERCADO, requiere

pytestmark = [pytest.mark.datos, pytest.mark.invariante]

# salida publicada -> paso de main.py que la produce
PRODUCTOR = {
    "partidos.csv": "datos",
    "jugadores.csv": "jugadores",
    "modelo_paradas.csv": "indice", "ajuste_posesion.csv": "indice", "pesos.csv": "indice",
    "ranking.csv": "indice", "detalle.csv": "indice", "notas_partido.csv": "indice",
    "otros_puestos.csv": "indice", "margen_por_puesto.csv": "indice",
    "fuera_del_ranking.csv": "indice",
    "onces.csv": "onces", "onces_resumen.csv": "onces",
    "mercado.csv": "mercado",
    "infravalorados.csv": "infravalorados", "valor_esperado.csv": "infravalorados",
    "infravalorados_seguimiento.csv": "infravalorados",
    "infravalorados_segun_ligas.csv": "infravalorados",
    "cifras_readme.csv": "cifras",
}
DESPUES_DE_DATOS = ["jugadores", "indice", "onces", "mercado", "infravalorados", "cifras",
                    "web"]


def _callar(*_, **__):
    pass


@pytest.fixture(scope="module")
def muestra_vigente():
    """La muestra amplia y las tablas de porteros de data/intermedio/muestra, que la prueba
    lee pero no rehace."""
    with pytest.raises(AssertionError):           # la red esta bloqueada
        requests.get("https://example.org", timeout=1)
    requiere(muestra.CARPETA / muestra.PARTIDOS, *TABLAS_DE_MERCADO,
             como="python main.py --paso muestra / --paso mercado")
    muestra.comprobar(avisar=None)
    assert main.vigente("porteros", main.Rutas()), (
        "las tablas de porteros no son del codigo actual: python main.py --paso porteros")


def _recalcular(carpeta, eventos, alineaciones):
    """Los pasos de main.py, de `datos` a `web`, en `carpeta`."""
    rutas = main.Rutas(intermedio=carpeta / "intermedio", salidas=carpeta / "salidas",
                       leeme=carpeta / "README.md", web=carpeta / "web")
    main.guardar_datos(rutas, eventos, alineaciones, descarga.partidos())
    for paso in DESPUES_DE_DATOS:
        main.PASOS[paso](rutas, avisar=_callar)
    return rutas


@pytest.fixture(scope="module")
def recalculadas(muestra_vigente, eventos, alineaciones, tmp_path_factory):
    return _recalcular(tmp_path_factory.mktemp("reproducibilidad"), eventos, alineaciones)


def test_estan_todas_las_salidas_publicadas():
    assert sorted(p.name for p in SALIDAS.glob("*.csv")) == sorted(PRODUCTOR)


@pytest.mark.parametrize("nombre", sorted(PRODUCTOR))
def test_la_salida_publicada_se_reproduce_byte_a_byte(recalculadas, nombre):
    nueva, publicada = recalculadas.salidas / nombre, SALIDAS / nombre
    assert nueva.read_bytes() == publicada.read_bytes(), (
        f"outputs/{nombre} no coincide con lo que calcula el codigo actual: "
        f"ejecute `python main.py --paso {PRODUCTOR[nombre]}`")


def test_los_pasos_dejan_sus_tablas_vigentes(recalculadas):
    for paso in ("datos", "jugadores", "indice", "mercado"):
        assert main.vigente(paso, recalculadas), paso


def test_main_con_las_rutas_redirigidas(recalculadas, tmp_path):
    """`main.py --paso indice` con otra carpeta de salidas y la intermedia de la prueba:
    reutiliza las tablas vigentes y publica lo mismo que hay en outputs/."""
    salidas = tmp_path / "salidas"
    assert main.main(["--paso", "indice", "--salidas", str(salidas),
                      "--intermedio", str(recalculadas.intermedio)]) == 0
    publicadas = sorted(n for n, paso in PRODUCTOR.items() if paso == "indice")
    assert sorted(p.name for p in salidas.glob("*.csv")) == publicadas
    for nombre in publicadas:
        assert (salidas / nombre).read_bytes() == (SALIDAS / nombre).read_bytes(), nombre


def test_dos_ejecuciones_dan_lo_mismo(recalculadas, eventos, alineaciones, tmp_path):
    otra = _recalcular(tmp_path, eventos, alineaciones)
    distintas = [n for n in PRODUCTOR
                 if (otra.salidas / n).read_bytes() != (recalculadas.salidas / n).read_bytes()]
    assert not distintas, f"dos ejecuciones dan salidas distintas: {distintas}"


def test_el_readme_sale_de_la_plantilla_y_de_las_cifras(recalculadas):
    """El README publicado es el que rehace el paso `cifras`: ninguna cifra escrita a mano."""
    assert recalculadas.leeme.read_bytes() == main.Rutas().leeme.read_bytes(), (
        "README.md no coincide con docs/README.plantilla.md y las cifras actuales: ejecute "
        "`python main.py --paso cifras` (el README no se edita a mano: se edita la plantilla)")


@pytest.mark.parametrize("relativa", ["index.html", "datos/datos.js"])
def test_la_web_sale_de_las_tablas_y_de_su_plantilla(recalculadas, relativa):
    """La pagina publicada y sus datos son los que rehace el paso `web`."""
    assert (recalculadas.web / relativa).read_bytes() == (main.Rutas().web / relativa).read_bytes(), (
        f"web/{relativa} no coincide con lo que calcula el codigo actual: ejecute "
        "`python main.py --paso web` (la pagina no se edita a mano: se edita web/plantilla.html)")
