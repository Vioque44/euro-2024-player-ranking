"""Definiciones de las metricas y totales del torneo."""
import numpy as np
import pytest

from euro2024 import metricas
from euro2024.configuracion import METROS_POR_UNIDAD_X
from tests.conftest import tabla_eventos


def test_progresivo_sigue_el_criterio_de_wyscout():
    # por el centro del campo (y = 40) la distancia a la porteria es 120 - x, en unidades
    # de un campo de 105 m de largo
    def avanza(x0, x1):
        return bool(metricas._progresivo(np.array([x0]), np.array([40.0]),
                                         np.array([x1]), np.array([40.0]))[0])

    def metros(m):
        return m / METROS_POR_UNIDAD_X

    assert avanza(10.0, 10.0 + metros(30.5))            # campo propio: 30 m
    assert not avanza(10.0, 10.0 + metros(29.0))
    assert avanza(50.0, 50.0 + metros(15.5))            # cruza el centro del campo: 15 m
    assert not avanza(50.0, 50.0 + metros(14.0))
    assert avanza(70.0, 70.0 + metros(10.5))            # campo rival: 10 m
    assert not avanza(70.0, 70.0 + metros(9.0))
    assert not avanza(80.0, 60.0)                       # hacia atras nunca lo es


def test_conteos_basicos():
    eventos = tabla_eventos([
        {"tipo": "Pass", "jugador_id": 7, "x": 30.0, "y": 40.0, "pase_fin_x": 85.0,
         "pase_fin_y": 40.0, "pase_longitud": 55.0},
        {"tipo": "Pass", "jugador_id": 7, "x": 30.0, "y": 40.0, "pase_fin_x": 35.0,
         "pase_fin_y": 40.0, "pase_longitud": 5.0, "pase_resultado": "Incomplete"},
        {"tipo": "Pass", "jugador_id": 7, "x": 119.0, "y": 0.5, "pase_fin_x": 110.0,
         "pase_fin_y": 40.0, "pase_longitud": 40.0, "pase_tipo": "Corner",
         "pase_asiste_tiro": True, "pase_tiro_asistido": "tiro-1"},
        {"tipo": "Shot", "jugador_id": 9, "id": "tiro-1", "x": 110.0, "y": 40.0,
         "tiro_xg": 0.3, "tiro_resultado": "Goal", "tiro_tipo": "Open Play"},
        {"tipo": "Shot", "jugador_id": 9, "x": 108.0, "y": 40.0, "tiro_xg": 0.78,
         "tiro_resultado": "Goal", "tiro_tipo": "Penalty"},
    ])
    conteo = metricas.conteos(eventos).droplevel("grupo")
    pasador = conteo.loc[(1, 7)]
    assert pasador["pases"] == 3 and pasador["pases_completados"] == 2
    assert pasador["pases_progresivos"] == 1          # el saque de esquina no cuenta
    assert pasador["pases_ultimo_tercio"] == 1
    assert pasador["pases_largos_completados"] == 2
    assert pasador["pases_clave"] == 0                # el pase clave es a balon parado
    rematador = conteo.loc[(1, 9)]
    # el penalti se cuenta aparte, con su xG; el xG y los tiros de jugada siguen sin el
    assert rematador["goles"] == 2 and rematador["goles_sin_penalti"] == 1
    assert rematador["penaltis"] == 1 and rematador["goles_penalti"] == 1
    assert rematador["xg_penaltis"] == pytest.approx(0.78)
    assert rematador["tiros"] == 1
    assert rematador["npxg"] == pytest.approx(0.3)
    asistido = metricas.xg_asistido(eventos).droplevel("grupo").loc[(1, 7)]
    assert asistido["xa"] == pytest.approx(0.3) and asistido["xa_juego"] == 0.0


def test_el_acierto_de_pase_no_cuenta_lo_que_no_es_un_intento():
    """El balon echado fuera por una lesion y el pase de resultado desconocido son pases,
    pero no intentos: no bajan el acierto."""
    eventos = tabla_eventos([
        {"tipo": "Pass", "jugador_id": 7},
        {"tipo": "Pass", "jugador_id": 7, "pase_resultado": "Incomplete", "bajo_presion": True},
        {"tipo": "Pass", "jugador_id": 7, "pase_resultado": "Injury Clearance"},
        {"tipo": "Pass", "jugador_id": 7, "pase_resultado": "Unknown", "bajo_presion": True},
    ])
    conteo = metricas.conteos(eventos).droplevel("grupo").loc[(1, 7)]
    assert conteo["pases"] == 4 and conteo["pases_intentados"] == 2
    assert conteo["pases_completados"] == 1
    assert conteo["pases_presion"] == 2 and conteo["pases_presion_intentados"] == 1


def test_faltas_recibidas_atacando_y_bloqueos_defensivos():
    eventos = tabla_eventos([
        {"tipo": "Foul Won", "jugador_id": 7},
        {"tipo": "Foul Won", "jugador_id": 7, "falta_recibida_defensiva": True},
        {"tipo": "Block", "jugador_id": 7},
        {"tipo": "Block", "jugador_id": 7, "bloqueo_ofensivo": True},
    ])
    conteo = metricas.conteos(eventos).droplevel("grupo").loc[(1, 7)]
    assert conteo["faltas_recibidas"] == 2 and conteo["faltas_recibidas_ataque"] == 1
    assert conteo["bloqueos"] == 1 and conteo["bloqueos_ofensivos"] == 1
    # los lotes de la muestra amplia no traen esas dos marcas: nadie las lleva
    sin_marcas = metricas.conteos(eventos.drop(columns=list(metricas.MARCAS_OPCIONALES)))
    sin_marcas = sin_marcas.droplevel("grupo").loc[(1, 7)]
    assert sin_marcas["faltas_recibidas_ataque"] == 2 and sin_marcas["bloqueos"] == 2
    assert sin_marcas["bloqueos_ofensivos"] == 0


def test_cada_accion_cuenta_en_el_puesto_que_ocupaba_el_jugador():
    """Un extremo que acaba el partido de lateral: sus pases de cada rato van a su cuenta
    de cada puesto."""
    eventos = tabla_eventos([
        {"tipo": "Pass", "jugador_id": 7, "posicion": "Left Wing"},
        {"tipo": "Pass", "jugador_id": 7, "posicion": "Left Wing"},
        {"tipo": "Pass", "jugador_id": 7, "posicion": "Left Back"},
    ])
    pases = metricas.conteos(eventos)["pases"]
    assert pases[(1, 7, "Mediapunta/Extremo")] == 2
    assert pases[(1, 7, "Lateral")] == 1


def test_penaltis_del_portero():
    """Un penalti a puerta vale 0,80 goles esperados: pararlo suma 0,80 a los goles
    evitados y encajarlo resta 0,20."""
    portero = {"tipo": "Goal Keeper", "jugador_id": 1, "posicion": "Goalkeeper"}
    eventos = tabla_eventos([
        {"tipo": "Shot", "jugador_id": 9, "id": "p1", "tiro_xg": 0.78, "tiro_tipo": "Penalty",
         "tiro_resultado": "Saved"},
        {**portero, "portero_tipo": "Penalty Saved", "relacionados": ["p1"]},
        {"tipo": "Shot", "jugador_id": 9, "id": "p2", "tiro_xg": 0.78, "tiro_tipo": "Penalty",
         "tiro_resultado": "Goal"},
        {**portero, "portero_tipo": "Penalty Conceded", "relacionados": ["p2"]},
        {"tipo": "Shot", "jugador_id": 9, "id": "p3", "tiro_xg": 0.78, "tiro_tipo": "Penalty",
         "tiro_resultado": "Off T"},
    ])
    recibido = metricas.tiros_al_portero(eventos).droplevel("grupo").loc[(1, 1)]
    assert recibido["penaltis_a_puerta_recibidos"] == 2 and recibido["penaltis_parados"] == 1
    assert recibido["xg_a_puerta"] == pytest.approx(1.6)
    # lo que varian por azar los goles en dos penaltis: dos veces 0,8 por 0,2
    assert recibido["varianza_paradas"] == pytest.approx(0.32)
    assert recibido["goles_encajados"] == 1


def test_cadenas_de_xg():
    """Posesion con tiro: 1 inicia, 2 asiste y 3 remata. Los tres suman xGChain; solo el
    1 suma xGBuildup, porque el asistente y el rematador quedan fuera de la elaboracion."""
    comun = {"equipo": "A", "equipo_posesion": "A", "posesion": 5}
    eventos = tabla_eventos([
        {"tipo": "Pass", "jugador_id": 1, **comun},
        {"tipo": "Pass", "jugador_id": 2, "pase_tiro_asistido": "t", **comun},
        {"tipo": "Shot", "jugador_id": 3, "id": "t", "tiro_xg": 0.2,
         "tiro_tipo": "Open Play", "tiro_resultado": "Saved", **comun},
    ])
    cadenas = metricas.cadenas_xg(metricas.intervenciones(eventos)).droplevel("grupo")
    assert cadenas["xg_cadena"].tolist() == pytest.approx([0.2, 0.2, 0.2])
    assert cadenas.loc[(1, 1), "xg_elaboracion"] == pytest.approx(0.2)
    assert cadenas.loc[(1, 2), "xg_elaboracion"] == 0.0
    assert cadenas.loc[(1, 3), "xg_elaboracion"] == 0.0


def test_la_elaboracion_no_cuenta_el_control_previo_al_remate():
    """Como vienen los datos reales: cada pase trae la recepcion de quien lo recibe y la
    conduccion hasta su siguiente accion. El control y la conduccion del rematador y del
    asistente son parte del remate. El 3 remata, pero antes habia dado un pase en la misma
    jugada: esa intervencion si es elaboracion. El 4 no llega a recibir y no participa."""
    comun = {"equipo": "A", "equipo_posesion": "A", "posesion": 5}
    eventos = tabla_eventos([
        {"tipo": "Pass", "jugador_id": 3, **comun},
        {"tipo": "Ball Receipt*", "jugador_id": 1, **comun},
        {"tipo": "Carry", "jugador_id": 1, **comun},
        {"tipo": "Pass", "jugador_id": 1, **comun},
        {"tipo": "Ball Receipt*", "jugador_id": 2, **comun},
        {"tipo": "Carry", "jugador_id": 2, **comun},
        {"tipo": "Pass", "jugador_id": 2, "pase_tiro_asistido": "t", **comun},
        {"tipo": "Pressure", "jugador_id": 8, "equipo": "B", "equipo_posesion": "A",
         "posesion": 5},
        {"tipo": "Ball Receipt*", "jugador_id": 3, **comun},
        {"tipo": "Carry", "jugador_id": 3, **comun},
        {"tipo": "Shot", "jugador_id": 3, "id": "t", "tiro_xg": 0.2,
         "tiro_tipo": "Open Play", "tiro_resultado": "Goal", **comun},
        {"tipo": "Pass", "jugador_id": 1, "posesion": 6, "pase_resultado": "Incomplete",
         "equipo": "A", "equipo_posesion": "A"},
        {"tipo": "Ball Receipt*", "jugador_id": 4, "posesion": 6,
         "recepcion_resultado": "Incomplete", "equipo": "A", "equipo_posesion": "A"},
    ])
    cadenas = metricas.cadenas_xg(metricas.intervenciones(eventos)).droplevel("grupo")
    assert cadenas["xg_cadena"].to_dict() == pytest.approx({(1, 1): 0.2, (1, 2): 0.2,
                                                            (1, 3): 0.2})
    assert cadenas["xg_elaboracion"].to_dict() == pytest.approx({(1, 1): 0.2, (1, 2): 0.0,
                                                                 (1, 3): 0.2})


def test_intercepciones_al_primer_toque():
    """La intercepcion que sale jugada de primeras viene como pase de tipo Interception."""
    eventos = tabla_eventos([
        {"tipo": "Interception", "jugador_id": 4, "intercepcion_resultado": "Won"},
        {"tipo": "Interception", "jugador_id": 4, "intercepcion_resultado": "Lost Out"},
        {"tipo": "Pass", "jugador_id": 4, "pase_tipo": "Interception"},
        {"tipo": "Pass", "jugador_id": 4},
    ])
    conteo = metricas.conteos(eventos).droplevel("grupo").loc[(1, 4)]
    assert conteo["intercepciones"] == 3
    assert conteo["intercepciones_ganadas"] == 2


def test_toques_en_el_area():
    """Una por intervencion: recibir dentro y rematar es una, y entrar conduciendo tambien
    cuenta aunque el balon se reciba fuera."""
    comun = {"equipo": "A", "equipo_posesion": "A", "jugador_id": 9}
    eventos = tabla_eventos([
        {"tipo": "Ball Receipt*", "x": 108.0, "y": 40.0, "posesion": 1, **comun},
        {"tipo": "Shot", "x": 108.0, "y": 40.0, "posesion": 1, "tiro_xg": 0.1,
         "tiro_tipo": "Open Play", "tiro_resultado": "Saved", **comun},
        {"tipo": "Ball Receipt*", "x": 90.0, "y": 40.0, "posesion": 2, **comun},
        {"tipo": "Carry", "x": 90.0, "y": 40.0, "conduccion_fin_x": 105.0,
         "conduccion_fin_y": 40.0, "posesion": 2, **comun},
        {"tipo": "Ball Receipt*", "x": 90.0, "y": 40.0, "posesion": 3, **comun},
        {"tipo": "Pass", "x": 90.0, "y": 40.0, "posesion": 3, **comun},
        {"tipo": "Shot", "x": 108.0, "y": 40.0, "posesion": 4, "tiro_xg": 0.78,
         "tiro_tipo": "Penalty", "tiro_resultado": "Goal", **comun},
    ])
    toques = metricas.toques_en_el_area(metricas.intervenciones(eventos)).droplevel("grupo")
    assert toques.loc[(1, 9), "toques_area"] == 2


@pytest.mark.datos
@pytest.mark.hecho_externo
def test_goles_del_torneo(jugadores):
    """117 goles: 107 de jugada o penalti y 10 en propia puerta, que no son de nadie."""
    assert jugadores["goles"].sum() == 107
    assert jugadores["goles_sin_penalti"].sum() == 98
    assert jugadores["penaltis"].sum() == 12 and jugadores["goles_penalti"].sum() == 9
    goleadores = jugadores[jugadores["goles"] == 3]
    assert set(goleadores["nombre"]) == {
        "Cody Gakpo", "Harry Kane", "Jamal Musiala", "Georges Mikautadze", "Daniel Olmo",
        "Ivan Schranz"}                                # los seis maximos goleadores de UEFA
    assert jugadores["goles"].max() == 3
    # el penalti vale gol menos lo esperado: los dos goles de Havertz fueron de penalti, y
    # Cristiano Ronaldo fallo el unico que lanzo durante un partido
    por_nombre = jugadores.set_index("nombre")
    assert por_nombre.loc["Kai Havertz", "goles"] == 2
    assert por_nombre.loc["Kai Havertz", "goles_netos"] == pytest.approx(2 - 2 * 0.78, abs=0.02)
    assert por_nombre.loc["Cristiano Ronaldo", "goles_netos"] == pytest.approx(-0.78, abs=0.01)


@pytest.mark.datos
@pytest.mark.invariante
def test_coherencia_de_las_metricas(jugadores):
    j = jugadores
    assert (j["pases_completados"] <= j["pases"]).all()
    assert (j["xg_elaboracion"] <= j["xg_cadena"] + 1e-9).all()
    assert (j["intercepciones_ganadas"] <= j["intercepciones"]).all()
    assert (j["salidas_fuera_area"] <= j["salidas"]).all()
    assert (j["xa_juego"] <= j["xa"] + 1e-9).all()
    # los intentos son los pases menos los echados fuera por lesion y los de resultado
    # desconocido; quien solo tiene de esos no tiene acierto de pase
    assert (j["pases_completados"] <= j["pases_intentados"]).all()
    assert (j["pases_intentados"] <= j["pases"]).all()
    assert (j["pases_presion_intentados"] <= j["pases_presion"]).all()
    con_pases = j[j["pases_intentados"] > 0]
    assert con_pases["precision_pase"].between(0, 1).all()
    assert j.loc[j["pases_intentados"] == 0, "precision_pase"].isna().all()
    assert (j["faltas_recibidas_ataque"] <= j["faltas_recibidas"]).all()
    # cada gol encajado enlazado a un tiro es un gol de algun jugador, penaltis incluidos
    assert j["goles_encajados"].sum() == j["goles"].sum()


@pytest.mark.datos
@pytest.mark.hecho_externo
def test_penaltis_parados_en_juego(jugadores):
    assert jugadores["penaltis_parados"].sum() == 3      # dos paradas y una al poste, en juego


@pytest.mark.datos
@pytest.mark.instantanea
def test_instantanea_de_las_metricas(jugadores):
    j = jugadores
    # la elaboracion no puede ser casi toda la cadena: un rematador participa en muchas
    # jugadas solo con el tiro
    delanteros = j[j["grupo"].eq("Delantero")]
    assert delanteros["xg_elaboracion"].sum() < 0.6 * delanteros["xg_cadena"].sum()
    assert j["intercepciones"].sum() == 809 + 347     # eventos y pases de tipo Interception
    # el ajuste por posesion baja las presiones de quien menos tuvo el balon y sube las de
    # quien mas lo tuvo (se aplica partido a partido, asi que la media del torneo de un
    # jugador no lo determina del todo)
    con_presiones = j[j["presiones"] > 0]
    cambio = con_presiones["presiones_aj_90"] / con_presiones["presiones_90"]
    assert (cambio[con_presiones["posesion"] < 0.4] < 1.0).mean() > 0.95
    assert (cambio[con_presiones["posesion"] > 0.6] > 1.0).mean() > 0.95
