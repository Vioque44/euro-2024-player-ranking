"""Fotografias de los jugadores para la web, con su autor y su licencia.

    python -m euro2024.fotos             busca y descarga las que faltan
    python -m euro2024.fotos --rehacer   las vuelve a buscar todas

No es un paso de main.py: necesita la red, y lo que deja se guarda en el repositorio
(las imagenes en web/img/jugadores y su procedencia en data/referencia/fotos.csv). La web
solo ensena una foto si esta en esa tabla; a quien no tiene se le ponen sus iniciales.

Como se comprueba que la foto es del jugador y que se puede usar:

1. El jugador se busca en Wikidata por su identificador de Transfermarkt (propiedad P2446),
   el mismo con el que el paso `mercado` lo cruzo. No se busca por nombre.
2. La fecha de nacimiento de esa ficha de Wikidata (P569) tiene que ser la de Transfermarkt.
3. La foto es la imagen de esa ficha (P18), que esta en Wikimedia Commons.
4. Solo se aceptan las licencias que permiten reutilizarla citando al autor: Creative
   Commons BY y BY-SA, CC0 y dominio publico.

Lo que no cumple algo de esto se queda sin foto, con el motivo anotado. Encima va la
revision a ojo: `data/referencia/fotos_a_mano.csv` descarta las fotos en las que el jugador
no se distingue y fija el encuadre de las que lo necesitan.

Se buscan los jugadores que tienen ficha en la web: los del ranking.
"""
import argparse
import hashlib
import html
import re
import time
from urllib.parse import unquote

import pandas as pd
import requests

from euro2024.configuracion import RAIZ, REFERENCIA, SALIDAS

CARPETA = RAIZ / "web" / "img" / "jugadores"
TABLA = REFERENCIA / "fotos.csv"
A_MANO = REFERENCIA / "fotos_a_mano.csv"

WIKIDATA = "https://query.wikidata.org/sparql"
COMMONS = "https://commons.wikimedia.org/w/api.php"
# Wikimedia pide que los programas se identifiquen; no lleva datos de nadie
IDENTIFICACION = {"User-Agent": "euro2024-ranking-web/1.0 (static site build; python-requests)"}
ANCHO = 330                  # ancho de la copia que se guarda; uno de los que sirve Commons
ANCHO_MENOR = 250            # el siguiente, para las imagenes que no llegan al primero
ANCHO_MINIMO = 200           # por debajo, la foto no vale para una ficha
POR_PETICION = 50            # titulos por peticion que admite la API de Commons
ESPERA = 1.0                 # segundos entre peticiones
INTENTOS = 6                 # veces que se pide algo si el servidor dice que espere
FORMATOS = {"image/jpeg": "jpg", "image/png": "png"}
# principio del codigo de licencia de Commons de las que se aceptan
LICENCIAS = ("cc-by", "cc0", "cc-zero", "pd")
ENCUADRE = "50% 22%"         # donde suele estar la cara en un retrato

COLUMNAS = ["jugador_id", "nombre", "tm_id", "wikidata", "fichero", "encuadre", "titulo_commons",
            "autor", "licencia", "url_licencia", "url_commons", "ancho", "alto", "sha256", "motivo"]

SIN_FICHA = "No esta en Wikidata con su identificador de Transfermarkt"
OTRA_FECHA = "La fecha de nacimiento de Wikidata no es la de Transfermarkt"
SIN_IMAGEN = "Su ficha de Wikidata no tiene imagen"
SIN_DATOS = "Commons no da los datos de la imagen"
PEQUENA = "La imagen es demasiado pequena"
OTRO_FORMATO = "La imagen no es JPEG ni PNG"
SIN_DESCARGA = "Commons no sirvio la copia de la imagen"
DESCARTADA = "Descartada en la revision a ojo"


def candidatos(salidas=SALIDAS):
    """Jugadores con ficha en la web, con el identificador y la fecha de nacimiento de
    Transfermarkt: los del ranking."""
    ranking = pd.read_csv(salidas / "ranking.csv")[["jugador_id", "nombre"]]
    mercado = pd.read_csv(salidas / "mercado.csv")[["jugador_id", "tm_id", "fecha_nacimiento"]]
    tabla = ranking.merge(mercado, on="jugador_id", how="left")
    tabla["tm_id"] = tabla["tm_id"].astype("Int64")
    return tabla.sort_values("jugador_id").reset_index(drop=True)


def consulta(identificadores):
    """Consulta SPARQL: ficha, fecha de nacimiento e imagen de cada identificador."""
    valores = " ".join(f'"{int(tm)}"' for tm in identificadores)
    return ("SELECT ?tm ?item ?nacimiento ?imagen WHERE { "
            f"VALUES ?tm {{ {valores} }} ?item wdt:P2446 ?tm . "
            "OPTIONAL { ?item wdt:P569 ?nacimiento } OPTIONAL { ?item wdt:P18 ?imagen } }")


def de_wikidata(respuesta, de_los_jugadores):
    """De la respuesta de Wikidata, la ficha y la imagen de cada jugador, o el motivo por el
    que no tiene. Si un identificador esta en varias fichas, vale la que tiene su fecha de
    nacimiento; si una ficha tiene varias imagenes, la primera por orden alfabetico."""
    fichas = {}
    for fila in respuesta["results"]["bindings"]:
        ficha = fichas.setdefault((fila["tm"]["value"], fila["item"]["value"].rsplit("/", 1)[-1]),
                                  {"fechas": set(), "imagenes": set()})
        if "nacimiento" in fila:
            ficha["fechas"].add(fila["nacimiento"]["value"][:10])
        if "imagen" in fila:
            ficha["imagenes"].add(unquote(fila["imagen"]["value"].rsplit("/", 1)[-1]))
    registros = []
    for jugador in de_los_jugadores.itertuples():
        registro = {"jugador_id": jugador.jugador_id, "nombre": jugador.nombre,
                    "tm_id": jugador.tm_id, "wikidata": "", "titulo_commons": "", "motivo": ""}
        suyas = {item: ficha for (tm, item), ficha in fichas.items()
                 if pd.notna(jugador.tm_id) and tm == str(int(jugador.tm_id))}
        con_su_fecha = {item: ficha for item, ficha in suyas.items()
                        if str(jugador.fecha_nacimiento)[:10] in ficha["fechas"]}
        if not suyas:
            registro["motivo"] = SIN_FICHA
        elif not con_su_fecha:
            registro["motivo"] = OTRA_FECHA
        else:
            item = min(con_su_fecha)
            registro["wikidata"] = item
            if con_su_fecha[item]["imagenes"]:
                nombre = min(con_su_fecha[item]["imagenes"])
                registro["titulo_commons"] = "File:" + nombre.replace("_", " ")
            else:
                registro["motivo"] = SIN_IMAGEN
        registros.append(registro)
    return pd.DataFrame(registros)


def texto(marcado, largo=140):
    """El texto de un trozo de HTML de Commons, en una linea."""
    limpio = html.unescape(re.sub(r"<[^>]+>", " ", marcado or ""))
    limpio = re.sub(r"\s+", " ", limpio).strip()
    return limpio if len(limpio) <= largo else limpio[:largo - 1].rstrip() + "…"


def licencia_admitida(codigo):
    return str(codigo or "").lower().startswith(LICENCIAS)


def de_commons(respuesta):
    """De la respuesta de Commons, los datos de cada imagen por su titulo: direccion de la
    copia, autor, licencia y tamano."""
    consulta_ = respuesta.get("query", {})
    pedido = {n["to"]: n["from"] for n in consulta_.get("normalized", [])}
    datos = {}
    for pagina in consulta_.get("pages", {}).values():
        if "imageinfo" not in pagina:
            continue
        info = pagina["imageinfo"][0]
        meta = {clave: valor.get("value", "") for clave, valor in info.get("extmetadata", {}).items()}
        titulo = pagina["title"]
        datos[pedido.get(titulo, titulo)] = {
            "copia": info.get("thumburl", ""), "formato": info.get("mime", ""),
            "ancho": info.get("thumbwidth", 0), "alto": info.get("thumbheight", 0),
            "url_commons": info.get("descriptionurl", ""),
            "autor": texto(meta.get("Artist")) or texto(meta.get("Credit")),
            "codigo_licencia": meta.get("License", ""),
            "licencia": texto(meta.get("LicenseShortName")),
            "url_licencia": meta.get("LicenseUrl", "")}
    return datos


def elegir(de_cada_jugador, de_las_imagenes, a_mano=None):
    """Lo que se queda cada jugador: la imagen con su procedencia, o el motivo por el que no
    tiene. `a_mano` es la revision a ojo: descartes y encuadres."""
    a_mano = _vacia_a_mano() if a_mano is None else a_mano
    descartes = a_mano[a_mano["descartar"].eq(True)].set_index("jugador_id")["motivo"]
    encuadres = a_mano[a_mano["encuadre"].notna()].set_index("jugador_id")["encuadre"]
    registros = []
    for fila in de_cada_jugador.to_dict("records"):
        registro = {columna: "" for columna in COLUMNAS} | fila
        registro["copia"] = ""
        imagen = de_las_imagenes.get(fila["titulo_commons"]) if fila["titulo_commons"] else None
        if fila["motivo"]:
            pass
        elif fila["jugador_id"] in descartes.index:
            registro["motivo"] = f"{DESCARTADA}: {descartes[fila['jugador_id']]}"
        elif imagen is None or not imagen["copia"]:
            registro["motivo"] = SIN_DATOS
        elif imagen["formato"] not in FORMATOS:
            registro["motivo"] = OTRO_FORMATO
        elif not licencia_admitida(imagen["codigo_licencia"]):
            registro["motivo"] = f"Licencia no admitida: {imagen['licencia'] or 'sin licencia'}"
        elif imagen["ancho"] < ANCHO_MINIMO or "/thumb/" not in imagen["copia"]:
            registro["motivo"] = PEQUENA
        else:
            registro.update({clave: imagen[clave] for clave in
                             ("copia", "autor", "licencia", "url_licencia", "url_commons",
                              "ancho", "alto")})
            registro["fichero"] = f"{fila['jugador_id']}.{FORMATOS[imagen['formato']]}"
            registro["encuadre"] = encuadres.get(fila["jugador_id"], ENCUADRE)
        registros.append(registro)
    return pd.DataFrame(registros)


def _vacia_a_mano():
    return pd.DataFrame({"jugador_id": pd.Series(dtype="int64"),
                         "descartar": pd.Series(dtype="bool"),
                         "encuadre": pd.Series(dtype="object"),
                         "motivo": pd.Series(dtype="object")})


def leer_a_mano(ruta=A_MANO):
    if not ruta.exists():
        return _vacia_a_mano()
    tabla = pd.read_csv(ruta)
    tabla["descartar"] = tabla["descartar"].fillna(False).astype(bool)
    return tabla


def leer(ruta=TABLA):
    """La tabla publicada de las fotos; vacia si todavia no se han buscado."""
    if not ruta.exists():
        return pd.DataFrame(columns=COLUMNAS)
    return pd.read_csv(ruta, keep_default_na=False, na_values=[""])


def sha256(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


# --- red -----------------------------------------------------------------------------------

def _pedir(direccion, **opciones):
    """Una peticion. Si el servidor pide ir mas despacio (429), se espera lo que diga y se
    repite; no se insiste de otra forma."""
    metodo = opciones.pop("metodo", "GET")
    cabeceras = IDENTIFICACION | opciones.pop("cabeceras", {})
    for intento in range(INTENTOS):
        respuesta = requests.request(metodo, direccion, headers=cabeceras, timeout=60, **opciones)
        if respuesta.status_code != 429:
            break
        pedida = respuesta.headers.get("Retry-After", "")
        time.sleep(min(int(pedida) if pedida.isdigit() else 30 * (intento + 1), 300))
    respuesta.raise_for_status()
    return respuesta


def buscar(de_los_jugadores, avisar=print):
    """Pregunta a Wikidata y a Commons por los jugadores."""
    con_ficha = de_los_jugadores["tm_id"].dropna().astype(int).tolist()
    respuesta = _pedir(WIKIDATA, metodo="POST", data={"query": consulta(con_ficha)},
                       cabeceras={"Accept": "application/sparql-results+json"}).json()
    de_cada_jugador = de_wikidata(respuesta, de_los_jugadores)
    titulos = sorted(set(de_cada_jugador["titulo_commons"]) - {""})
    avisar(f"Wikidata: {int((de_cada_jugador['wikidata'] != '').sum())} fichas, "
           f"{len(titulos)} con imagen.")
    de_las_imagenes = _de_commons(titulos, ANCHO)
    # Commons solo sirve copias reducidas: de una imagen que no llega al ancho pedido da la
    # original, que no es para reutilizar asi. A esas se les pide el ancho siguiente.
    estrechas = [titulo for titulo, imagen in de_las_imagenes.items()
                 if "/thumb/" not in imagen["copia"]]
    de_las_imagenes.update(_de_commons(estrechas, ANCHO_MENOR))
    return de_cada_jugador, de_las_imagenes


def _de_commons(titulos, ancho):
    datos = {}
    for desde in range(0, len(titulos), POR_PETICION):
        lote = titulos[desde:desde + POR_PETICION]
        datos.update(de_commons(_pedir(COMMONS, params={
            "action": "query", "format": "json", "prop": "imageinfo", "titles": "|".join(lote),
            "iiprop": "url|mime|extmetadata", "iiurlwidth": ancho,
            "iiextmetadatalanguage": "en",
            "iiextmetadatafilter": "Artist|Credit|License|LicenseShortName|LicenseUrl"}).json()))
        time.sleep(ESPERA)
    return datos


def descargar(tabla, carpeta=CARPETA, rehacer=False, avisar=print):
    """Guarda la copia de cada imagen y anota su huella. Borra las que ya no son de nadie."""
    carpeta.mkdir(parents=True, exist_ok=True)
    tabla = tabla.copy()
    for indice, fila in tabla[tabla["fichero"] != ""].iterrows():
        ruta = carpeta / fila["fichero"]
        if rehacer or not ruta.exists():
            try:
                ruta.write_bytes(_pedir(fila["copia"]).content)
            except requests.HTTPError:
                tabla.loc[indice, ["fichero", "encuadre", "motivo"]] = ["", "", SIN_DESCARGA]
                continue
            time.sleep(ESPERA)
        tabla.loc[indice, "sha256"] = sha256(ruta)
    sobran = {p.name for p in carpeta.iterdir() if p.is_file()} - set(tabla["fichero"])
    for nombre in sorted(sobran):
        (carpeta / nombre).unlink()
    avisar(f"Fotos: {int((tabla['fichero'] != '').sum())} de {len(tabla)} jugadores; "
           f"{len(sobran)} ficheros retirados.")
    return tabla


def main(argumentos=None):
    analizador = argparse.ArgumentParser(description=__doc__,
                                         formatter_class=argparse.RawDescriptionHelpFormatter)
    analizador.add_argument("--rehacer", action="store_true",
                            help="descarga otra vez las imagenes que ya estan en disco")
    opciones = analizador.parse_args(argumentos)
    de_cada_jugador, de_las_imagenes = buscar(candidatos())
    tabla = descargar(elegir(de_cada_jugador, de_las_imagenes, leer_a_mano()),
                      rehacer=opciones.rehacer)
    TABLA.parent.mkdir(parents=True, exist_ok=True)
    tabla[COLUMNAS].to_csv(TABLA, index=False, lineterminator="\n")
    print(tabla.loc[tabla["motivo"] != "", "motivo"].str.split(":").str[0].value_counts()
          .to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
