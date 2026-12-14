"""Lectura de los ficheros de StatsBomb Open Data como tablas.

Los eventos vienen como una lista de diccionarios anidados; aqui se aplanan a una fila por
evento con nombres de columna estables. Las coordenadas se separan en columnas numericas
y las marcas booleanas que StatsBomb solo escribe cuando son ciertas se rellenan con False.
"""
import json

import pandas as pd

from euro2024.configuracion import PERIODOS_DE_JUEGO, STATSBOMB

# Columnas que se conservan de cada evento: nombre en el JSON aplanado -> nombre en la tabla
COLUMNAS = {
    "id": "id",
    "index": "indice",
    "period": "periodo",
    "timestamp": "marca",
    "minute": "minuto",
    "second": "segundo",
    "duration": "duracion",
    "type.name": "tipo",
    "possession": "posesion",
    "possession_team.name": "equipo_posesion",
    "play_pattern.name": "patron",
    "team.name": "equipo",
    "player.id": "jugador_id",
    "player.name": "jugador",
    "position.name": "posicion",
    "location": "localizacion",
    "under_pressure": "bajo_presion",
    "counterpress": "contrapresion",
    "out": "fuera",
    "related_events": "relacionados",
    # pase
    "pass.end_location": "pase_fin",
    "pass.recipient.id": "pase_receptor_id",
    "pass.length": "pase_longitud",
    "pass.height.name": "pase_altura",
    "pass.type.name": "pase_tipo",
    "pass.outcome.name": "pase_resultado",
    "pass.cross": "pase_centro",
    "pass.cut_back": "pase_atras",
    "pass.switch": "pase_cambio",
    "pass.through_ball": "pase_filtrado",
    "pass.shot_assist": "pase_asiste_tiro",
    "pass.goal_assist": "pase_asiste_gol",
    "pass.assisted_shot_id": "pase_tiro_asistido",
    "pass.aerial_won": "pase_aereo_ganado",
    # conduccion
    "carry.end_location": "conduccion_fin",
    # tiro
    "shot.statsbomb_xg": "tiro_xg",
    "shot.outcome.name": "tiro_resultado",
    "shot.type.name": "tiro_tipo",
    "shot.end_location": "tiro_fin",
    "shot.key_pass_id": "tiro_pase_clave",
    "shot.aerial_won": "tiro_aereo_ganado",
    "shot.body_part.name": "tiro_parte",
    # regate, duelo, intercepcion, recuperacion
    "dribble.outcome.name": "regate_resultado",
    "duel.type.name": "duelo_tipo",
    "duel.outcome.name": "duelo_resultado",
    "interception.outcome.name": "intercepcion_resultado",
    "ball_recovery.recovery_failure": "recuperacion_fallida",
    "ball_receipt.outcome.name": "recepcion_resultado",
    "50_50.outcome.name": "dividido_resultado",
    # despeje, bloqueo, control fallido
    "clearance.aerial_won": "despeje_aereo_ganado",
    "miscontrol.aerial_won": "control_aereo_ganado",
    "block.save_block": "bloqueo_de_tiro",
    "block.offensive": "bloqueo_ofensivo",
    # faltas y tarjetas
    "foul_committed.card.name": "falta_tarjeta",
    "foul_committed.penalty": "falta_penalti",
    "foul_won.penalty": "falta_recibida_penalti",
    "foul_won.defensive": "falta_recibida_defensiva",
    "bad_behaviour.card.name": "conducta_tarjeta",
    # portero
    "goalkeeper.type.name": "portero_tipo",
    "goalkeeper.outcome.name": "portero_resultado",
    "goalkeeper.end_location": "portero_fin",
    # cambios
    "substitution.replacement.id": "cambio_entra_id",
    "substitution.outcome.name": "cambio_motivo",
}

BOOLEANAS = [
    "bajo_presion", "contrapresion", "fuera", "pase_centro", "pase_atras", "pase_cambio",
    "pase_filtrado", "pase_asiste_tiro", "pase_asiste_gol", "pase_aereo_ganado",
    "tiro_aereo_ganado", "recuperacion_fallida", "despeje_aereo_ganado",
    "control_aereo_ganado", "bloqueo_de_tiro", "bloqueo_ofensivo", "falta_penalti",
    "falta_recibida_penalti", "falta_recibida_defensiva",
]

# columna con una lista de coordenadas -> prefijo de las columnas numericas
COORDENADAS = {
    "localizacion": ("x", "y"),
    "pase_fin": ("pase_fin_x", "pase_fin_y"),
    "conduccion_fin": ("conduccion_fin_x", "conduccion_fin_y"),
    "tiro_fin": ("tiro_fin_x", "tiro_fin_y", "tiro_fin_z"),
    "portero_fin": ("portero_fin_x", "portero_fin_y"),
}


def columnas_de_eventos():
    """Columnas de la tabla de eventos de `aplanar_eventos`, en su orden."""
    return (["partido_id"]
            + [c for c in COLUMNAS.values() if c != "marca" and c not in COORDENADAS]
            + ["t"] + [c for destinos in COORDENADAS.values() for c in destinos])


def leer_json(relativa, carpeta=STATSBOMB):
    return json.loads((carpeta / relativa).read_text(encoding="utf-8"))


def _segundos(marca):
    """"00:12:34.567" -> segundos desde el inicio del periodo."""
    horas, minutos, segundos = marca.split(":")
    return int(horas) * 3600 + int(minutos) * 60 + float(segundos)


def _separar_coordenadas(tabla):
    for columna, destinos in COORDENADAS.items():
        valores = tabla[columna]
        for posicion, destino in enumerate(destinos):
            tabla[destino] = [
                v[posicion] if isinstance(v, list) and len(v) > posicion else float("nan")
                for v in valores
            ]
        tabla.drop(columns=columna, inplace=True)
    return tabla


def eventos_partido(partido_id, carpeta=STATSBOMB):
    """Eventos de un partido, una fila por evento, en orden de juego."""
    return aplanar_eventos(leer_json(f"events/{partido_id}.json", carpeta), partido_id)


def aplanar_eventos(crudo, partido_id):
    """Convierte la lista de eventos de un partido (el JSON ya leido) en una tabla."""
    plano = pd.json_normalize(crudo, sep=".")
    tabla = pd.DataFrame({
        destino: plano[origen] if origen in plano.columns else None
        for origen, destino in COLUMNAS.items()
    })
    tabla.insert(0, "partido_id", partido_id)
    tabla["t"] = tabla["marca"].map(_segundos)        # segundos dentro del periodo
    tabla.drop(columns="marca", inplace=True)
    for columna in BOOLEANAS:
        tabla[columna] = tabla[columna].eq(True)   # ausente o nulo -> False
    tabla = _separar_coordenadas(tabla)
    for columna in ("jugador_id", "pase_receptor_id", "cambio_entra_id"):
        tabla[columna] = tabla[columna].astype("Int64")
    return tabla.sort_values("indice").reset_index(drop=True)


def eventos(partidos_ids, carpeta=STATSBOMB, solo_juego=True):
    """Eventos de varios partidos en una sola tabla. Con `solo_juego` se descarta la tanda
    de penaltis (periodo 5), que no cuenta para ninguna estadistica."""
    tabla = pd.concat([eventos_partido(i, carpeta) for i in partidos_ids], ignore_index=True)
    if solo_juego:
        tabla = tabla[tabla["periodo"].isin(PERIODOS_DE_JUEGO)].reset_index(drop=True)
    return tabla


def alineaciones(partidos_ids, carpeta=STATSBOMB):
    """Una fila por jugador, partido y tramo de posicion: cuando entra, cuando sale y donde
    juega. Los jugadores convocados que no juegan no tienen tramos y no aparecen."""
    return pd.concat([aplanar_alineaciones(leer_json(f"lineups/{i}.json", carpeta), i)
                      for i in partidos_ids], ignore_index=True)


COLUMNAS_ALINEACION = ["partido_id", "equipo", "jugador_id", "jugador", "apodo", "dorsal",
                       "pais", "posicion", "desde", "hasta", "periodo_desde", "periodo_hasta",
                       "motivo_inicio", "motivo_fin"]


def aplanar_alineaciones(crudo, partido_id):
    """Convierte las alineaciones de un partido (el JSON ya leido) en una tabla."""
    filas = []
    for equipo in crudo:
        for jugador in equipo["lineup"]:
            for tramo in jugador["positions"]:
                filas.append((
                    partido_id, equipo["team_name"], jugador["player_id"],
                    jugador["player_name"], jugador["player_nickname"],
                    jugador["jersey_number"], (jugador.get("country") or {}).get("name"),
                    tramo["position"], tramo["from"], tramo["to"], tramo["from_period"],
                    tramo["to_period"], tramo["start_reason"], tramo["end_reason"]))
    return pd.DataFrame(filas, columns=COLUMNAS_ALINEACION)


def tabla_partidos(lista):
    """Los partidos de una competicion (salida de `descarga.partidos`) como tabla."""
    return pd.DataFrame([{
        "partido_id": p["match_id"],
        "fecha": p["match_date"],
        "fase": p["competition_stage"]["name"],
        "local": p["home_team"]["home_team_name"],
        "visitante": p["away_team"]["away_team_name"],
        "goles_local": p["home_score"],
        "goles_visitante": p["away_score"],
    } for p in lista]).sort_values(["fecha", "partido_id"]).reset_index(drop=True)
