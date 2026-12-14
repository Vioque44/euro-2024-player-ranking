"""Plantillas del indice: que se mira en cada puesto y cuanto pesa.

No existe una tabla de pesos estandar en la industria: los proveedores que dan una nota
unica no publican sus pesos, y los que publican su metodo (Hudl Statsbomb, Driblab,
TransferRoom) dan listas de metricas por puesto. Aprender los pesos de los resultados
tampoco sirve con estos datos: la relacion de cada metrica con ganar esta dominada por la
posesion y el nivel del equipo. Por eso los pesos son un perfil declarado:

- Las metricas de cada puesto salen de las plantillas publicadas por esos tres proveedores
  que se pueden calcular con eventos abiertos, agrupadas en dimensiones (lo que se le pide
  al puesto). De cada pareja de metricas que miden casi lo mismo se conserva una, salvo
  cuando la pareja forma una dimension por si sola.
- Cada dimension tiene un peso declarado, que es un juicio futbolistico, no un resultado
  de los datos.
- Dentro de una dimension, todas las metricas cuentan lo mismo.

Como un perfil declarado es discutible, el ranking se publica tambien con otros dos
repartos (`ESQUEMAS`) para que se vea cuanto cambia cada jugador.

Una metrica con signo negativo cuenta al reves: menos es mejor.
"""
import pandas as pd

# (dimension, peso en %, [metricas]); un "-" delante de la metrica invierte su sentido
PLANTILLAS = {
    # Las metricas del portero estan elegidas para que hablen de el y no de cuanto atacan a
    # su equipo ni de como juega su seleccion (`porteros.py`).
    "Portero": [
        ("Paradas", 60, ["goles_evitados_por_tiro"]),
        ("Dominio del area", 15, ["balones_altos_cortados", "salidas_achiques_90"]),
        ("Juego con el pie", 25, ["pases_sobre_lo_esperado"]),
    ],
    "Central": [
        ("Defensa", 40, ["entradas_intercepciones_aj_90", "entrada_frente_regateado",
                         "despejes_aj_90", "bloqueos_aj_90", "-faltas_cometidas_90"]),
        ("Juego aereo", 20, ["aereos_ganados_90", "exito_aereo"]),
        ("Salida de balon", 40, ["precision_pase", "pases_progresivos_90",
                                 "pases_largos_completados_90",
                                 "conducciones_progresivas_90"]),
    ],
    "Lateral": [
        ("Defensa", 35, ["entradas_intercepciones_aj_90", "entrada_frente_regateado",
                         "recuperaciones_presion_90", "exito_aereo"]),
        ("Progresion", 30, ["pases_progresivos_90", "conducciones_progresivas_90",
                            "progresiones_ultimo_tercio_90", "xg_elaboracion_90"]),
        ("Creacion", 25, ["xa_juego_90", "entradas_al_area_90", "centros_completados_90",
                          "regates_completados_90"]),
        ("Seguridad con balon", 10, ["precision_pase", "-perdidas_90"]),
    ],
    "Centrocampista": [
        ("Recuperacion", 30, ["entradas_intercepciones_aj_90",
                              "recuperaciones_presion_90", "entrada_frente_regateado"]),
        ("Seguridad con balon", 15, ["precision_pase", "precision_pase_presion",
                                     "-perdidas_90"]),
        ("Progresion", 35, ["pases_progresivos_90", "conducciones_progresivas_90",
                            "xg_elaboracion_90", "regates_completados_90"]),
        ("Creacion y llegada", 20, ["xa_juego_90", "npxg_90", "goles_netos_90"]),
    ],
    "Mediapunta/Extremo": [
        ("Finalizacion", 30, ["npxg_90", "goles_netos_90", "xg_por_tiro", "toques_area_90"]),
        ("Creacion", 35, ["xa_juego_90", "entradas_al_area_90"]),
        ("Desborde", 25, ["regates_completados_90", "exito_regate",
                          "faltas_recibidas_ataque_90"]),
        ("Trabajo sin balon", 10, ["presiones_aj_90", "recuperaciones_presion_90"]),
    ],
    "Delantero": [
        ("Finalizacion", 55, ["npxg_90", "goles_netos_90", "xg_por_tiro", "toques_area_90"]),
        ("Asociacion", 20, ["xa_juego_90", "precision_pase"]),
        ("Juego de espaldas", 10, ["aereos_ganados_90", "exito_aereo",
                                   "faltas_recibidas_ataque_90", "-perdidas_90"]),
        ("Presion", 15, ["presiones_aj_90", "recuperaciones_presion_90"]),
    ],
}

# Repartos con los que se publica el ranking. El primero es el del indice.
ESQUEMAS = ("perfil", "dimensiones_iguales", "metricas_iguales")


def sentido(metrica):
    """Nombre de la columna y signo (+1 si mas es mejor, -1 si menos es mejor)."""
    return (metrica[1:], -1.0) if metrica.startswith("-") else (metrica, 1.0)


def filas():
    """La plantilla en forma de lista: (grupo, dimension, metrica con su signo)."""
    return [(grupo, dimension, metrica) for grupo, dimensiones in PLANTILLAS.items()
            for dimension, _, lista in dimensiones for metrica in lista]


def columnas(grupo):
    """Columnas de las metricas de la plantilla de un puesto, sin signo."""
    return [sentido(metrica)[0] for _, _, lista in PLANTILLAS[grupo] for metrica in lista]


def pesos_de_las_dimensiones(grupo, esquema="perfil"):
    """Peso de cada dimension de un puesto, en tanto por uno.
    - perfil: el declarado en la plantilla.
    - dimensiones_iguales: todas pesan lo mismo.
    - metricas_iguales: cada una pesa segun cuantas metricas tiene."""
    dimensiones = PLANTILLAS[grupo]
    total = sum(len(lista) for _, _, lista in dimensiones)
    valores = {"perfil": [peso / 100.0 for _, peso, _ in dimensiones],
               "dimensiones_iguales": [1.0 / len(dimensiones)] * len(dimensiones),
               "metricas_iguales": [len(lista) / total for _, _, lista in dimensiones]}
    return pd.Series(valores[esquema], index=[nombre for nombre, _, _ in dimensiones])


def pesos():
    """La plantilla como tabla: una fila por puesto y metrica, con su dimension, su sentido
    y lo que pesa la dimension en cada reparto. `metricas_de_la_dimension` dice entre
    cuantas se reparte."""
    registros = []
    for grupo, dimensiones in PLANTILLAS.items():
        de_cada_esquema = {esquema: pesos_de_las_dimensiones(grupo, esquema)
                           for esquema in ESQUEMAS}
        for dimension, _, lista in dimensiones:
            for metrica in lista:
                columna, signo = sentido(metrica)
                registros.append({
                    "grupo": grupo, "dimension": dimension, "metrica": columna,
                    "mas_es_mejor": signo > 0, "metricas_de_la_dimension": len(lista),
                    **{f"peso_dimension_{esquema}" if esquema != "perfil" else "peso_dimension":
                       de_cada_esquema[esquema][dimension] for esquema in ESQUEMAS}})
    return pd.DataFrame(registros)
