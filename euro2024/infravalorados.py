"""Infravalorados: jugadores que valian menos de lo normal antes del torneo y rindieron
en el.

"Infravalorado" se usa aqui como en la analitica de fichajes: un jugador cuyo valor de
mercado esta por debajo de lo que estima un modelo. No afirma que el mercado se
equivocara: dice que valia poco para su perfil y que su torneo fue bueno.

Datos economicos: solo hay valores de mercado de Transfermarkt, que son estimaciones de esa
comunidad. No hay traspasos, salarios ni contratos, asi que nada de esto mide el coste de
fichar a nadie.

Un tope de valor unico no sirve: 15 millones es poco para un extremo de una gran liga y
mucho para un central de una liga pequena. Lo que se compara es el valor de cada jugador
antes del torneo con su valor esperado: lo que valia entonces un jugador de campo de su
edad, su puesto y su liga. Sale de una regresion del logaritmo del valor sobre la edad, la
edad al cuadrado, el puesto y la liga, estimada con los jugadores de campo del torneo que
tienen una valoracion reciente. Al estimarse sobre el logaritmo, el valor esperado es el
valor tipico (la mediana) de un jugador asi, no la media. La nota no entra en la
regresion: el valor esperado no sabe como jugo nadie el torneo.

La liga entra de dos formas, y hay que ser barato con las dos:

- separada (`nivel_de_liga`): cada una de las cinco grandes por su cuenta, las cinco medias
  juntas, las segundas divisiones, las ligas que la fuente no sigue y el resto de primeras.
  Es la que mejor explica el valor;
- agrupada (`nivel_agrupado`): grandes, medias y resto. Con ella un jugador de la
  Bundesliga se compara tambien con los de la Premier, que valen bastante mas, y parece
  barato sin serlo en su liga.

Quien solo es barato con una de las dos no entra en la lista: va aparte, como jugador que
depende de como se agrupen las ligas. La nacionalidad no entra en ninguna: explicaria mas
(un ingles vale mas que un georgiano igual de bueno), pero entonces dejaria de contar como
barato justo el jugador de una seleccion pequena.

Infravalorado es el jugador de campo del ranking, menor de 30 anos y con una valoracion
reciente, que valia dos tercios o menos de lo esperado y acabo en el tercio superior de su
puesto. Los porteros quedan fuera: son muy pocos para estimar su valor esperado. De cada
jugador del ranking se dice en que situacion esta (`situaciones`), entre o no, y junto a
los de la lista va en que parte de las replicas del remuestreo de partidos siguen en el
tercio superior (`prob_tercio_superior`, de `indice.permanencia`): varios estan ahi por
poco.

Salen pocos, y es lo esperable. Quien entra en el ranking es titular de su seleccion y
suele valer mas de lo esperado, porque el valor esperado se estima con todos los
convocados; y de los que si eran baratos, pocos acaban en el tercio superior: en este
torneo, ser barato fue de la mano de rendir menos. Con tan pocos jugadores eso describe lo
que paso; no dice que el mercado acierte.

El seguimiento (`seguimiento`) describe lo que cambio el valor de los de la lista y el de
los demas jugadores igual de baratos que no acabaron tan arriba. Quien era barato para su
perfil tiende a subir de todas formas (dos de cada tres lo hicieron), asi que subir no
dice nada por si solo; y con tan pocos jugadores en la lista la comparacion describe, no
prueba.

Lo que el valor esperado no ve: lesiones, contrato, minutos en el club ni lo atrasada que
este una valoracion.
"""
import numpy as np
import pandas as pd

from euro2024.mercado import REVISION, SEGUNDA, VALORES_DE_CONTROL

LIGAS_GRANDES = ("ES1", "GB1", "IT1", "L1", "FR1")
LIGAS_MEDIAS = {"TR1", "NL1", "PO1", "BE1", "SA1"}
MEDIA, NO_SEGUIDA, RESTO = "media", "no seguida", "resto"
# cada liga grande por separado; `SEGUNDA` es el valor que pone `mercado.corregir_liga`
NIVELES = (*LIGAS_GRANDES, MEDIA, SEGUNDA, NO_SEGUIDA, RESTO)
AGRUPADOS = ("grande", "media", "otra")
PUESTOS = ("Central", "Lateral", "Centrocampista", "Mediapunta/Extremo", "Delantero")
EDAD_MAXIMA = 30.0
TOPE = 2.0 / 3.0               # valor previo, como mucho, dos tercios del esperado
# situacion de cada jugador del ranking, de la primera que le corresponda
PORTERO = "Portero: sin modelo de valor"
SIN_VALORACION = "Sin valoración previa al torneo"
VALORACION_ANTIGUA = "Valoración anterior a mayo de 2024"
MAYOR = f"Tenía {EDAD_MAXIMA:.0f} años o más"
VALOR_NORMAL = "Valía lo normal o más"
SIN_TORNEO = "Valía poco, pero no acabó en el tercio superior de su puesto"
DEPENDE = "Depende de cómo se agrupen las ligas"
INFRAVALORADO = "Infravalorado"
CONTROLES = [REVISION, *VALORES_DE_CONTROL]     # los de la tabla de mercado
REACCION = VALORES_DE_CONTROL[0]                # el primer control: la reaccion al torneo
ULTIMO = VALORES_DE_CONTROL[-1]


def nivel_de_liga(liga):
    """Liga en la que jugaba antes del torneo, como entra en la regresion: cada una de las
    cinco grandes, "media" (otras cinco), "segunda", "no seguida" (la fuente no la sigue y
    la liga viene vacia) o "resto" (las demas primeras divisiones)."""
    niveles = np.select([liga.isin(LIGAS_GRANDES), liga.isin(LIGAS_MEDIAS), liga.eq(SEGUNDA),
                         liga.isna()],
                        [liga.fillna(""), MEDIA, SEGUNDA, NO_SEGUIDA], default=RESTO)
    return pd.Series(niveles, index=liga.index)


def nivel_agrupado(liga):
    """La liga en tres grupos: las cinco grandes, cinco medias o cualquier otra (segundas
    divisiones y ligas que la fuente no sigue incluidas)."""
    return pd.Series(np.select([liga.isin(LIGAS_GRANDES), liga.isin(LIGAS_MEDIAS)],
                               AGRUPADOS[:2], default=AGRUPADOS[2]), index=liga.index)


def _variables(tabla, nivel="nivel_liga", con_valor=False):
    """Variables de las regresiones: edad, edad al cuadrado, puesto y liga (la columna
    `nivel`); con `con_valor`, tambien el logaritmo del valor previo."""
    columnas = {"constante": 1.0, "edad": tabla["edad"], "edad2": tabla["edad"] ** 2}
    for puesto in PUESTOS[1:]:
        columnas[puesto] = (tabla["grupo"] == puesto).astype(float)
    for valor in sorted(set(tabla[nivel]))[1:]:
        columnas[f"liga {valor}"] = (tabla[nivel] == valor).astype(float)
    if con_valor:
        columnas["valor"] = np.log(tabla["valor_previo"])
    return pd.DataFrame(columnas, index=tabla.index).to_numpy(dtype=float)


def _ajustar(variables, objetivo):
    """Regresion por minimos cuadrados: valores ajustados y parte explicada (R2)."""
    coeficientes, *_ = np.linalg.lstsq(variables, objetivo, rcond=None)
    ajustado = variables @ coeficientes
    explicado = 1.0 - ((objetivo - ajustado) ** 2).sum() / ((objetivo - objetivo.mean()) ** 2).sum()
    return ajustado, float(explicado)


def de_campo(jugadores, mercado):
    """Jugadores de campo del torneo con una valoracion reciente antes de el, con su liga
    separada y agrupada: la poblacion con la que se estiman las regresiones."""
    tabla = jugadores[["jugador_id", "grupo"]].merge(mercado, on="jugador_id")
    tabla = tabla[(tabla["grupo"] != "Portero") & tabla["valor_previo"].notna()
                  & ~tabla["valor_previo_antiguo"].eq(True)].copy()
    tabla["nivel_liga"] = nivel_de_liga(tabla["liga"])
    tabla["nivel_agrupado"] = nivel_agrupado(tabla["liga"])
    return tabla.reset_index(drop=True)


def valor_esperado(campo, nivel="nivel_liga"):
    """Valor tipico que tenia antes del torneo un jugador de esa edad, puesto y liga, y la
    parte de las diferencias de valor que explican esas tres cosas."""
    ajustado, explicado = _ajustar(_variables(campo, nivel),
                                   np.log(campo["valor_previo"].to_numpy()))
    return pd.Series(np.exp(ajustado), index=campo.index), explicado


def cambio_esperado(campo, hasta=ULTIMO, desde="valor_previo"):
    """Por cuanto cabia esperar que se multiplicara el valor de cada jugador entre `desde`
    y el control `hasta`, dadas su edad, su valor previo, su puesto y su liga. Vacio para
    quien no tiene los dos valores."""
    con_los_dos = campo[campo[hasta].notna() & campo[desde].notna()]
    cambio = np.log((con_los_dos[hasta] / con_los_dos[desde]).to_numpy())
    ajustado, _ = _ajustar(_variables(con_los_dos, con_valor=True), cambio)
    return pd.Series(np.exp(ajustado), index=con_los_dos.index).reindex(campo.index)


def situaciones(ranking, jugadores, mercado):
    """Una fila por jugador del ranking con su situacion economica: si es un infravalorado,
    si lo seria con una sola de las dos formas de agrupar las ligas, o por que no lo es.
    Quien tiene una valoracion reciente lleva su valor previo frente al esperado con las
    ligas separadas (`veces_lo_esperado`) y agrupadas (`veces_lo_esperado_agrupadas`), y lo
    que cambio su valor despues."""
    campo = de_campo(jugadores, mercado)
    for columna, nivel in (("", "nivel_liga"), ("_agrupadas", "nivel_agrupado")):
        esperado, _ = valor_esperado(campo, nivel)
        campo[f"valor_esperado{columna}"] = esperado
        campo[f"veces_lo_esperado{columna}"] = campo["valor_previo"] / esperado
    for control in (REACCION, ULTIMO):
        sufijo = control.removeprefix("valor_")
        campo[f"cambio_{sufijo}"] = campo[control] / campo["valor_previo"]
        campo[f"cambio_esperado_{sufijo}"] = cambio_esperado(campo, control)

    del_ranking = ranking[["jugador_id", "nombre", "equipo", "grupo", "puesto", "nota",
                           "nota_juego", "percentil_nota", "tercio_superior",
                           "prob_tercio_superior", "minutos"]]
    ficha = mercado[["jugador_id", "edad", "club", "liga", "valor_previo", "fecha_valor_previo",
                     "valor_previo_antiguo", *CONTROLES]]
    del_modelo = campo[["jugador_id", "nivel_liga", "valor_esperado", "veces_lo_esperado",
                        "veces_lo_esperado_agrupadas",
                        *(c for c in campo.columns if c.startswith("cambio_"))]]
    t = del_ranking.merge(ficha, on="jugador_id", how="left").merge(del_modelo, on="jugador_id",
                                                                   how="left")
    separadas = t["veces_lo_esperado"] <= TOPE
    agrupadas = t["veces_lo_esperado_agrupadas"] <= TOPE
    arriba = t["tercio_superior"].eq(True)
    t["situacion"] = np.select(
        [t["grupo"].eq("Portero"), t["valor_previo"].isna(), t["valor_previo_antiguo"].eq(True),
         t["edad"] >= EDAD_MAXIMA, ~(separadas | agrupadas), ~arriba, separadas & agrupadas],
        [PORTERO, SIN_VALORACION, VALORACION_ANTIGUA, MAYOR, VALOR_NORMAL, SIN_TORNEO,
         INFRAVALORADO], default=DEPENDE)
    orden = t["situacion"].map({INFRAVALORADO: 0, DEPENDE: 1}).fillna(2)
    t = (t.assign(_orden=orden).sort_values(["_orden", "veces_lo_esperado", "nombre"])
         .drop(columns="_orden").reset_index(drop=True))
    return t[["jugador_id", "nombre", "equipo", "grupo", "puesto", "nota", "nota_juego",
              "percentil_nota", "tercio_superior", "prob_tercio_superior", "minutos", "edad",
              "club", "liga", "nivel_liga", "valor_previo", "fecha_valor_previo",
              "valor_esperado", "veces_lo_esperado", "veces_lo_esperado_agrupadas", "situacion",
              *CONTROLES, *(c for c in t.columns if c.startswith("cambio_"))]]


def tabla(de_cada_jugador, situacion=INFRAVALORADO):
    """Los jugadores de `situaciones` que estan en una situacion: por defecto, los
    infravalorados; con `DEPENDE`, los que lo serian con una sola de las dos formas de
    agrupar las ligas."""
    return (de_cada_jugador[de_cada_jugador["situacion"] == situacion]
            .drop(columns="situacion").reset_index(drop=True))


def seguimiento(de_cada_jugador):
    """Descripcion de lo que cambio el valor de los infravalorados y el de los demas
    jugadores igual de baratos (menores de 30 anos, con dos tercios o menos del valor
    esperado con las dos agrupaciones de ligas) que no acabaron en el tercio superior de su
    puesto. Una fila por control: cuantos hay en cada grupo con valor en el y la mediana de
    lo que se multiplico su valor desde antes del torneo. La ultima fila mide solo lo que
    paso despues de la primera reaccion al torneo. Con tan pocos jugadores en la lista no
    es una prueba de nada: describe."""
    t = de_cada_jugador
    baratos = t[(t["situacion"].isin([INFRAVALORADO, SIN_TORNEO]))
                & (t["veces_lo_esperado"] <= TOPE) & (t["veces_lo_esperado_agrupadas"] <= TOPE)]
    en_la_lista = baratos["situacion"] == INFRAVALORADO
    tramos = [(control, "valor_previo") for control in VALORES_DE_CONTROL]
    tramos.append((ULTIMO, REACCION))
    filas = []
    for hasta, desde in tramos:
        cambio = (baratos[hasta] / baratos[desde]).dropna()
        suyos = cambio[en_la_lista.reindex(cambio.index)]
        resto = cambio[~en_la_lista.reindex(cambio.index)]
        filas.append({
            "desde": desde.removeprefix("valor_"), "hasta": hasta.removeprefix("valor_"),
            "infravalorados": len(suyos), "mediana_infravalorados": suyos.median(),
            "igual_de_baratos": len(resto), "mediana_igual_de_baratos": resto.median()})
    return pd.DataFrame(filas)
