"""Punto de entrada del proyecto.

    python main.py                    ejecuta todos los pasos en orden
    python main.py --paso datos       descarga StatsBomb Open Data (solo lo que falta)
    python main.py --paso muestra     unos 1.800 partidos mas, reducidos a tablas compactas
    python main.py --paso porteros    estadisticas de la muestra amplia y modelo de paradas
    python main.py --paso jugadores   minutos, grupo de posicion y metricas de cada jugador
    python main.py --paso indice      nota de cada jugador y ranking por puesto
    python main.py --paso onces       el ranking frente a los onces ideales del torneo
    python main.py --paso mercado     valor de mercado de cada jugador antes y despues
    python main.py --paso infravalorados   quien valia menos de lo normal y rindio
    python main.py --paso cifras      cifras del README y el propio README
    python main.py --paso web         datos y pagina de la web de resultados (web/)

Cada paso deja las tablas que usan los siguientes en data/intermedio (parquet, anotadas en
su manifiesto con la huella del codigo que las hizo) y publica sus resultados en outputs/.
Antes de un paso se comprueban sus entradas: si falta una o se hizo con otra version del
codigo, se rehace con el paso que la produce. Los lotes de la muestra amplia no se rehacen
solos: necesitan la red y los ficheros originales.

Los datos se guardan en data/raw y no se suben al repositorio; los resultados, en outputs/.
"""
import argparse
import io
import json
import sys
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from euro2024 import (
    ajuste,
    cifras,
    configuracion,
    fotos,
    indice,
    infravalorados,
    jugadores,
    mercado,
    metricas,
    minutos,
    muestra,
    onces,
    plantillas,
    porteros,
    posiciones,
    web,
)
from euro2024.configuracion import (
    DECIMALES_ENTRE_PASOS,
    INTERMEDIO,
    MINUTOS_MINIMOS,
    MUESTRA,
    RAIZ,
    REFERENCIA,
    SALIDAS,
    STATSBOMB,
    TRANSFERMARKT,
)
from euro2024.datos import descarga, lectura, manifiesto, transfermarkt
from euro2024.jugadores import tabla_jugadores


@dataclass(frozen=True)
class Rutas:
    """Carpetas de las que lee y en las que escribe cada paso."""
    statsbomb: Path = STATSBOMB
    transfermarkt: Path = TRANSFERMARKT
    referencia: Path = REFERENCIA
    muestra: Path = MUESTRA
    intermedio: Path = INTERMEDIO
    salidas: Path = SALIDAS
    # el README sale de una plantilla y de las cifras calculadas con las salidas
    plantilla: Path = RAIZ / "docs" / "README.plantilla.md"
    leeme: Path = RAIZ / "README.md"
    # la pagina de resultados sale igual: de su plantilla y de las tablas publicadas
    plantilla_web: Path = RAIZ / "web" / "plantilla.html"
    web: Path = RAIZ / "web"


class ErrorEntradas(RuntimeError):
    """Falta una entrada de un paso que no produce ningun otro paso."""


# --- escritura -----------------------------------------------------------------------------

def escribir_csv(tabla, ruta, **opciones):
    """CSV con fin de linea LF en cualquier sistema, para que las salidas no dependan del
    sistema operativo."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tabla.to_csv(ruta, index=False, lineterminator="\n", float_format="%.4f", **opciones)


def entre_pasos(tabla, decimales=DECIMALES_ENTRE_PASOS):
    """La tabla tal como la reciben los pasos siguientes. Con `decimales`, exactamente como
    si la leyeran de un CSV escrito con esos decimales; con None, tal cual."""
    if decimales is None:
        return tabla
    texto = tabla.to_csv(index=False, lineterminator="\n", float_format=f"%.{decimales}f")
    return pd.read_csv(io.StringIO(texto))


def _parquet(tabla, ruta):
    """Escribe un parquet de una vez, para que no quede uno a medias con el nombre bueno."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_suffix(".parcial")
    tabla.to_parquet(temporal, index=False)
    temporal.replace(ruta)


def _publicar(tabla, nombre, rutas):
    escribir_csv(tabla, rutas.salidas / f"{nombre}.csv")


def _pasar(tabla, nombre, rutas):
    """Deja una tabla para los pasos siguientes en data/intermedio."""
    _parquet(entre_pasos(tabla), rutas.intermedio / f"{nombre}.parquet")


def _leer(nombre, rutas):
    return pd.read_parquet(rutas.intermedio / f"{nombre}.parquet")


# --- pasos ---------------------------------------------------------------------------------

def guardar_datos(rutas, eventos, alineaciones, lista):
    """Lo que deja el paso `datos` a partir de los eventos y las alineaciones ya leidos y
    de la lista de partidos del torneo."""
    rutas.intermedio.mkdir(parents=True, exist_ok=True)
    eventos.to_pickle(rutas.intermedio / "eventos.pkl")
    alineaciones.to_pickle(rutas.intermedio / "alineaciones.pkl")
    partidos = lectura.tabla_partidos(lista)
    _pasar(partidos, "partidos", rutas)
    _publicar(partidos, "partidos", rutas)
    _registrar("datos", rutas)


def paso_datos(rutas, avisar=print):
    ids = descarga.asegurar_torneo(carpeta=rutas.statsbomb, avisar=avisar)
    guardar_datos(rutas, lectura.eventos(ids, rutas.statsbomb),
                  lectura.alineaciones(ids, rutas.statsbomb),
                  descarga.partidos(carpeta=rutas.statsbomb))
    avisar(f"Datos: {len(ids)} partidos listos en data/raw.")


def paso_muestra(rutas, avisar=print, rehacer=False):
    avisar("Muestra amplia: se trae cada partido que falta y se reduce a tablas.")
    partidos = muestra.construir(avisar=avisar, carpeta=rutas.muestra, rehacer=rehacer)
    avisar(f"Muestra: {len(partidos)} partidos de "
           f"{partidos[['competicion', 'temporada']].drop_duplicates().shape[0]} competiciones.")


def paso_porteros(rutas, avisar=print):
    tabla, entradas = muestra.estadisticas_de_la_muestra(rutas.muestra, avisar)
    por_portero, altos, calidad = porteros.construir(*entradas)
    carpeta = rutas.muestra
    _parquet(por_portero, carpeta / muestra.PORTEROS[0])
    _parquet(altos, carpeta / muestra.PORTEROS[1])
    (carpeta / muestra.PORTEROS[2]).write_text(json.dumps(calidad), encoding="utf-8")
    _parquet(porteros.sustituir(tabla, por_portero, altos), carpeta / muestra.TABLA_COMPLETA)
    _registrar("porteros", rutas)
    avisar(f"Porteros: modelo de paradas con {calidad['tiros']} tiros de la muestra amplia.")


def paso_jugadores(rutas, avisar=print):
    de_porteros, _ = muestra.de_porteros(rutas.muestra)
    tabla, por_partido = tabla_jugadores(pd.read_pickle(rutas.intermedio / "eventos.pkl"),
                                         pd.read_pickle(rutas.intermedio / "alineaciones.pkl"),
                                         de_porteros)
    # lo que hizo cada jugador en cada partido y cada puesto del torneo: de aqui sale el
    # ranking
    _parquet(por_partido, rutas.intermedio / "jugador_partido.parquet")
    _pasar(tabla, "jugadores", rutas)
    _publicar(tabla, "jugadores", rutas)
    _registrar("jugadores", rutas)
    elegibles = tabla[tabla["minutos"] >= MINUTOS_MINIMOS]
    avisar(f"Jugadores: {len(tabla)} con minutos; {len(elegibles)} con "
           f"{MINUTOS_MINIMOS:.0f} o mas.")
    avisar(elegibles["grupo"].value_counts().to_string())


def paso_indice(rutas, avisar=print):
    tabla = _leer("jugadores", rutas)
    torneo = _leer("jugador_partido", rutas)

    # comprobaciones de las dos herramientas de medida que salen de la muestra amplia: el
    # modelo de paradas y el ajuste por posesion
    _publicar(porteros.tabla_de_calidad(muestra.de_porteros(rutas.muestra)[1],
                                        configuracion.NOMBRE_DE_COMPETICION),
              "modelo_paradas", rutas)
    _publicar(ajuste.comprobar(muestra.jugador_partido(rutas.muestra)), "ajuste_posesion", rutas)

    # el ranking del torneo
    ranking, notas, otros_puestos = indice.calcular(tabla, torneo)
    _publicar(plantillas.pesos().merge(indice.partes_efectivas(ranking),
                                       on=["grupo", "dimension"], how="left"), "pesos", rutas)
    _pasar(ranking, "ranking", rutas)
    _publicar(ranking, "ranking", rutas)
    _publicar(indice.detalle(tabla, torneo), "detalle", rutas)
    _publicar(indice.margenes(indice.remuestrear(tabla, torneo, ranking)), "margen_por_puesto",
              rutas)
    _publicar(indice.fuera_del_ranking(tabla, torneo), "fuera_del_ranking", rutas)
    _publicar(notas, "notas_partido", rutas)
    _publicar(otros_puestos, "otros_puestos", rutas)
    _registrar("indice", rutas)
    avisar(f"Ranking: {len(ranking)} jugadores, {len(notas)} actuaciones puntuadas.")
    primeros = ranking[ranking["puesto"] <= 3]
    avisar(primeros[["grupo", "puesto", "nombre", "equipo", "minutos", "nota", "nota_juego",
                     "participacion"]].round(1).to_string(index=False))


def paso_mercado(rutas, avisar=print):
    cruce, valores = mercado.tabla(_leer("jugadores", rutas), rutas.transfermarkt,
                                   rutas.referencia)
    _pasar(valores, "mercado", rutas)
    _publicar(valores, "mercado", rutas)
    _registrar("mercado", rutas)
    sin_cruzar = cruce.loc[cruce["tm_id"].isna(), "nombre"].tolist()
    avisar(f"Mercado: {int(valores['tm_id'].notna().sum())} jugadores con ficha de Transfermarkt, "
           f"{int(valores['valor_previo'].notna().sum())} con valor previo al torneo. "
           f"Sin cruzar: {', '.join(sin_cruzar) or 'ninguno'}.")


def paso_infravalorados(rutas, avisar=print):
    de_cada_jugador = infravalorados.situaciones(_leer("ranking", rutas), _leer("jugadores", rutas),
                                                 _leer("mercado", rutas))
    tabla = infravalorados.tabla(de_cada_jugador)
    segun_las_ligas = infravalorados.tabla(de_cada_jugador, infravalorados.DEPENDE)
    _publicar(de_cada_jugador, "valor_esperado", rutas)
    _publicar(tabla, "infravalorados", rutas)
    _publicar(segun_las_ligas, "infravalorados_segun_ligas", rutas)
    _publicar(infravalorados.seguimiento(de_cada_jugador), "infravalorados_seguimiento", rutas)
    avisar(f"Infravalorados: {', '.join(tabla['nombre']) or 'nadie'}.")
    avisar(f"{infravalorados.DEPENDE}: {', '.join(segun_las_ligas['nombre']) or 'nadie'}.")


def paso_onces(rutas, avisar=print):
    lista = onces.leer(rutas.referencia)
    de_los_onces = onces.por_jugador(lista, _leer("ranking", rutas))
    resumen = onces.resumen(lista, de_los_onces)
    _publicar(de_los_onces, "onces", rutas)
    _publicar(resumen, "onces_resumen", rutas)
    avisar("Onces del torneo frente al ranking:")
    avisar(resumen.round(1).to_string(index=False))


def paso_cifras(rutas, avisar=print):
    valores = cifras.calcular(rutas.salidas, rutas.intermedio)
    _publicar(cifras.tabla(valores), "cifras_readme", rutas)
    plantilla = rutas.plantilla.read_text(encoding="utf-8")
    rutas.leeme.parent.mkdir(parents=True, exist_ok=True)
    rutas.leeme.write_text(cifras.rellenar(plantilla, valores), encoding="utf-8", newline="\n")
    avisar(f"Cifras: {len(valores)} en outputs/cifras_readme.csv; README rehecho con ellas.")


def paso_web(rutas, avisar=print):
    valores = web.construir(rutas.salidas, fotos.leer(rutas.referencia / fotos.TABLA.name),
                            rutas.plantilla_web, rutas.web)
    avisar(f"Web: datos y pagina rehechos en {rutas.web.name}/ con {len(valores)} cifras.")


PASOS = {"datos": paso_datos, "muestra": paso_muestra, "porteros": paso_porteros,
         "jugadores": paso_jugadores, "indice": paso_indice, "onces": paso_onces,
         "mercado": paso_mercado, "infravalorados": paso_infravalorados,
         "cifras": paso_cifras, "web": paso_web}

# --- entradas y huellas --------------------------------------------------------------------

# Entradas de cada paso: (carpeta de `Rutas`, fichero, paso que lo produce). Sin productor,
# el fichero es un dato del repositorio.
ENTRADAS = {
    "datos": [],
    "muestra": [],
    "porteros": [("muestra", muestra.PARTIDOS, "muestra")],
    "jugadores": [("intermedio", "eventos.pkl", "datos"), ("intermedio", "alineaciones.pkl", "datos"),
                  ("muestra", muestra.PORTEROS[0], "porteros"),
                  ("muestra", muestra.PORTEROS[1], "porteros")],
    "indice": [("intermedio", "jugadores.parquet", "jugadores"),
               ("intermedio", "jugador_partido.parquet", "jugadores"),
               ("muestra", muestra.TABLA_COMPLETA, "porteros"),
               ("muestra", muestra.PORTEROS[2], "porteros")],
    "onces": [("intermedio", "ranking.parquet", "indice"), ("referencia", "onces.csv", None)],
    "mercado": [("intermedio", "jugadores.parquet", "jugadores"),
                ("referencia", "transfermarkt.csv", None)],
    "infravalorados": [("intermedio", "ranking.parquet", "indice"),
                       ("intermedio", "jugadores.parquet", "jugadores"),
                       ("intermedio", "mercado.parquet", "mercado")],
    # las cifras salen de lo publicado por los demas pasos
    "cifras": [("intermedio", "ranking.parquet", "indice"),
               ("intermedio", "jugadores.parquet", "jugadores"),
               ("intermedio", "jugador_partido.parquet", "jugadores"),
               ("intermedio", "mercado.parquet", "mercado"),
               ("salidas", "onces_resumen.csv", None),
               ("salidas", "infravalorados_seguimiento.csv", None),
               ("plantilla", "", None)],
    # la web ensena lo publicado: no calcula nada
    "web": [*[("salidas", f"{tabla}.csv", None) for tabla in web.TABLAS],
            ("referencia", fotos.TABLA.name, None), ("plantilla_web", "", None)],
}
# Tablas que deja cada paso para los siguientes (en su carpeta) y codigo del que dependen,
# ademas de `configuracion` y la propia funcion del paso.
DEJA = {
    "datos": ("intermedio", ["eventos.pkl", "alineaciones.pkl", "partidos.parquet"]),
    "porteros": ("muestra", [*muestra.PORTEROS, muestra.TABLA_COMPLETA]),
    "jugadores": ("intermedio", ["jugadores.parquet", "jugador_partido.parquet"]),
    "indice": ("intermedio", ["ranking.parquet"]),
    "mercado": ("intermedio", ["mercado.parquet"]),
}
CODIGO = {
    "datos": [lectura, descarga, guardar_datos, entre_pasos],
    "porteros": [muestra.estadisticas_de_la_muestra, jugadores, metricas, minutos, posiciones,
                 ajuste, porteros],
    "jugadores": [jugadores, metricas, minutos, posiciones, ajuste, porteros, entre_pasos],
    "indice": [indice, plantillas, jugadores, entre_pasos],
    "mercado": [mercado, transfermarkt, entre_pasos],
}


def productores(paso):
    return list(dict.fromkeys(p for _, _, p in ENTRADAS[paso] if p is not None))


def _datos_externos(paso, rutas):
    """sha256 de los ficheros que lee un paso y no produce ningun otro."""
    ficheros = [getattr(rutas, carpeta) / relativa
                for carpeta, relativa, productor in ENTRADAS[paso] if productor is None]
    if paso == "mercado":
        ficheros += [rutas.transfermarkt / transfermarkt.fichero(t) for t in transfermarkt.TABLAS]
        ficheros.append(rutas.referencia / mercado.A_MANO.name)
    return {f.name: manifiesto.sha256_fichero(f) if f.exists() else None for f in ficheros}


def huella_esperada(paso, rutas):
    """Huella que tendrian hoy las tablas del paso: su codigo, las huellas anotadas de sus
    entradas y los datos que lee."""
    entradas = {}
    for productor in productores(paso):
        if productor == "muestra":
            entradas[productor] = muestra.huella_de_la_muestra(rutas.muestra)
        else:
            carpeta = getattr(rutas, DEJA[productor][0])
            registro = manifiesto.entrada(carpeta, productor)
            entradas[productor] = registro["huella"] if registro else None
    return manifiesto.huella([configuracion, PASOS[paso], *CODIGO[paso]], entradas,
                             _datos_externos(paso, rutas))


def _registrar(paso, rutas):
    carpeta, ficheros = DEJA[paso]
    manifiesto.registrar(getattr(rutas, carpeta), paso, huella_esperada(paso, rutas), ficheros)


def vigente(paso, rutas):
    """Las tablas del paso estan en disco, sin cambios, y se hicieron con el codigo y las
    entradas de hoy."""
    carpeta, _ = DEJA[paso]
    return manifiesto.vigente(getattr(rutas, carpeta), paso, huella_esperada(paso, rutas))


def asegurar_entradas(paso, rutas, rehacer=False, hechos=None, avisar=print):
    """Antes de `paso`: cada entrada tiene que existir y, si la produce otro paso, estar
    vigente; si no lo esta, se rehace ese paso (y antes, lo que el necesite). Con `rehacer`
    se rehacen todos los pasos de los que depende, salvo los lotes de la muestra."""
    hechos = set() if hechos is None else hechos
    for carpeta, relativa, productor in ENTRADAS[paso]:
        ruta = getattr(rutas, carpeta) / relativa
        if productor is None:
            if not ruta.exists():
                raise ErrorEntradas(f"falta {ruta}, que el paso {paso} necesita")
            continue
        if productor in hechos:
            continue
        asegurar_entradas(productor, rutas, rehacer, hechos, avisar)
        if productor == "muestra":
            muestra.comprobar(rutas.muestra, avisar)
        elif rehacer or not vigente(productor, rutas):
            avisar(f"Se rehace el paso {productor}: sus tablas faltan o son de otra version.")
            PASOS[productor](rutas, avisar=avisar)
        hechos.add(productor)


def ejecutar(pasos, rutas=None, rehacer=False, avisar=print):
    """Ejecuta los pasos en orden, comprobando antes las entradas de cada uno."""
    rutas = rutas or Rutas()
    hechos = set()
    for paso in pasos:
        asegurar_entradas(paso, rutas, rehacer, hechos, avisar)
        if paso == "muestra":
            paso_muestra(rutas, avisar, rehacer)
        else:
            PASOS[paso](rutas, avisar=avisar)
        hechos.add(paso)


def main(argumentos=None):
    analizador = argparse.ArgumentParser(description=__doc__,
                                         formatter_class=argparse.RawDescriptionHelpFormatter)
    analizador.add_argument("--paso", choices=list(PASOS), help="ejecuta solo ese paso")
    analizador.add_argument("--salidas", type=Path, default=SALIDAS,
                            help="carpeta en la que se publican los CSV (por defecto, outputs/)")
    analizador.add_argument("--intermedio", type=Path, default=INTERMEDIO,
                            help="carpeta de las tablas que se pasan los pasos (por defecto, "
                                 "data/intermedio; la muestra amplia sigue en la suya)")
    analizador.add_argument("--rehacer", action="store_true",
                            help="no reutiliza las tablas de los pasos de los que depende el "
                                 "pedido: los rehace todos, salvo los lotes de la muestra "
                                 "amplia (con --paso muestra, rehace tambien esos)")
    analizador.add_argument("--liberar-espacio", action="store_true",
                            help="al acabar, borra de data/raw los originales de la muestra "
                                 "amplia ya procesados; despues no se pueden rehacer sus lotes "
                                 "sin descargarlos otra vez")
    analizador.add_argument("--adoptar-muestra", action="store_true",
                            help="anota como hechos con el codigo actual los lotes de la "
                                 "muestra que hay en disco sin anotar, sin rehacerlos")
    opciones = analizador.parse_args(argumentos)
    # con las salidas en otra carpeta, el README que sale de ellas va a esa carpeta
    # y la pagina de resultados, tambien
    en_su_sitio = opciones.salidas == SALIDAS
    leeme = Rutas.leeme if en_su_sitio else opciones.salidas / "README.md"
    pagina = Rutas.web if en_su_sitio else opciones.salidas / "web"
    rutas = Rutas(intermedio=opciones.intermedio, salidas=opciones.salidas, leeme=leeme, web=pagina)
    if opciones.adoptar_muestra:
        muestra.adoptar_lotes(rutas.muestra)
    solo_mantenimiento = opciones.adoptar_muestra or opciones.liberar_espacio
    if opciones.paso:
        ejecutar([opciones.paso], rutas, opciones.rehacer)
    elif not solo_mantenimiento:
        ejecutar(list(PASOS), rutas, opciones.rehacer)
    if opciones.liberar_espacio:
        muestra.borrar_originales(carpeta=rutas.muestra, statsbomb=rutas.statsbomb)
    return 0


if __name__ == "__main__":
    sys.exit(main())
