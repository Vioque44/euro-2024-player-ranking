"""Parametros globales y del torneo: rutas, version de los datos, tiempo de juego, campo,
grupos de posicion y el bloque del torneo (fechas y controles de mercado). Los parametros de cada metodo (pesos, exponentes, umbrales propios) estan en su
modulo, junto al codigo que los usa.
"""
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "data"
CRUDOS = DATOS / "raw"
STATSBOMB = CRUDOS / "statsbomb"      # replica local de la carpeta data/ de hudl/open-data
TRANSFERMARKT = CRUDOS / "transfermarkt"
INTERMEDIO = DATOS / "intermedio"     # tablas derivadas que se regeneran (no se suben)
MUESTRA = INTERMEDIO / "muestra"      # lotes de la muestra amplia y lo que sale de ellos
REFERENCIA = DATOS / "referencia"     # listas transcritas a mano y huellas de los datos
SALIDAS = RAIZ / "outputs"

# Precision con la que un paso deja sus tablas a los siguientes (data/intermedio). Con 4
# decimales, las tablas pasan exactamente como si se leyeran de los CSV publicados, que es
# como se encadenaban los pasos y lo que reproduce las salidas publicadas. Con None pasan
# con precision completa: cambia en el ultimo decimal lo que se calcula a partir de ellas
# (por ejemplo, el valor esperado de infravalorados.csv, en unos pocos euros).
DECIMALES_ENTRE_PASOS = 4

# --- StatsBomb Open Data -------------------------------------------------------------
# El repositorio se actualiza (los ficheros de la Eurocopa 2024 cambiaron en mayo de 2026),
# asi que se fija el commit: dos ejecuciones leen exactamente los mismos datos.
COMMIT_DATOS = "4b73468fc5b0f1950f9f66fada70ad3a4f9327cb"   # master a 2026-09-07
URL_DATOS = f"https://raw.githubusercontent.com/hudl/open-data/{COMMIT_DATOS}/data"

COMPETICION = 55    # UEFA Euro
TEMPORADA = 282     # 2024

# Muestra amplia: otras diez competiciones masculinas absolutas de los datos abiertos (unos
# 1.800 partidos). Se usa para lo que 51 partidos no permiten estimar: cuanto se repite cada
# metrica y como cambian las acciones defensivas con la posesion. Todo lo que se compara
# entre competiciones se centra antes por competicion, porque no se recogieron con el mismo
# criterio (hay el doble de intercepciones por partido en La Liga 2015/16 que en la
# Eurocopa 2024, por ejemplo).
# - Las cinco ligas y los cinco torneos estan completos, salvo la Bundesliga 2015/16: sus
#   34 partidos son todos del Bayer Leverkusen.
# - La Indian Super League 2021/22 tambien esta completa y se deja fuera: su nivel de juego
#   es el mas alejado del de un torneo de selecciones.
MUESTRA_AMPLIA = [
    (43, 3),        # Mundial 2018
    (43, 106),      # Mundial 2022
    (55, 43),       # Eurocopa 2020
    (223, 282),     # Copa America 2024
    (1267, 107),    # Copa Africa 2023
    (11, 27),       # La Liga 2015/16
    (2, 27),        # Premier League 2015/16
    (12, 27),       # Serie A 2015/16
    (7, 27),        # Ligue 1 2015/16
    (9, 27),        # Bundesliga 2015/16
]
# El Mundial 2018 anota de otra forma donde acaba el tiro: no entrena el modelo de paradas
# (`porteros.py`).
MUNDIAL_2018 = (43, 3)
NOMBRE_DE_COMPETICION = {
    (55, 282): "Eurocopa 2024", (43, 3): "Mundial 2018", (43, 106): "Mundial 2022",
    (55, 43): "Eurocopa 2020", (223, 282): "Copa America 2024", (1267, 107): "Copa Africa 2023",
    (11, 27): "La Liga 2015/16", (2, 27): "Premier League 2015/16", (12, 27): "Serie A 2015/16",
    (7, 27): "Ligue 1 2015/16", (9, 27): "Bundesliga 2015/16",
}

# --- Torneo ----------------------------------------------------------------------------
# Fechas y controles de la Eurocopa 2024 que usan varios modulos. Reutilizar el
# proyecto en otro torneo empieza por aqui.
INICIO_DEL_TORNEO = pd.Timestamp("2024-06-14")
# Mercado (`mercado.py`). Transfermarkt reviso el 18 de julio de 2024, al acabar el torneo, el
# valor de 34 de sus jugadores, todos al alza; las rondas generales siguientes son las de
# cada diciembre y cada mayo-junio. Una valoracion previa anterior a VALOR_RECIENTE esta
# anticuada.
REVISION_DEL_TORNEO = (pd.Timestamp("2024-07-15"), pd.Timestamp("2024-07-31"))
CONTROLES = {"dic_2024": pd.Timestamp("2024-12-31"), "jun_2025": pd.Timestamp("2025-06-30"),
             "dic_2025": pd.Timestamp("2025-12-31"), "jun_2026": pd.Timestamp("2026-06-30")}
VALOR_RECIENTE = pd.Timestamp("2024-05-01")
# Temporada de liga anterior al torneo (2023/24), con la que se corrige la liga del club
# (`mercado.corregir_liga`).
TEMPORADA_DE_LIGA_PREVIA = 2023

# --- Tiempo de juego -----------------------------------------------------------------
# Periodos 1 a 4: dos partes y dos de prorroga. El 5 es la tanda de penaltis y no cuenta
# ni para los minutos ni para ninguna estadistica.
PERIODOS_DE_JUEGO = (1, 2, 3, 4)
DURACION_NOMINAL = {1: 45.0, 2: 45.0, 3: 15.0, 4: 15.0}    # minutos
INICIO_RELOJ = {1: 0.0, 2: 45.0, 3: 90.0, 4: 105.0}         # minuto del reloj al empezar

# Minimo para entrar en el ranking: tres partidos completos, la fase de grupos entera.
# Es el corte del cuaderno original y el umbral desde el que Soccerment muestra su nota.
# Consecuencia: en las ocho selecciones eliminadas en la fase de grupos solo entra quien
# jugo todos los minutos.
MINUTOS_MINIMOS = 270.0
# Ademas, 180 minutos en el puesto en el que se le valora. Con menos, lo jugado en ese
# puesto son dos partidos escasos y la nota es casi toda ruido. Es tambien el minimo para
# dar nota en un puesto secundario; desde 90 minutos se listan sus minutos, sin nota.
MINUTOS_EN_EL_PUESTO = 180.0
MINUTOS_PARA_LISTAR_PUESTO = 90.0
# Parte de la nota del ranking que sale de cuanto jugo el jugador en el torneo: el percentil,
# entre los de su puesto, de sus partidos equivalentes (un partido entero vale 1, con o sin
# prorroga, sea de la fase de grupos o de una eliminatoria). El resto de la nota es lo que
# hizo por cada 90 minutos. Con mas del 10 % la participacion empieza a imponerse a
# diferencias de juego claras.
PESO_PARTICIPACION = 0.10

# --- Campo ---------------------------------------------------------------------------
# Coordenadas de StatsBomb: un campo de 120 x 80 unidades en el que el equipo del evento
# ataca siempre hacia x = 120. La porteria rival esta en (120, 40). Las unidades no son
# yardas reales: todos los campos se encajan en esa rejilla. Para medir distancias en metros
# se supone el campo que exige la UEFA en sus torneos, de 105 x 68 m.
LARGO, ANCHO = 120.0, 80.0
PORTERIA_RIVAL = (120.0, 40.0)
METROS_POR_UNIDAD_X = 105.0 / LARGO
METROS_POR_UNIDAD_Y = 68.0 / ANCHO
ULTIMO_TERCIO_X = 80.0
# Area rival: 18 unidades de fondo y 44 de ancho. La propia es la simetrica.
AREA_X, AREA_Y_MIN, AREA_Y_MAX = 102.0, 18.0, 62.0
AREA_PROPIA_X = LARGO - AREA_X

# --- Grupos de posicion ----------------------------------------------------------------
# Seis grupos, los mismos que usan las plantillas de Hudl Statsbomb, Driblab y TransferRoom:
# portero, central, lateral, centrocampista, mediapunta/extremo y delantero. El cuaderno
# original separaba pivote e interior; los tres proveedores los comparan juntos.
GRUPOS = ("Portero", "Central", "Lateral", "Centrocampista", "Mediapunta/Extremo", "Delantero")

GRUPO_DE_POSICION = {
    "Goalkeeper": "Portero",
    "Right Center Back": "Central",
    "Center Back": "Central",
    "Left Center Back": "Central",
    "Right Back": "Lateral",
    "Left Back": "Lateral",
    "Right Wing Back": "Lateral",
    "Left Wing Back": "Lateral",
    "Right Defensive Midfield": "Centrocampista",
    "Center Defensive Midfield": "Centrocampista",
    "Left Defensive Midfield": "Centrocampista",
    "Right Center Midfield": "Centrocampista",
    "Center Midfield": "Centrocampista",
    "Left Center Midfield": "Centrocampista",
    "Right Midfield": "Mediapunta/Extremo",
    "Left Midfield": "Mediapunta/Extremo",
    "Right Wing": "Mediapunta/Extremo",
    "Left Wing": "Mediapunta/Extremo",
    "Right Attacking Midfield": "Mediapunta/Extremo",
    "Center Attacking Midfield": "Mediapunta/Extremo",
    "Left Attacking Midfield": "Mediapunta/Extremo",
    "Right Center Forward": "Delantero",
    "Center Forward": "Delantero",
    "Left Center Forward": "Delantero",
    "Secondary Striker": "Delantero",
}

# Subrol dentro de cada grupo, segun la etiqueta de posicion de StatsBomb. Se publica junto
# al jugador porque el rol cambia lo que se le pide: un carrilero pierde mas pases que un
# lateral y un interior mas balones que un pivote, sin ser peores. El de los centrales no
# sale de la etiqueta sino del dibujo del equipo (`posiciones.subrol_de_central`).
SUBROL_DE_POSICION = {
    "Goalkeeper": "Portero",
    "Right Back": "Lateral",
    "Left Back": "Lateral",
    "Right Wing Back": "Carrilero",
    "Left Wing Back": "Carrilero",
    "Center Defensive Midfield": "Pivote unico",
    "Right Defensive Midfield": "Doble pivote",
    "Left Defensive Midfield": "Doble pivote",
    "Right Center Midfield": "Interior",
    "Center Midfield": "Interior",
    "Left Center Midfield": "Interior",
    "Right Midfield": "Banda",
    "Left Midfield": "Banda",
    "Right Wing": "Extremo",
    "Left Wing": "Extremo",
    "Right Attacking Midfield": "Mediapunta",
    "Center Attacking Midfield": "Mediapunta",
    "Left Attacking Midfield": "Mediapunta",
    "Center Forward": "Punta unico",
    "Right Center Forward": "Dos puntas",
    "Left Center Forward": "Dos puntas",
    "Secondary Striker": "Segundo delantero",
}
CENTRAL_DE_TRES, CENTRAL_DE_CUATRO = "Central en defensa de tres", "Central en defensa de cuatro"
