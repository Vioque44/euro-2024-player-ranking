"""La web de resultados: el once del ranking, los datos que lee la pagina, la pagina que sale
de su plantilla y las fotografias con su procedencia.

Nada de esto necesita los datos de data/raw: la web sale de las tablas publicadas en
outputs/ y de data/referencia, que estan en el repositorio.
"""
import json
import re

import pandas as pd
import pytest

import main
from euro2024 import cifras, fotos, web
from euro2024.configuracion import GRUPOS, RAIZ, SALIDAS

WEB = RAIZ / "web"
PLANTILLA = WEB / "plantilla.html"


@pytest.fixture(scope="module")
def tablas():
    return web.leer(SALIDAS)


@pytest.fixture(scope="module")
def de_las_fotos():
    return fotos.leer()


@pytest.fixture(scope="module")
def contenido(tablas, de_las_fotos):
    valores = dict(zip(tablas["cifras_readme"]["clave"], tablas["cifras_readme"]["valor"]))
    valores.update(web.cifras_de_la_web(tablas, de_las_fotos))
    return web.datos(tablas, de_las_fotos, valores)


# --- el once del ranking -------------------------------------------------------------------

def _ranking(filas):
    return pd.DataFrame(filas, columns=["jugador_id", "nombre", "grupo", "posicion", "nota"])


def test_cada_hueco_es_del_mejor_de_su_puesto_que_jugo_en_ese_lado():
    ranking = _ranking([
        (1, "Central zurdo A", "Central", "Left Center Back", 90.0),
        (2, "Central zurdo B", "Central", "Left Center Back", 85.0),
        (3, "Central diestro", "Central", "Right Center Back", 60.0),
        (4, "Portero", "Portero", "Goalkeeper", 50.0),
        # un interior derecho vale para el hueco derecho del medio de dos: mismo puesto y lado
        (5, "Interior derecho", "Centrocampista", "Right Center Midfield", 80.0),
        (6, "Pivote derecho", "Centrocampista", "Right Defensive Midfield", 70.0),
        (7, "Pivote izquierdo", "Centrocampista", "Left Defensive Midfield", 65.0),
    ])
    once = web.once_del_ranking(ranking)
    suyo = once.set_index(["hueco", "orden"])["jugador_id"]
    # el segundo mejor central se queda fuera: jugo en el mismo lado que el primero
    assert suyo[("LCB", 1)] == 1 and suyo[("LCB", 2)] == 2 and suyo[("RCB", 1)] == 3
    assert ("RCB", 2) not in suyo.index
    assert suyo[("RCM", 1)] == 5 and suyo[("RCM", 2)] == 6 and suyo[("LCM", 1)] == 7
    candidatos = once.drop_duplicates("hueco").set_index("hueco")["candidatos"]
    assert candidatos["LCB"] == 2 and candidatos["RCM"] == 2
    # un hueco sin nadie de ese puesto y ese lado no sale: no se coloca a nadie de otro
    assert not {"CF", "LB", "LW"} & set(once["hueco"])


def test_quien_jugo_por_el_centro_vale_para_un_lado_solo_si_no_hay_hueco_central():
    ranking = _ranking([
        (1, "Pivote unico", "Centrocampista", "Center Defensive Midfield", 90.0),
        (2, "Pivote derecho", "Centrocampista", "Right Defensive Midfield", 70.0),
        (3, "Pivote izquierdo", "Centrocampista", "Left Defensive Midfield", 60.0),
        (4, "Mediapunta", "Mediapunta/Extremo", "Center Attacking Midfield", 95.0),
        (5, "Extremo zurdo", "Mediapunta/Extremo", "Left Wing", 50.0),
    ])
    once = web.once_del_ranking(ranking)
    elegido = once[once["orden"] == 1].set_index("hueco")["jugador_id"]
    # el medio de dos no tiene hueco central: el pivote unico entra, y una sola vez, en el
    # hueco en el que deja fuera al de peor nota de los dos
    assert sorted(elegido[["LCM", "RCM"]]) == [1, 2] and elegido.is_unique
    # la linea de tres si lo tiene: el mediapunta no ocupa una banda aunque tenga mas nota
    assert elegido["CAM"] == 4 and elegido["LW"] == 5 and "RW" not in elegido.index
    assert web.lado("Left Wing Back") == web.IZQUIERDA and web.lado("Goalkeeper") == web.CENTRO


def test_un_hueco_puesto_a_mano_se_ocupa_antes_y_su_jugador_no_vale_para_otro(monkeypatch):
    """D35: el jugador de `A_MANO` ocupa su hueco aunque jugase en el otro lado; si no esta
    en el ranking, el hueco sigue la regla."""
    ranking = _ranking([
        (1, "Central zurdo A", "Central", "Left Center Back", 90.0),
        (2, "Central zurdo B", "Central", "Left Center Back", 85.0),
        (3, "Central diestro", "Central", "Right Center Back", 60.0),
    ])
    monkeypatch.setattr(web, "A_MANO", {"4-2-3-1": {"RCB": (2, "motivo")}})
    once = web.once_del_ranking(ranking)
    suyo = once.set_index(["hueco", "orden"])["jugador_id"]
    assert suyo[("RCB", 1)] == 2 and suyo[("RCB", 2)] == 3 and suyo[("LCB", 1)] == 1
    assert ("LCB", 2) not in suyo.index         # ya esta en otro hueco
    assert once.loc[once["a_mano"], ["hueco", "jugador_id"]].values.tolist() == [["RCB", 2]]
    monkeypatch.setattr(web, "A_MANO", {"4-2-3-1": {"RCB": (99, "motivo")}})
    once = web.once_del_ranking(ranking)
    suyo = once.set_index(["hueco", "orden"])["jugador_id"]
    assert suyo[("RCB", 1)] == 3 and suyo[("LCB", 2)] == 2 and not once["a_mano"].any()


def test_el_empate_de_nota_se_resuelve_siempre_igual():
    ranking = _ranking([(8, "B", "Portero", "Goalkeeper", 70.0), (5, "A", "Portero", "Goalkeeper", 70.0)])
    assert web.once_del_ranking(ranking).query("orden == 1")["jugador_id"].unique().tolist() == [5]


def test_las_formaciones_tienen_once_huecos_y_un_portero():
    for formacion, huecos in web.FORMACIONES.items():
        assert len(huecos) == 11, formacion
        assert len({clave for clave, *_ in huecos}) == 11, formacion
        assert [grupo for _, _, grupo, *_ in huecos].count("Portero") == 1, formacion
        assert {grupo for _, _, grupo, *_ in huecos} == set(GRUPOS), formacion
        assert all(papel in web.SUBROLES for *_, papeles, _, _ in huecos for papel in papeles), formacion
        assert all(0 <= x <= 100 and 0 <= y <= 100 for *_, x, y in huecos), formacion


@pytest.mark.invariante
def test_solo_se_ensenan_formaciones_con_candidatos_de_sobra(tablas):
    """El criterio esta en el codigo: seis jugadores del ranking, como minimo, en cada hueco.
    Un 4-3-3 no lo cumple: su pivote unico saldria de los pocos que jugaron por el centro."""
    once = web.once_del_ranking(tablas["ranking"])
    assert (once["candidatos"] >= web.CANDIDATOS_MINIMOS).all()
    assert len(web.candidatos(tablas["ranking"], *web.PIVOTE_UNICO)) < web.CANDIDATOS_MINIMOS


@pytest.mark.invariante
def test_no_hay_clasificacion_general_en_la_pagina():
    """D22: con todos los puestos a la vista, la tabla ordena siempre puesto a puesto."""
    codigo = (WEB / "js" / "ranking.js").read_text(encoding="utf-8")
    assert "ordenDeGrupo.get(a.grupo) - ordenDeGrupo.get(b.grupo) || porColumna(a, b)" in codigo
    assert codigo.count("lista.sort(") == 1


@pytest.mark.invariante
def test_el_once_publicado_respeta_el_puesto_y_el_lado_de_cada_jugador(tablas, contenido):
    ranking = tablas["ranking"].set_index("jugador_id")
    for formacion in contenido["once"]:
        huecos = {clave: (grupo, lado_) for clave, _, grupo, lado_, *_ in web.FORMACIONES[formacion["id"]]}
        elegidos = [hueco["jugadores"][0] for hueco in formacion["huecos"]]
        assert len(elegidos) == 11 and len(set(elegidos)) == 11, formacion["id"]
        for hueco in formacion["huecos"]:
            grupo, lado_ = huecos[hueco["id"]]
            del_hueco = ranking.loc[hueco["jugadores"]]
            assert (del_hueco["grupo"] == grupo).all(), hueco["id"]
            # nadie juega en el lado contrario al suyo, salvo quien esta puesto a mano (D35)
            a_mano = web.A_MANO.get(formacion["id"], {}).get(hueco["id"])
            assert bool(hueco["a_mano"]) == (a_mano is not None), hueco["id"]
            if a_mano is not None:
                assert hueco["jugadores"][0] == a_mano[0], hueco["id"]
                del_hueco = del_hueco.drop(a_mano[0])
            contrario = {web.IZQUIERDA: web.DERECHA, web.DERECHA: web.IZQUIERDA}.get(lado_)
            assert not (del_hueco["posicion"].map(web.lado) == contrario).any(), hueco["id"]
            assert del_hueco["nota"].is_monotonic_decreasing, hueco["id"]
            # los siguientes no estan en ningun otro hueco
            assert not set(hueco["jugadores"][1:]) & set(elegidos), hueco["id"]


# --- los datos de la pagina ----------------------------------------------------------------

def test_todo_lo_que_sale_en_las_tablas_tiene_nombre_en_ingles(tablas):
    """Si el metodo anade un puesto, una estadistica o un motivo, la pagina no lo ensena sin
    traducir: falla aqui."""
    ranking, pesos = tablas["ranking"], tablas["pesos"]
    assert set(ranking["grupo"]) <= set(web.PUESTOS) and list(web.PUESTOS) == list(GRUPOS)
    assert set(ranking["subrol"]) <= set(web.SUBROLES)
    assert set(pesos["dimension"]) <= set(web.DIMENSIONES)
    assert set(pesos["metrica"]) <= set(web.METRICAS)
    assert set(tablas["fuera_del_ranking"]["motivo"]) <= set(web.MOTIVOS)
    assert set(tablas["valor_esperado"]["situacion"]) <= set(web.SITUACIONES)
    assert set(tablas["modelo_paradas"]["competicion"]) <= set(web.COMPETICIONES)
    assert set(tablas["ajuste_posesion"]["accion"]) <= set(web.ACCIONES)
    equipos = set(tablas["partidos"]["local"]) | set(tablas["partidos"]["visitante"])
    assert equipos == set(web.EQUIPOS)
    assert all((WEB / "img" / "banderas" / f"{codigo}.svg").exists() for codigo in web.EQUIPOS.values())


@pytest.mark.invariante
def test_los_datos_son_los_de_las_tablas(tablas, contenido):
    ranking = tablas["ranking"].set_index("jugador_id")
    jugadores = {j["id"]: j for j in contenido["jugadores"]}
    assert set(jugadores) == set(ranking.index)
    estadisticas = {g["id"]: sum(len(d["metricas"]) for d in g["dimensiones"]) for g in contenido["grupos"]}
    for jugador, suyo in jugadores.items():
        fila = ranking.loc[jugador]
        assert suyo["puesto"] == fila["puesto"] and suyo["nota"] == round(fila["nota"], 2)
        assert len(suyo["mets"]) == estadisticas[suyo["grupo"]]
        # los puntos de los bloques suman la nota del juego
        pesos = [d["peso"] for g in contenido["grupos"] if g["id"] == suyo["grupo"]
                 for d in g["dimensiones"]]
        suma = sum(peso * nota for peso, nota in zip(pesos, suyo["dims"], strict=True))
        assert suma == pytest.approx(fila["nota_juego"], abs=0.06), suyo["nombre"]
        assert (suyo["tercio"] is None) == (suyo["grupo"] == "Portero")
    assert sum(g["jugadores"] for g in contenido["grupos"]) == len(ranking)
    assert len(contenido["sin_ranking"]["jugadores"]) == len(tablas["fuera_del_ranking"])
    # no hay clasificacion general: nada en los datos ordena a jugadores de puestos distintos
    assert not {"puesto_general", "orden_general"} & set(contenido["jugadores"][0])


@pytest.mark.invariante
def test_el_percentil_que_tendria_solo_acompana_a_un_porcentaje_que_no_cuenta(tablas, contenido):
    """Lo dibuja el radar, fuera de la nota: solo lo lleva un porcentaje con valor y con menos
    intentos de los pedidos, y no toca el percentil de nadie."""
    con_el = [medida for j in contenido["jugadores"] for medida in j["mets"] if len(medida) > 3]
    assert con_el
    for valor, percentil, intentos, tendria in con_el:
        assert percentil is None and valor is not None
        assert 0 < intentos < max(web.indice.INTENTOS_MINIMOS.values())
        assert 0 <= tendria <= 100
    detalle = tablas["detalle"]
    assert len(con_el) == (detalle["percentil"].isna() & detalle["valor"].notna()
                           & detalle["intentos"].gt(0)).sum()


def test_el_fichero_de_datos_es_json_valido_sin_huecos_raros(contenido):
    texto = web.texto_js(contenido)
    assert texto.startswith("//") and texto.rstrip().endswith(";")
    cuerpo = texto.split("window.EURO2024 = ", 1)[1].rstrip().removesuffix(";")
    assert json.loads(cuerpo) == json.loads(json.dumps(contenido))
    assert "NaN" not in cuerpo and "Infinity" not in cuerpo


def test_la_pagina_escapa_las_cifras_y_no_admite_marcas_sin_cifra():
    assert web.pagina("<p>{{a}}</p>", {"a": "N'Golo <b>"}) == "<p>N&#x27;Golo &lt;b&gt;</p>"
    with pytest.raises(KeyError):
        web.pagina("<p>{{falta}}</p>", {"a": "1"})


# --- la pagina publicada -------------------------------------------------------------------

@pytest.mark.invariante
def test_la_pagina_y_sus_datos_son_los_que_genera_el_codigo(tmp_path, de_las_fotos):
    """`web/index.html` y `web/datos/datos.js` no se editan a mano: salen de la plantilla y de
    las tablas publicadas."""
    web.construir(SALIDAS, de_las_fotos, PLANTILLA, tmp_path)
    for relativa in ("index.html", "datos/datos.js"):
        assert (tmp_path / relativa).read_bytes() == (WEB / relativa).read_bytes(), (
            f"web/{relativa} no coincide con lo que genera el codigo: ejecute "
            "`python main.py --paso web` (la pagina no se edita: se edita web/plantilla.html)")


def test_la_plantilla_solo_pide_cifras_que_se_calculan(tablas, de_las_fotos):
    pedidas = set(cifras.MARCA.findall(PLANTILLA.read_text(encoding="utf-8")))
    calculadas = set(tablas["cifras_readme"]["clave"]) | set(web.cifras_de_la_web(tablas, de_las_fotos))
    assert pedidas and pedidas <= calculadas, sorted(pedidas - calculadas)
    assert not cifras.MARCA.search((WEB / "index.html").read_text(encoding="utf-8"))


def test_el_flujo_de_la_pagina_es_el_de_main():
    plantilla = PLANTILLA.read_text(encoding="utf-8")
    pasos = re.findall(r'<li data-id="(\w+)"[^>]*data-de="([\w,]*)"', plantilla)
    assert [paso for paso, _ in pasos] != [] and {paso for paso, _ in pasos} == set(main.PASOS)
    assert "runs ten steps" in plantilla and len(main.PASOS) == 10
    for paso, de in pasos:
        assert set(filter(None, de.split(","))) <= set(main.PASOS), paso


def test_la_pagina_no_pide_nada_de_fuera_y_todo_lo_que_pide_esta():
    pagina = (WEB / "index.html").read_text(encoding="utf-8")
    recursos = re.findall(r'(?:src|href)="([^"#]+)"', pagina) + [
        r.split()[0] for lista in re.findall(r'srcset="([^"]+)"', pagina) for r in lista.split(",")]
    locales = [r.strip() for r in recursos if not r.startswith(("http://", "https://", "mailto:"))]
    assert locales and all((WEB / r).exists() for r in locales), [r for r in locales
                                                                  if not (WEB / r).exists()]
    # scripts, estilos, tipografias e imagenes se sirven desde la propia pagina
    cargados = re.findall(r'<(?:script|link|img)[^>]+(?:src|href)="(https?://[^"]+)"', pagina)
    assert not cargados, cargados
    estilos = (WEB / "css" / "sitio.css").read_text(encoding="utf-8")
    fuentes = re.findall(r'url\("\.\./(fonts/[^"]+)"\)', estilos)
    assert fuentes and all((WEB / f).exists() for f in fuentes)
    assert "statsbomb-logo.png" in pagina            # el logo de StatsBomb es obligatorio


# --- fotografias ---------------------------------------------------------------------------

def _respuesta(*filas):
    return {"results": {"bindings": [
        {clave: {"value": valor} for clave, valor in
         zip(("tm", "item", "nacimiento", "imagen"), fila, strict=True) if valor is not None}
        for fila in filas]}}


def _candidatos():
    return pd.DataFrame({"jugador_id": [1, 2, 3, 4], "nombre": ["A", "B", "C", "D"],
                         "tm_id": pd.array([10, 20, 30, 40], dtype="Int64"),
                         "fecha_nacimiento": ["2000-01-01", "2001-02-02", "2002-03-03", "2003-04-04"]})


def test_la_ficha_de_wikidata_tiene_que_ser_la_del_jugador():
    comun = "http://commons.wikimedia.org/wiki/Special:FilePath/"
    respuesta = _respuesta(
        ("10", "http://www.wikidata.org/entity/Q1", "2000-01-01T00:00:00Z", comun + "A%20foto.jpg"),
        ("10", "http://www.wikidata.org/entity/Q1", "2000-01-01T00:00:00Z", comun + "A_otra.jpg"),
        ("20", "http://www.wikidata.org/entity/Q2", "1999-09-09T00:00:00Z", comun + "B.jpg"),
        ("30", "http://www.wikidata.org/entity/Q3", "2002-03-03T00:00:00Z", None))
    tabla = fotos.de_wikidata(respuesta, _candidatos()).set_index("jugador_id")
    assert tabla.loc[1, "wikidata"] == "Q1" and tabla.loc[1, "titulo_commons"] == "File:A foto.jpg"
    assert tabla.loc[2, "motivo"] == fotos.OTRA_FECHA and tabla.loc[2, "titulo_commons"] == ""
    assert tabla.loc[3, "motivo"] == fotos.SIN_IMAGEN and tabla.loc[3, "wikidata"] == "Q3"
    assert tabla.loc[4, "motivo"] == fotos.SIN_FICHA


def _imagen(**cambios):
    return {"copia": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/X.jpg/330px-X.jpg",
            "formato": "image/jpeg", "ancho": 330, "alto": 440, "url_commons": "https://c/x",
            "autor": "Alguien", "codigo_licencia": "cc-by-sa-4.0", "licencia": "CC BY-SA 4.0",
            "url_licencia": "https://creativecommons.org/licenses/by-sa/4.0"} | cambios


def test_solo_se_queda_la_foto_que_se_puede_reutilizar():
    de_cada_jugador = pd.DataFrame({
        "jugador_id": [1, 2, 3, 4, 5], "nombre": list("ABCDE"), "tm_id": [10, 20, 30, 40, 50],
        "wikidata": ["Q1", "Q2", "Q3", "Q4", "Q5"],
        "titulo_commons": ["File:1.jpg", "File:2.jpg", "File:3.jpg", "File:4.jpg", "File:5.jpg"],
        "motivo": [""] * 5})
    imagenes = {"File:1.jpg": _imagen(),
                "File:2.jpg": _imagen(codigo_licencia="attribution", licencia="Attribution"),
                "File:3.jpg": _imagen(copia="https://upload.wikimedia.org/wikipedia/commons/a/ab/X.jpg"),
                "File:4.jpg": _imagen(), "File:5.jpg": _imagen(formato="image/tiff")}
    a_mano = pd.DataFrame({"jugador_id": [4, 1], "descartar": [True, False],
                           "encuadre": [None, "50% 5%"], "motivo": ["No se le ve la cara", "x"]})
    tabla = fotos.elegir(de_cada_jugador, imagenes, a_mano).set_index("jugador_id")
    assert tabla.loc[1, "fichero"] == "1.jpg" and tabla.loc[1, "encuadre"] == "50% 5%"
    assert tabla.loc[1, "licencia"] == "CC BY-SA 4.0" and tabla.loc[1, "motivo"] == ""
    assert tabla.loc[2, "fichero"] == "" and tabla.loc[2, "motivo"].startswith("Licencia no admitida")
    assert tabla.loc[3, "motivo"] == fotos.PEQUENA          # Commons dio la original, no una copia
    assert tabla.loc[4, "motivo"].startswith(fotos.DESCARTADA)
    assert tabla.loc[5, "motivo"] == fotos.OTRO_FORMATO
    assert fotos.licencia_admitida("cc0") and fotos.licencia_admitida("pd")
    assert not fotos.licencia_admitida("gfdl") and not fotos.licencia_admitida(None)


def test_el_texto_de_commons_se_limpia():
    assert fotos.texto('<a href="x">Ana  P&eacute;rez</a>\n<br>') == "Ana Pérez"
    assert len(fotos.texto("a" * 500)) == 140


@pytest.mark.invariante
def test_cada_foto_publicada_tiene_su_procedencia(de_las_fotos, tablas):
    assert len(de_las_fotos), "falta data/referencia/fotos.csv: python -m euro2024.fotos"
    con_foto = de_las_fotos[de_las_fotos["fichero"].fillna("") != ""]
    carpeta = WEB / "img" / "jugadores"
    assert sorted(con_foto["fichero"]) == sorted(p.name for p in carpeta.iterdir())
    for fila in con_foto.itertuples():
        assert fotos.sha256(carpeta / fila.fichero) == fila.sha256, fila.nombre
        assert str(fila.wikidata).startswith("Q") and str(fila.url_commons).startswith(
            "https://commons.wikimedia.org/wiki/File:"), fila.nombre
        assert fila.licencia.startswith(("CC BY", "CC0", "Public domain")), fila.nombre
    # y es de un jugador con ficha, con el identificador de Transfermarkt del cruce
    mercado = tablas_de_mercado().set_index("jugador_id")["tm_id"]
    assert (con_foto.set_index("jugador_id")["tm_id"] == mercado.loc[con_foto["jugador_id"]]).all()
    sin_foto = de_las_fotos[de_las_fotos["fichero"].fillna("") == ""]
    assert sin_foto["motivo"].fillna("").ne("").all()
    assert set(de_las_fotos["jugador_id"]) == set(tablas["ranking"]["jugador_id"])


def tablas_de_mercado():
    return pd.read_csv(SALIDAS / "mercado.csv")
