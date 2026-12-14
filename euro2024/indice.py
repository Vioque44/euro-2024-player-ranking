"""Nota de rendimiento por puesto.

El proyecto valora lo que cada jugador hizo en este torneo, no lo bueno que es. La nota del
torneo, de 0 a 100, sale solo de sus 51 partidos y tiene dos partes:

- La nota del juego (`nota_juego`). Se suma lo que el jugador hizo en su puesto y cada
  metrica de la plantilla se convierte en su percentil entre los jugadores del ranking de
  ese puesto. En cada dimension de la plantilla (defensa, salida de balon...) se hace la
  media de los percentiles de sus metricas, y esa media se convierte a su vez en el
  percentil del jugador en la dimension: mejor que el X % de los de su puesto en defensa.
  La nota del juego es la media de esas notas de dimension con los pesos declarados. El
  segundo percentil hace que cada dimension pese lo que dice la plantilla: sin el, una
  dimension de cinco metricas poco relacionadas entre si varia mucho menos que una de dos y
  acaba contando la mitad de lo declarado.
- La participacion: el percentil, entre los jugadores de su puesto, de los partidos que
  jugo, contando de cada uno la parte que estuvo en el campo (`partidos_equivalentes`). Un
  partido entero vale 1 dure 90 minutos o 120, y todos valen lo mismo, sean de la fase de
  grupos o de una eliminatoria. El criterio del proyecto es premiar las dos cosas, el
  rendimiento y haber llegado lejos, porque llegar lejos obliga a jugar mas partidos y
  cada vez mas exigentes. Lo que se mide es la cantidad de partidos, no su dificultad:
  ninguna de las dos partes de la nota sabe contra quien se jugo.

La nota es la del juego con un 10 % de participacion (`PESO_PARTICIPACION`), y el ranking de
cada puesto, porteros incluidos, se ordena por ella. `percentil_nota` la traduce: mejor nota
que el X % de los de su puesto (percentil de punto medio: cuenta la mitad de los empates y
al propio jugador, asi que el primero de 30 tiene un 98,3 y no un 100).

No hay una escala fija de notable y excepcional: cada puesto reparte sus notas de forma
distinta. La unica etiqueta es estar en el tercio superior del puesto (`tercio_superior`),
y va con la parte de las replicas del remuestreo de partidos en que el jugador la conserva
(`prob_tercio_superior`). Los porteros no la llevan.

Lo que cuenta en el puesto de un jugador:

- Lo que hizo mientras lo ocupaba, y tambien los ratos sueltos en otro puesto: si en todo
  el torneo no llego a 90 minutos en ese otro puesto, sus minutos y sus acciones se suman
  al principal (`en_sus_puestos`). Asi no se pierde el gol que un mediapunta marco en el
  cuarto de hora que acabo de delantero. Desde 90 minutos, lo jugado en otro puesto va
  aparte (`otros_puestos`).
- Una metrica sin datos no cuenta: un porcentaje sin intentos (o con menos de los de
  `INTENTOS_MINIMOS`) se deja fuera y la dimension sale de las demas. Si una dimension se
  queda sin ninguna metrica, no hay nota.

Ademas:

- Sensibilidad: el puesto de cada jugador con otros dos repartos de pesos, sin la
  participacion (`puesto_juego`) y con el volumen con balon a igualdad de posesion
  (`puesto_posesion`, `ajuste.py`).
- Margen (`remuestrear`, `margenes`): cuanto se mueven la nota y el puesto de un jugador de
  cada puesto si se remuestrean sus partidos. Es una cifra por puesto, no por jugador.
- Parte efectiva de cada dimension (`partes_efectivas`): que parte de las diferencias
  entre jugadores sale de ella, que no es lo mismo que su peso.
- Nota por partido: la nota del juego de cada actuacion de 45 minutos o mas en un puesto.
  Es un dato para consultar; el ranking no sale de su media.
- Quien jugo y no entra en el ranking, con el motivo (`fuera_del_ranking`).
"""
import numpy as np
import pandas as pd

from euro2024 import ajuste
from euro2024.configuracion import (
    GRUPOS,
    MINUTOS_EN_EL_PUESTO,
    MINUTOS_MINIMOS,
    MINUTOS_PARA_LISTAR_PUESTO,
    PESO_PARTICIPACION,
)
from euro2024.jugadores import PORCENTAJES, como_cociente, derivadas, totales
from euro2024.plantillas import ESQUEMAS, PLANTILLAS, pesos_de_las_dimensiones, sentido

MINUTOS_PARTIDO = 45.0       # minutos minimos en el puesto para que una actuacion reciba nota
CUOTA_DE_PUESTO_CLARO = 0.6  # por debajo, el jugador reparte el torneo entre dos puestos
# Un minuto de menos por el ultimo decimal de una suma no deja a nadie fuera de un umbral.
HOLGURA = 1e-6
# Intentos minimos para que un porcentaje cuente en la nota: {metrica: intentos}. Sin
# entrada, basta con uno. Con menos de cinco, un 4 de 4 valdria mas que un 18 de 20. No es
# una garantia de fiabilidad: con los intentos que da un torneo, estos porcentajes apenas
# distinguen a un jugador de otro mas alla del azar. Y hay un escalon: quien tiene cinco
# intentos conserva un porcentaje que quien tiene cuatro pierde.
INTENTOS_MINIMOS = {"entrada_frente_regateado": 5, "exito_aereo": 5, "exito_regate": 5,
                    "xg_por_tiro": 5}
# Desde que percentil de la nota se esta en el tercio superior del puesto. Es la unica
# etiqueta que se da, y no a los porteros (`porteros.py`).
TERCIO_SUPERIOR = 100.0 * 2.0 / 3.0
# El percentil de la nota dentro del subrol solo se da si el subrol tiene bastantes jugadores.
JUGADORES_DE_UN_SUBROL = 8
# Remuestreo de partidos con el que se calcula el margen de cada puesto.
REPLICAS, SEMILLA = 400, 2026
# lo que sostiene la nota del portero, que se publica a su lado: son muchos menos datos que
# los de un jugador de campo (`porteros.py`). El margen de los goles evitados es lo que
# varian por puro azar los goles encajados en los tiros que recibio (`metricas`): un portero
# cuyos goles evitados no llegan a dos veces su margen no se distingue de uno medio.
DATOS_DEL_PORTERO = ["tiros_a_puerta_recibidos", "goles_evitados", "margen_goles_evitados"]
IDENTIDAD = ["jugador_id", "nombre", "equipo", "grupo", "subrol", "posicion", "cuota_grupo",
             "minutos", "minutos_suplente", "partidos"]
POCOS_MINUTOS = f"Menos de {MINUTOS_MINIMOS:.0f} minutos en el torneo"
POCO_EN_SU_PUESTO = (f"Menos de {MINUTOS_EN_EL_PUESTO:.0f} minutos en su puesto: repartió el "
                     "torneo entre varios")


def llega(minutos, umbral):
    """Los minutos alcanzan el umbral."""
    return minutos >= umbral - HOLGURA


def percentil(valores, referencia):
    """Percentil de cada valor dentro de `referencia` (0 a 100). Los empates cuentan la
    mitad, de modo que un valor igual a todos los demas queda en 50. Un valor vacio no tiene
    percentil, y los vacios de la referencia no cuentan."""
    ordenada = np.asarray(referencia, dtype=float)
    ordenada = np.sort(ordenada[~np.isnan(ordenada)])
    if len(ordenada) == 0:
        raise ValueError("no hay con quien comparar: la referencia del percentil esta vacia")
    v = np.asarray(valores, dtype=float)
    menores = np.searchsorted(ordenada, v, side="left")
    hasta = np.searchsorted(ordenada, v, side="right")
    return np.where(np.isnan(v), np.nan, (menores + hasta) / 2.0 / len(ordenada) * 100.0)


def metricas(grupo):
    return [metrica for _, _, lista in PLANTILLAS[grupo] for metrica in lista]


def puntuable(tabla, columna):
    """Valores de una metrica que se pueden comparar. Un porcentaje sin intentos viene
    vacio; con `INTENTOS_MINIMOS`, tambien se vacia el que tiene menos de los pedidos."""
    valores = tabla[columna].astype(float)
    minimo = INTENTOS_MINIMOS.get(columna)
    if minimo:
        intentos = tabla[PORCENTAJES[columna][1]].sum(axis=1)
        valores = valores.where(intentos >= minimo)
    return valores


def medidas(grupo, igualdad_de_posesion=False):
    """Columna y signo de cada metrica de la plantilla del puesto. Con
    `igualdad_de_posesion`, las de volumen con balon son sus versiones a igualdad de
    posesion (`ajuste.CON_BALON`)."""
    pares = []
    for metrica in metricas(grupo):
        columna, signo = sentido(metrica)
        otra = ajuste.a_igualdad_de_posesion(columna) if igualdad_de_posesion else None
        pares.append((otra or columna, signo))
    return pares


# --- la nota, con matrices -----------------------------------------------------------------
# Una fila por jugador y una columna por metrica de la plantilla, con el valor ya orientado:
# mas siempre es mejor. Todo lo que da una nota pasa por aqui, venga de una tabla de
# metricas (`_orientados`) o de totales remuestreados (`DesdeTotales`).

def _orientados(tabla, grupo, igualdad_de_posesion=False):
    """Los valores puntuables de la plantilla de una tabla de metricas, orientados."""
    return np.column_stack([signo * puntuable(tabla, columna).to_numpy()
                            for columna, signo in medidas(grupo, igualdad_de_posesion)])


def _percentiles(valores, referencia):
    """Percentil de cada columna de `valores` dentro de la misma columna de `referencia`.
    Vacio donde no hay valor o no hay con quien comparar."""
    puntos = np.full(valores.shape, np.nan)
    for columna in range(valores.shape[1]):
        if not np.isnan(referencia[:, columna]).all():
            puntos[:, columna] = percentil(valores[:, columna], referencia[:, columna])
    return puntos


def _medias_de_dimension(puntos, grupo):
    """Media, en cada dimension de la plantilla, de los percentiles de sus metricas con
    datos; vacia si no tiene ninguna."""
    medias, desde = [], 0
    for _, _, lista in PLANTILLAS[grupo]:
        suyos = puntos[:, desde:desde + len(lista)]
        cuantas = (~np.isnan(suyos)).sum(axis=1)
        medias.append(np.where(cuantas > 0, np.nansum(suyos, axis=1) / np.maximum(cuantas, 1),
                               np.nan))
        desde += len(lista)
    return np.column_stack(medias)


def _notas(valores, referencia, grupo):
    """Percentil de cada metrica y nota de cada dimension (el percentil, entre los de
    `referencia`, de la media de los percentiles de sus metricas) de cada fila de `valores`.
    Las dos matrices van orientadas."""
    puntos = _percentiles(valores, referencia)
    medias = _medias_de_dimension(puntos, grupo)
    de_referencia = medias if valores is referencia else _medias_de_dimension(
        _percentiles(referencia, referencia), grupo)
    return puntos, _percentiles(medias, de_referencia)


class DesdeTotales:
    """Los valores orientados de la plantilla de un puesto calculados desde una matriz de
    totales (una fila por jugador, una columna por cada una de `columnas`), sin pasar por
    `jugadores.derivadas`. Da lo mismo que `_orientados` sobre las metricas de esos totales;
    existe para puntuar miles de tablas seguidas (remuestreos y trozos del torneo)."""

    def __init__(self, grupo, columnas, igualdad_de_posesion=False):
        lugar = {columna: i for i, columna in enumerate(columnas)}
        del_puesto = medidas(grupo, igualdad_de_posesion)
        self.numerador = np.zeros((len(columnas), len(del_puesto)))
        self.denominador = np.zeros((len(columnas), len(del_puesto)))
        self.factor = np.zeros(len(del_puesto))
        self.minimo = np.zeros(len(del_puesto))
        for j, (metrica, signo) in enumerate(del_puesto):
            suman, restan, denominador, factor = como_cociente(metrica)
            for columna in suman:
                self.numerador[lugar[columna], j] += 1.0
            for columna in restan:
                self.numerador[lugar[columna], j] -= 1.0
            for columna in denominador:
                self.denominador[lugar[columna], j] += 1.0
            self.factor[j] = signo * factor
            self.minimo[j] = INTENTOS_MINIMOS.get(metrica, 0)

    def __call__(self, totales):
        numerador, denominador = totales @ self.numerador, totales @ self.denominador
        con_datos = (denominador > 0) & (denominador >= self.minimo)
        return np.where(con_datos, numerador / np.where(con_datos, denominador, 1.0),
                        np.nan) * self.factor


def puntuar(valores, referencia, grupo, igualdad_de_posesion=False):
    """Percentil de cada fila de `valores` en cada metrica de la plantilla del grupo,
    frente a los valores de `referencia` y ya orientado: 100 siempre es lo mejor. Vacio
    donde la metrica no tiene datos."""
    puntos = _percentiles(_orientados(valores, grupo, igualdad_de_posesion),
                          _orientados(referencia, grupo, igualdad_de_posesion))
    return pd.DataFrame(puntos, index=valores.index,
                        columns=[sentido(metrica)[0] for metrica in metricas(grupo)])


def notas_de_dimension(valores, referencia, grupo, igualdad_de_posesion=False):
    """Nota de cada fila de `valores` en cada dimension: el percentil, entre los de
    `referencia`, de la media de los percentiles de sus metricas. Devuelve tambien esos
    percentiles de las metricas."""
    suyos = _orientados(valores, grupo, igualdad_de_posesion)
    de_referencia = suyos if valores is referencia else _orientados(referencia, grupo,
                                                                    igualdad_de_posesion)
    puntos, notas = _notas(suyos, de_referencia, grupo)
    return (pd.DataFrame(notas, index=valores.index,
                         columns=[dimension for dimension, _, _ in PLANTILLAS[grupo]]),
            pd.DataFrame(puntos, index=valores.index,
                         columns=[sentido(metrica)[0] for metrica in metricas(grupo)]))


def valorar(valores, referencia, grupo, igualdad_de_posesion=False):
    """Nota del juego (con cada reparto de pesos) y nota de cada dimension de cada fila de
    `valores`, comparada con `referencia`. Sin nota en alguna dimension no hay nota."""
    dimensiones, _ = notas_de_dimension(valores, referencia, grupo, igualdad_de_posesion)
    tabla = pd.DataFrame(index=valores.index)
    for esquema in ESQUEMAS:
        pesos = pesos_de_las_dimensiones(grupo, esquema)
        nombre = "nota" if esquema == ESQUEMAS[0] else f"nota_{esquema}"
        tabla[nombre] = dimensiones[pesos.index].to_numpy() @ pesos.to_numpy()
    return tabla.join(dimensiones)


def en_sus_puestos(jugadores, jugador_partido):
    """La tabla por jugador, partido y puesto con los ratos sueltos sumados al puesto
    principal: lo que un jugador hizo en un puesto en el que no llego a 90 minutos en todo
    el torneo pasa a contar, con sus minutos, en su puesto principal."""
    principal = jugador_partido["jugador_id"].map(jugadores.set_index("jugador_id")["grupo"])
    en_el_puesto = jugador_partido.groupby(["jugador_id", "grupo"])["minutos"].transform("sum")
    suelto = (principal.notna() & jugador_partido["grupo"].ne(principal)
              & ~llega(en_el_puesto, MINUTOS_PARA_LISTAR_PUESTO))
    return jugador_partido.assign(grupo=jugador_partido["grupo"].mask(suelto, principal))


def por_puesto(jugadores, jugador_partido):
    """Totales y metricas de cada jugador en cada puesto (`en_sus_puestos`)."""
    return derivadas(totales(en_sus_puestos(jugadores, jugador_partido),
                             por=("jugador_id", "grupo")))


def en_su_puesto(jugadores, jugador_partido):
    """Cada jugador con sus totales y metricas en su puesto principal."""
    suyo = por_puesto(jugadores, jugador_partido).drop(columns="minutos_suplente").rename(
        columns={"minutos": "minutos_puesto", "partidos": "partidos_puesto"})
    return jugadores[IDENTIDAD].merge(suyo, on=["jugador_id", "grupo"])


def _elegibles(en_puesto, minutos_minimos, minutos_puesto):
    return en_puesto[llega(en_puesto["minutos"], minutos_minimos)
                     & llega(en_puesto["minutos_puesto"], minutos_puesto)].reset_index(drop=True)


def elegibles(jugadores, jugador_partido, minutos_minimos=MINUTOS_MINIMOS,
              minutos_puesto=MINUTOS_EN_EL_PUESTO):
    """Jugadores del ranking, con sus totales y metricas en su puesto principal: los que
    jugaron lo suficiente en el torneo y, dentro de el, en el puesto en que se les valora."""
    return _elegibles(en_su_puesto(jugadores, jugador_partido), minutos_minimos, minutos_puesto)


def fuera_del_ranking(jugadores, jugador_partido, minutos_minimos=MINUTOS_MINIMOS):
    """Quien jugo en el torneo y no entra en el ranking, con sus minutos y el motivo."""
    todos = en_su_puesto(jugadores, jugador_partido)
    del_ranking = _elegibles(todos, minutos_minimos, MINUTOS_EN_EL_PUESTO)
    fuera = todos.loc[~todos["jugador_id"].isin(del_ranking["jugador_id"]),
                      IDENTIDAD + ["minutos_puesto"]]
    motivo = np.where(llega(fuera["minutos"], minutos_minimos), POCO_EN_SU_PUESTO, POCOS_MINUTOS)
    return (fuera.assign(motivo=motivo).sort_values(["minutos", "nombre"], ascending=[False, True])
            .reset_index(drop=True))


def _por_partido_en_su_puesto(jugadores, jugador_partido, quienes):
    """Lo que hizo en su puesto, partido a partido, cada jugador de `quienes` (jugador_id y
    grupo): una fila por jugador y partido, ordenadas por jugador."""
    en_puesto = en_sus_puestos(jugadores, jugador_partido).merge(
        quienes[["jugador_id", "grupo"]], on=["jugador_id", "grupo"])
    numericas = [c for c in en_puesto.select_dtypes("number").columns
                 if c not in ("partido_id", "jugador_id", "temporada", "competicion")]
    return (en_puesto.groupby(["jugador_id", "grupo", "partido_id"], as_index=False)[numericas]
            .sum().sort_values(["jugador_id", "partido_id"]).drop(columns="partido_id")
            .reset_index(drop=True))


def _columnas_de_la_plantilla(grupo):
    """Columnas de totales de las que salen las metricas de la plantilla de un puesto."""
    nombres = {"minutos"}
    for metrica, _ in medidas(grupo):
        suman, restan, denominador, _ = como_cociente(metrica)
        nombres.update(suman, restan, denominador)
    return sorted(nombres)


def _matriz(suyas, grupo):
    """Lo que hicieron partido a partido los jugadores de un puesto (la tabla de
    `_por_partido_en_su_puesto`), como matriz con las columnas de su plantilla: la matriz,
    sus columnas, el jugador de cada fila y la fila en que empieza cada jugador."""
    del_grupo = suyas[suyas["grupo"] == grupo]
    columnas = _columnas_de_la_plantilla(grupo)
    jugador = del_grupo["jugador_id"].to_numpy()
    comienzos = np.flatnonzero(np.r_[True, jugador[1:] != jugador[:-1]]) if len(jugador) else (
        np.array([], dtype=int))
    return del_grupo[columnas].to_numpy(dtype=float), columnas, jugador, comienzos


def _nota_del_juego(valores, referencia, grupo):
    """Nota del juego de cada fila de una matriz de valores orientados, con los pesos del
    perfil."""
    _, dimensiones = _notas(valores, referencia, grupo)
    return dimensiones @ pesos_de_las_dimensiones(grupo).to_numpy()


COLUMNAS_DEL_DETALLE = ["jugador_id", "nombre", "equipo", "grupo", "dimension",
                        "peso_dimension", "nota_dimension", "puntos_dimension", "metrica",
                        "mas_es_mejor", "valor", "intentos", "percentil"]


def detalle(jugadores, jugador_partido, quienes=None, minutos_minimos=MINUTOS_MINIMOS):
    """De donde sale la nota del juego: una fila por jugador y metrica de la plantilla de
    su puesto, con el valor de la metrica y su percentil entre los jugadores del ranking del
    puesto (100 siempre es lo mejor; vacio si la metrica no cuenta para el). Si la metrica
    es un porcentaje, `intentos` dice sobre cuantos se calcula: con pocos, o sin ninguno,
    es por lo que no cuenta. Cada fila repite lo de su dimension: su peso, la nota del
    jugador en ella y los puntos que aporta (peso por nota). Los puntos de las dimensiones
    de un jugador suman su nota del juego. Por defecto, de los jugadores del ranking; con
    `quienes`, de esos jugadores, cada uno en su puesto principal."""
    todos = en_su_puesto(jugadores, jugador_partido)
    del_ranking = _elegibles(todos, minutos_minimos, MINUTOS_EN_EL_PUESTO)
    tabla = del_ranking if quienes is None else todos[todos["jugador_id"].isin(quienes)]
    partes = []
    for grupo in GRUPOS:
        sub = tabla[tabla["grupo"] == grupo].sort_values("nombre").reset_index(drop=True)
        if sub.empty:
            continue
        referencia = del_ranking[del_ranking["grupo"] == grupo]
        dimensiones, puntos = notas_de_dimension(sub, referencia, grupo)
        pesos = pesos_de_las_dimensiones(grupo)
        lineas = []
        for dimension, _, lista in PLANTILLAS[grupo]:
            for metrica in lista:
                columna, signo = sentido(metrica)
                intentos = (sub[PORCENTAJES[columna][1]].sum(axis=1)
                            if columna in PORCENTAJES else np.nan)
                lineas.append(sub[["jugador_id", "nombre", "equipo", "grupo"]].assign(
                    dimension=dimension, peso_dimension=pesos[dimension],
                    nota_dimension=dimensiones[dimension],
                    puntos_dimension=pesos[dimension] * dimensiones[dimension],
                    metrica=columna, mas_es_mejor=signo > 0, valor=sub[columna],
                    intentos=intentos, percentil=puntos[columna]))
        # las metricas de cada jugador, seguidas y en el orden de la plantilla
        partes.append(pd.concat(lineas).sort_index(kind="stable"))
    if not partes:
        return pd.DataFrame(columns=COLUMNAS_DEL_DETALLE)
    return pd.concat(partes, ignore_index=True)


def otros_puestos(jugadores, jugador_partido, referencias, minutos_minimos=MINUTOS_MINIMOS):
    """Lo que jugo cada jugador con minutos suficientes en el torneo fuera de su puesto
    principal: minutos y partidos desde 90 minutos en el puesto, y la nota del juego (frente
    a los jugadores del ranking de ese puesto) desde 180. Con menos, una nota seria casi
    toda ruido: es un partido y un rival. Lo jugado en un puesto durante menos de 90 minutos
    no sale aqui: esta sumado al puesto principal."""
    con_minutos = jugadores.loc[llega(jugadores["minutos"], minutos_minimos),
                                ["jugador_id", "nombre", "equipo", "grupo"]].rename(
        columns={"grupo": "grupo_principal"})
    puestos = por_puesto(jugadores, jugador_partido).merge(con_minutos, on="jugador_id")
    puestos = puestos[puestos["grupo"] != puestos["grupo_principal"]]
    partes = []
    for grupo, sub in puestos.groupby("grupo"):
        sub = sub.reset_index(drop=True)
        notas = valorar(sub, referencias[grupo], grupo)["nota"]
        partes.append(sub[["jugador_id", "nombre", "equipo", "grupo_principal", "grupo",
                           "minutos", "partidos"]]
                      .assign(nota_juego=notas.where(llega(sub["minutos"],
                                                           MINUTOS_EN_EL_PUESTO))))
    columnas = ["jugador_id", "nombre", "equipo", "grupo_principal", "grupo", "minutos",
                "partidos", "nota_juego"]
    tabla = pd.concat(partes, ignore_index=True) if partes else pd.DataFrame(columns=columnas)
    return tabla.sort_values(["nombre", "minutos"], ascending=[True, False]).reset_index(
        drop=True)


def notas_por_partido(jugador_partido):
    """Nota de cada actuacion de 45 minutos o mas, frente a las demas actuaciones del
    mismo puesto en el torneo. Es un dato para consultar: no entra en el ranking. Una
    actuacion sin datos en alguna dimension no tiene nota: la del portero al que no le
    tiraron a puerta."""
    actuaciones = derivadas(jugador_partido[llega(jugador_partido["minutos"], MINUTOS_PARTIDO)])
    partes = []
    for grupo in GRUPOS:
        sub = actuaciones[actuaciones["grupo"] == grupo]
        if sub.empty:
            continue
        partes.append(sub[["partido_id", "jugador_id", "equipo", "grupo", "minutos"]]
                      .join(valorar(sub, sub, grupo)[["nota", *pesos_de_las_dimensiones(grupo).index]]))
    if not partes:
        dimensiones = [d for grupo in GRUPOS for d, _, _ in PLANTILLAS[grupo]]
        return pd.DataFrame(columns=["partido_id", "jugador_id", "equipo", "grupo", "minutos",
                                     "nota", *dict.fromkeys(dimensiones)])
    return pd.concat(partes, ignore_index=True).dropna(subset=["nota"]).reset_index(drop=True)


def _puesto(valores, grupos, desempate):
    """Puesto de cada jugador dentro de su grupo, de mayor a menor valor. Con percentiles
    dos notas pueden coincidir: el empate lo gana quien tiene mas `desempate`."""
    orden = pd.DataFrame({"grupo": grupos, "valor": valores.round(6), "desempate": desempate})
    orden = orden.sort_values(["valor", "desempate"], ascending=False)
    return (orden.groupby("grupo").cumcount() + 1).reindex(valores.index)


def partidos_equivalentes(jugador_partido):
    """Partidos que jugo cada jugador, contando de cada uno la parte que estuvo en el campo:
    sus minutos entre lo que duro el partido, que es lo que jugo quien mas jugo en el. Un
    partido entero vale 1 tenga o no prorroga, asi que ganar en 90 minutos no cuenta menos
    que necesitar 120."""
    del_jugador = jugador_partido.groupby(["partido_id", "jugador_id"])["minutos"].sum()
    del_partido = del_jugador.groupby("partido_id").transform("max")
    # se redondea para que dos jugadores con los mismos partidos empaten de verdad
    return (del_jugador / del_partido).groupby("jugador_id").sum().round(6)


def con_participacion(nota_juego, participacion, peso=PESO_PARTICIPACION):
    """Nota del ranking: la del juego con una parte de participacion."""
    return (1.0 - peso) * nota_juego + peso * participacion


def _percentil_en_el_subrol(ranking):
    """Percentil de la nota entre los jugadores del mismo puesto y subrol, si son
    bastantes para compararse entre ellos y el subrol no es el puesto entero."""
    claves = [ranking["grupo"], ranking["subrol"]]
    dentro = ranking.groupby(claves)["nota"].transform(lambda notas: percentil(notas, notas))
    cuantos = ranking.groupby(claves)["nota"].transform("size")
    del_puesto = ranking.groupby("grupo")["nota"].transform("size")
    return dentro.where((cuantos >= JUGADORES_DE_UN_SUBROL) & (cuantos < del_puesto))


def partes_efectivas(ranking):
    """Que parte de las diferencias de nota del juego entre los jugadores de cada puesto
    sale de cada dimension: peso por covarianza de la dimension con la nota del juego,
    entre la varianza de la nota del juego. Las partes de un puesto suman 1.

    No coincide con el peso declarado, y no tiene por que: el peso dice cuanto vale un punto
    de la dimension en la nota; la parte efectiva depende ademas de dos cosas. Una es
    aritmetica: con dimensiones sin relacion entre si, cada una explica su peso al cuadrado
    entre la suma de los cuadrados, asi que la que pesa mas de la mitad explica bastante mas
    que su peso (un 55 % explicaria el 81 %). La otra es como se relacionan las dimensiones:
    la que va al reves que las demas (en los centrocampistas, la creacion y llegada frente a
    la recuperacion) se compensa con ellas y decide menos el orden."""
    filas = []
    for grupo in GRUPOS:
        sub = ranking[ranking["grupo"] == grupo]
        if len(sub) < 2:
            continue
        juego = sub["nota_juego"].to_numpy()
        for dimension, peso in pesos_de_las_dimensiones(grupo).items():
            covarianza = np.cov(sub[dimension].to_numpy(), juego, ddof=0)[0, 1]
            filas.append({"grupo": grupo, "dimension": dimension,
                          "parte_efectiva": peso * covarianza / juego.var(ddof=0)})
    return pd.DataFrame(filas, columns=["grupo", "dimension", "parte_efectiva"])


def calcular(jugadores, jugador_partido, minutos_minimos=MINUTOS_MINIMOS,
             peso_participacion=PESO_PARTICIPACION, replicas=REPLICAS):
    """Ranking del torneo.

    - `jugadores`: tabla de jugadores del torneo, con su puesto principal.
    - `jugador_partido`: lo que hizo cada uno en cada partido y cada puesto.
    - `replicas`: las del remuestreo de partidos con el que se mide cuanto aguanta la
      etiqueta de tercio superior (`permanencia`).

    Devuelve el ranking, las notas por partido y lo que jugo cada jugador fuera de su
    puesto principal."""
    if not jugadores["jugador_id"].is_unique:
        raise ValueError("la tabla de jugadores tiene que tener una fila por jugador")
    del_ranking = elegibles(jugadores, jugador_partido, minutos_minimos)
    jugados = partidos_equivalentes(jugador_partido)
    partes, referencias = [], {}
    for grupo in GRUPOS:
        referencia = del_ranking[del_ranking["grupo"] == grupo].reset_index(drop=True)
        referencias[grupo] = referencia
        if referencia.empty:            # un puesto sin nadie en el ranking no tiene filas
            continue
        juego = valorar(referencia, referencia, grupo).rename(columns={"nota": "nota_juego"})
        a_igualdad = valorar(referencia, referencia, grupo, igualdad_de_posesion=True)["nota"]
        # todos sus partidos del torneo, no solo lo jugado en el puesto
        equivalentes = referencia["jugador_id"].map(jugados)
        parte = (referencia[IDENTIDAD + ["minutos_puesto", "partidos_puesto", "posesion"]]
                 .assign(partidos_equivalentes=equivalentes,
                         participacion=percentil(equivalentes, equivalentes),
                         nota_posesion=a_igualdad).join(juego))
        if grupo == "Portero":
            del_portero = referencia.assign(
                margen_goles_evitados=np.sqrt(referencia["varianza_paradas"]))
            parte = parte.join(del_portero[DATOS_DEL_PORTERO])
        partes.append(parte)
    ranking = pd.concat(partes, ignore_index=True)
    # quien jugo en su puesto menos de lo que se pide en total tiene una muestra corta, y
    # quien paso en el menos del 60 % de su tiempo reparte el torneo entre dos puestos: su
    # puesto principal se decide por pocos minutos (lo jugado en el otro esta en
    # `otros_puestos`)
    ranking["muestra_corta"] = ~llega(ranking["minutos_puesto"], minutos_minimos)
    ranking["puesto_repartido"] = ranking["cuota_grupo"] < CUOTA_DE_PUESTO_CLARO

    ranking["nota"] = con_participacion(ranking["nota_juego"], ranking["participacion"],
                                        peso_participacion)
    # si dos notas coinciden, va delante quien tiene mejor nota del juego
    ranking["puesto"] = _puesto(ranking["nota"], ranking["grupo"], ranking["nota_juego"])
    # "mejor nota que el X % de los de su puesto", y que el X % de los de su subrol
    ranking["percentil_nota"] = ranking.groupby("grupo")["nota"].transform(
        lambda notas: percentil(notas, notas))
    ranking["percentil_nota_subrol"] = _percentil_en_el_subrol(ranking)
    # el puesto que tendria sin contar los partidos jugados, con los otros dos repartos de
    # pesos y con el volumen con balon a igualdad de posesion
    ranking["puesto_juego"] = _puesto(ranking["nota_juego"], ranking["grupo"],
                                      ranking["participacion"])
    for nombre in [*ESQUEMAS[1:], "posesion"]:
        juego = ranking.pop(f"nota_{nombre}")
        con_otra_nota = con_participacion(juego, ranking["participacion"], peso_participacion)
        ranking[f"puesto_{nombre}"] = _puesto(con_otra_nota, ranking["grupo"], juego)
    # la etiqueta, y en que parte de las replicas del remuestreo de partidos la conserva.
    # Los porteros no la llevan: su orden no se distingue del azar
    de_campo = ranking["grupo"].ne("Portero")
    sigue = permanencia(remuestrear(jugadores, jugador_partido, ranking, replicas,
                                    peso_participacion=peso_participacion))
    ranking["tercio_superior"] = (ranking["percentil_nota"] >= TERCIO_SUPERIOR).where(de_campo)
    ranking["prob_tercio_superior"] = ranking["jugador_id"].map(sigue).where(de_campo)
    orden = pd.Categorical(ranking["grupo"], categories=GRUPOS, ordered=True)
    ranking = (ranking.assign(_orden=orden).sort_values(["_orden", "puesto", "nombre"])
               .drop(columns="_orden").reset_index(drop=True))
    primeras = ["jugador_id", "nombre", "equipo", "grupo", "subrol", "puesto", "nota",
                "percentil_nota", "tercio_superior", "prob_tercio_superior", "nota_juego",
                "participacion", "partidos_equivalentes", "minutos", "minutos_puesto",
                "minutos_suplente"]
    ranking = ranking[primeras + [c for c in ranking.columns if c not in primeras]]

    nombres = jugadores[["jugador_id", "nombre"]]
    notas = notas_por_partido(jugador_partido).merge(nombres, on="jugador_id")
    return ranking, notas, otros_puestos(jugadores, jugador_partido, referencias,
                                         minutos_minimos)


# --- margen de cada puesto ---------------------------------------------------------------

def _remuestreados(matriz, comienzos, generador):
    """Totales de cada jugador con sus partidos remuestreados con reposicion: tantos
    partidos como jugo, elegidos al azar entre los suyos."""
    cuantos = np.diff(np.r_[comienzos, len(matriz)])
    veces = np.concatenate([generador.multinomial(n, np.full(n, 1.0 / n)) for n in cuantos])
    return np.add.reduceat(matriz * veces[:, None], comienzos, axis=0)


def _orden(nota, desempate):
    """Puesto de cada jugador de un grupo, como `_puesto`, con vectores."""
    puesto = np.empty(len(nota), dtype=int)
    puesto[np.lexsort((-desempate, -np.round(nota, 6)))] = np.arange(1, len(nota) + 1)
    return puesto


def remuestrear(jugadores, jugador_partido, ranking, replicas=REPLICAS, semilla=SEMILLA,
                peso_participacion=PESO_PARTICIPACION):
    """Lo que habria salido si los partidos hubieran sido otros. En cada replica se
    remuestrean con reposicion los partidos de cada jugador del ranking (lo que hizo en su
    puesto en cada uno), se recalculan todas las notas del juego frente a los demas
    jugadores remuestreados y, con la participacion que tuvo, la nota y el puesto.

    Devuelve, por puesto, los jugadores (en el orden de las columnas) y dos matrices de
    replicas por jugadores: la nota y el puesto."""
    del_ranking = ranking[["jugador_id", "grupo", "participacion", "puesto"]]
    suyas = _por_partido_en_su_puesto(jugadores, jugador_partido, del_ranking)
    ficha = del_ranking.set_index("jugador_id")
    generador = np.random.default_rng(semilla)
    grupos = []
    for grupo in GRUPOS:
        matriz, columnas, jugador, comienzos = _matriz(suyas, grupo)
        if len(matriz):
            grupos.append((grupo, matriz, comienzos, DesdeTotales(grupo, columnas),
                           ficha.loc[jugador[comienzos]]))
    notas = {grupo: [] for grupo, *_ in grupos}
    puestos = {grupo: [] for grupo, *_ in grupos}
    for _ in range(replicas):
        for grupo, matriz, comienzos, valores, suyos in grupos:
            orientados = valores(_remuestreados(matriz, comienzos, generador))
            juego = _nota_del_juego(orientados, orientados, grupo)
            nota = con_participacion(juego, suyos["participacion"].to_numpy(),
                                     peso_participacion)
            notas[grupo].append(nota)
            # quien se queda sin nota en la replica va el ultimo
            puestos[grupo].append(_orden(np.nan_to_num(nota, nan=-1.0),
                                         np.nan_to_num(juego, nan=-1.0)))
    return {grupo: (suyos, np.array(notas[grupo]), np.array(puestos[grupo]))
            for grupo, _, _, _, suyos in grupos}


def en_el_tercio_superior(puesto, jugadores_del_puesto):
    """El puesto esta en el tercio superior de los de su grupo: su percentil de la nota es
    de dos tercios o mas."""
    return 100.0 * (jugadores_del_puesto - puesto + 0.5) / jugadores_del_puesto >= TERCIO_SUPERIOR


def permanencia(remuestreo):
    """En que parte de las replicas del remuestreo sigue cada jugador en el tercio superior
    de su puesto. Dice cuanto aguanta la etiqueta: un jugador puede estar en el tercio
    superior por muy poco."""
    partes = [pd.Series(en_el_tercio_superior(de_puestos, len(suyos)).mean(axis=0),
                        index=suyos.index)
              for suyos, _, de_puestos in remuestreo.values()]
    return pd.concat(partes) if partes else pd.Series(dtype=float)


def margenes(remuestreo):
    """Cuanto se mueven la nota y el puesto en el remuestreo de partidos (`remuestrear`).
    Una fila por puesto:

    - `margen_nota` y `margen_puesto`: la mitad del intervalo que contiene el 90 % de las
      replicas, en la mediana de los jugadores del puesto. Dos jugadores separados por menos
      que eso no se distinguen.
    - `primero_se_mantiene`: en que parte de las replicas sigue primero el primero del
      ranking.
    - `tres_primeros_se_mantienen`: lo mismo para seguir entre los tres primeros, en la
      media de los tres.
    """
    def medio_intervalo(replicas_por_jugador):
        # una replica puede dejar a un jugador sin nota: un portero sin tiros a puerta
        return (np.nanquantile(replicas_por_jugador, 0.95, axis=0)
                - np.nanquantile(replicas_por_jugador, 0.05, axis=0)) / 2.0

    filas = []
    for grupo, (suyos, de_notas, de_puestos) in remuestreo.items():
        primeros = np.argsort(suyos["puesto"].to_numpy())[:3]
        filas.append({
            "grupo": grupo, "jugadores": len(suyos),
            "margen_nota": float(np.median(medio_intervalo(de_notas))),
            "margen_puesto": float(np.median(medio_intervalo(de_puestos))),
            "primero_se_mantiene": float((de_puestos[:, primeros[0]] == 1).mean()),
            "tres_primeros_se_mantienen": float((de_puestos[:, primeros] <= 3).mean())})
    return pd.DataFrame(filas)
