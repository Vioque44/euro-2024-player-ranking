"""Metricas comparables de la tabla de jugadores y lectura de los eventos, con datos inventados."""
import numpy as np
import pandas as pd
import pytest

from euro2024 import indice
from euro2024.datos import lectura
from euro2024.jugadores import como_cociente, derivadas
from euro2024.plantillas import PLANTILLAS
from tests.conftest import columnas_de_conteo


def _totales(**valores):
    """Totales de un jugador: todo a cero salvo lo que se indique; 180 minutos con el 50 %
    de posesion."""
    fila = dict.fromkeys(columnas_de_conteo(), 0.0)
    fila.update(jugador_id=1, minutos=180.0, posesion_x_min=90.0, partidos=2)
    fila.update(valores)
    return derivadas(pd.DataFrame([fila])).iloc[0]


def test_valores_por_90_y_posesion():
    t = _totales(presiones=30.0, presiones_aj=27.0)
    assert t["presiones_90"] == 15.0 and t["presiones_aj_90"] == 13.5
    assert t["posesion"] == 0.5


def test_metricas_combinadas():
    t = _totales(goles_sin_penalti=1.0, goles_penalti=1.0, xg_penaltis=0.78, entradas=3.0,
                 intercepciones=5.0, xg_a_puerta=4.5, goles_encajados=3.0,
                 pases_portero_completados=20.0, pases_portero_esperados=18.5)
    assert t["goles_netos"] == pytest.approx(1.22)
    assert t["goles_netos_90"] == pytest.approx(0.61)
    assert t["entradas_intercepciones"] == 8.0
    assert t["goles_evitados"] == pytest.approx(1.5)
    assert t["pases_portero_sobre_esperado"] == pytest.approx(1.5)


def test_porcentajes_y_porcentaje_sin_intentos():
    # 11 pases, uno de ellos echado fuera por una lesion: los intentos son 10
    t = _totales(pases=11.0, pases_intentados=10.0, pases_completados=8.0, aereos_ganados=3.0,
                 aereos_perdidos=1.0, entradas=2.0, regateado=2.0)
    assert t["precision_pase"] == 0.8 and t["exito_aereo"] == 0.75
    assert t["entrada_frente_regateado"] == 0.5
    # sin intentos el porcentaje queda vacio, no en cero
    assert pd.isna(t["precision_centro"]) and pd.isna(t["porcentaje_paradas"])


def test_sin_minutos_no_hay_valores_por_90():
    t = _totales(minutos=0.0, presiones=3.0)
    assert pd.isna(t["presiones_90"]) and pd.isna(t["posesion"])


def test_cada_metrica_de_las_plantillas_es_un_cociente_de_totales():
    """`como_cociente` describe las mismas metricas que calcula `derivadas`."""
    generador = np.random.default_rng(11)
    columnas = columnas_de_conteo()
    fila = dict(zip(columnas, generador.uniform(1.0, 50.0, len(columnas))))
    t = _totales(minutos=312.5, **fila)
    for grupo in PLANTILLAS:
        for igualdad in (False, True):
            for metrica, _ in indice.medidas(grupo, igualdad):
                suman, restan, denominador, factor = como_cociente(metrica)
                esperado = (t[suman].sum() - t[restan].sum()) / t[denominador].sum() * factor
                assert t[metrica] == pytest.approx(esperado), metrica
    with pytest.raises(ValueError, match="porcentaje"):
        como_cociente("goles")


def test_aplanar_eventos_de_un_json_minimo():
    crudo = [
        {"id": "b", "index": 2, "period": 1, "timestamp": "00:01:02.500", "minute": 1,
         "second": 2, "type": {"name": "Pass"}, "team": {"name": "A"},
         "player": {"id": 10, "name": "Uno"}, "position": {"name": "Center Back"},
         "location": [30.0, 40.0], "under_pressure": True,
         "pass": {"end_location": [60.0, 20.0], "recipient": {"id": 11}, "length": 36.0}},
        {"id": "a", "index": 1, "period": 1, "timestamp": "00:00:00.000",
         "type": {"name": "Starting XI"}, "team": {"name": "A"}},
        {"id": "c", "index": 3, "period": 2, "timestamp": "00:10:00.000",
         "type": {"name": "Shot"}, "team": {"name": "A"}, "player": {"id": 11, "name": "Dos"},
         "location": [110.0, 38.0],
         "shot": {"statsbomb_xg": 0.3, "outcome": {"name": "Goal"},
                  "end_location": [120.0, 39.0, 1.2]}},
    ]
    t = lectura.aplanar_eventos(crudo, 99)
    assert list(t.columns) == lectura.columnas_de_eventos()
    assert t["indice"].tolist() == [1, 2, 3] and t["partido_id"].eq(99).all()
    assert t["tipo"].tolist() == ["Starting XI", "Pass", "Shot"]
    assert t["t"].tolist() == [0.0, 62.5, 600.0]          # segundos dentro del periodo
    assert t.loc[1, ["x", "y", "pase_fin_x", "pase_fin_y"]].tolist() == [30, 40, 60, 20]
    assert t.loc[2, ["tiro_fin_x", "tiro_fin_y", "tiro_fin_z"]].tolist() == [120, 39, 1.2]
    assert pd.isna(t.loc[0, "x"]) and pd.isna(t.loc[1, "tiro_fin_z"])
    # las marcas que StatsBomb solo escribe cuando son ciertas quedan en False
    assert t["bajo_presion"].tolist() == [False, True, False]
    assert not t["pase_centro"].any()
    assert str(t["jugador_id"].dtype) == "Int64" and pd.isna(t.loc[0, "jugador_id"])
    assert t.loc[1, "pase_receptor_id"] == 11 and t.loc[2, "tiro_xg"] == 0.3
    assert t.loc[2, "tiro_resultado"] == "Goal" and pd.isna(t.loc[1, "tiro_resultado"])
