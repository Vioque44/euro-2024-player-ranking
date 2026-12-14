"""Contraste del ranking con los onces ideales del torneo.

Al acabar la Eurocopa 2024 se publicaron seis onces: el oficial de UEFA, que elige su panel
de observadores tecnicos, y los de cinco proveedores de datos, que salen de sus notas (Opta
lo presenta como una seleccion editorial apoyada en estadisticas). Estan transcritos en
`data/referencia/onces.csv` desde las paginas de `FUENTES`; el de WhoScored, a traves de
GiveMeSport, y de Sofascore solo se usa ese once, que es lo unico que publico. Suman 27
jugadores para 66 plazas.

Sirve para ver donde coincide el ranking con lo que vio todo el mundo y donde no. No es una
prueba de acierto:

- Los onces premian tambien haber llegado lejos (el de UEFA tiene seis espanoles), igual
  que la participacion del ranking.
- Ninguno explica su formula.
- Coinciden mucho en el centro del campo y en los extremos y casi nada en los centrales
  (ocho nombres para doce plazas) y en el delantero centro.

Cada jugador se mira en el puesto en que lo valora el proyecto, que no siempre es el del
once: Olmo figura de centrocampista en varios y aqui es mediapunta.

Para saber cuanto dice la coincidencia, el resumen la compara con tres ordenaciones que no
miran como jugo nadie o no cuentan cuanto jugo: los minutos, los partidos jugados y la nota
del juego sin la participacion (`REFERENCIAS`). Si ordenar por minutos acierta tanto como
la nota, la coincidencia con los onces habla sobre todo de quien llego lejos.
"""
import pandas as pd

from euro2024 import indice
from euro2024.configuracion import REFERENCIA

RUTA = REFERENCIA / "onces.csv"
FUENTES = {
    "UEFA": "https://www.uefa.com/uefaeuro/history/news/"
            "028f-1b61a0e91074-427664e9bbfe-1000--uefa-euro-2024-team-of-the-tournament/",
    "Opta": "https://theanalyst.com/articles/euro-2024-team-of-the-tournament-opta",
    "WhoScored": "https://www.givemesport.com/the-true-euro-2024-team-of-the-tournament-revealed/",
    "FotMob": "https://www.fotmob.com/topnews/13712-euro-2024-fotmob-team-tournament",
    "Flashscore": "https://www.flashscore.com/news/soccer-euro-euro-2024-team-of-the-tournament-"
                  "spain-steal-the-show-in-side-full-of-stars/QZbLCvFN",
    "Sofascore": "https://www.sofascore.com/news/euro-2024-team-of-the-tournament/",
}
TERCIO_SUPERIOR = indice.TERCIO_SUPERIOR  # percentil desde el que se esta en el mejor tercio
PRIMEROS = 3
# ordenaciones con las que se compara la de la nota: columna del ranking -> nombre
REFERENCIAS = {"minutos": "por_minutos", "partidos_equivalentes": "por_partidos",
               "nota_juego": "por_juego"}


def leer(carpeta=REFERENCIA):
    """Los onces, una fila por once y jugador."""
    return pd.read_csv(carpeta / RUTA.name)


def por_jugador(onces, ranking):
    """Una fila por jugador que figura en algun once: en cuantos y cuales, y donde queda en
    el ranking de su puesto. Quien no entra en el ranking sale con esas columnas vacias."""
    listas = (onces.groupby("jugador_id")["once"]
              .agg(onces="size", listas=lambda nombres: ", ".join(
                  n for n in FUENTES if n in set(nombres))).reset_index())
    nombres = onces.drop_duplicates("jugador_id")[["jugador_id", "jugador"]]
    del_puesto = ranking.groupby("grupo")["jugador_id"].transform("size").rename(
        "jugadores_del_puesto")
    datos = ranking[["jugador_id", "equipo", "grupo", "puesto", "nota", "nota_juego",
                     "percentil_nota", "puesto_juego"]].join(del_puesto)
    # en el tercio superior de su puesto con cada ordenacion de referencia
    for columna, nombre in REFERENCIAS.items():
        en_el_puesto = ranking.groupby("grupo")[columna].transform(
            lambda valores: indice.percentil(valores, valores))
        datos[f"tercio_superior_{nombre}"] = en_el_puesto >= TERCIO_SUPERIOR
    tabla = listas.merge(nombres, on="jugador_id").merge(datos, on="jugador_id", how="left")
    tabla["en_el_ranking"] = tabla["puesto"].notna()
    tabla["entre_los_tres_primeros"] = tabla["puesto"] <= PRIMEROS
    tabla["en_el_tercio_superior"] = tabla["percentil_nota"] >= TERCIO_SUPERIOR
    de_referencia = [f"tercio_superior_{nombre}" for nombre in REFERENCIAS.values()]
    tabla[de_referencia] = tabla[de_referencia].eq(True)
    # la etiqueta de tercio superior no se da a los porteros: tampoco aqui
    del_tercio = ["en_el_tercio_superior", *de_referencia]
    tabla[del_tercio] = tabla[del_tercio].astype(object).where(tabla["grupo"].ne("Portero"))
    for columna in ("puesto", "puesto_juego", "jugadores_del_puesto"):
        tabla[columna] = tabla[columna].astype("Int64")
    tabla = tabla.sort_values(["onces", "percentil_nota"], ascending=False).reset_index(drop=True)
    return tabla.rename(columns={"jugador": "nombre"})[[
        "jugador_id", "nombre", "equipo", "onces", "listas", "grupo", "puesto",
        "jugadores_del_puesto", "nota", "percentil_nota", "nota_juego", "puesto_juego",
        "en_el_ranking", "entre_los_tres_primeros", "en_el_tercio_superior", *de_referencia]]


def resumen(onces, jugadores_de_los_onces):
    """De cada once, y de todos juntos: cuantos de sus jugadores estan en el ranking, entre
    los tres primeros de su puesto y en su tercio superior, y su percentil mediano. El
    tercio superior se cuenta solo entre los jugadores de campo, que son los que llevan esa
    etiqueta. Para comparar: cuantos estarian en el tercio superior ordenando solo por
    minutos, por partidos jugados o por la nota del juego, y cuantos cabria esperar
    eligiendo al azar (un tercio de los jugadores de campo que estan en el ranking)."""
    ficha = jugadores_de_los_onces.set_index("jugador_id")
    filas = []
    grupos = [(nombre, onces.loc[onces["once"] == nombre, "jugador_id"]) for nombre in FUENTES]
    grupos.append(("Todos los jugadores", pd.Series(ficha.index)))
    for nombre, ids in grupos:
        suyos = ficha.loc[ids]
        de_campo = int((suyos["en_el_ranking"] & suyos["grupo"].ne("Portero")).sum())
        filas.append({"once": nombre, "jugadores": len(suyos),
                      "en_el_ranking": int(suyos["en_el_ranking"].sum()),
                      "entre_los_tres_primeros": int(suyos["entre_los_tres_primeros"].sum()),
                      "percentil_mediano": suyos["percentil_nota"].median(),
                      "de_campo_en_el_ranking": de_campo,
                      "en_el_tercio_superior": int(suyos["en_el_tercio_superior"].eq(True).sum()),
                      **{f"tercio_superior_{referencia}":
                         int(suyos[f"tercio_superior_{referencia}"].eq(True).sum())
                         for referencia in REFERENCIAS.values()},
                      "tercio_superior_al_azar": de_campo / 3.0})
    return pd.DataFrame(filas)
