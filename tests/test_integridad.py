"""Integridad de los datos del torneo: lo que tiene que cuadrar sea cual sea el metodo."""
import pandas as pd
import pytest

from euro2024 import metricas, minutos
from euro2024.configuracion import SALIDAS
from euro2024.datos import descarga, lectura

pytestmark = [pytest.mark.datos, pytest.mark.invariante]

# clave de cada salida publicada
CLAVES = {
    "partidos.csv": ["partido_id"], "jugadores.csv": ["jugador_id"],
    "ranking.csv": ["jugador_id"], "detalle.csv": ["jugador_id", "metrica"],
    "notas_partido.csv": ["partido_id", "jugador_id", "grupo"],
    "otros_puestos.csv": ["jugador_id", "grupo"], "pesos.csv": ["grupo", "metrica"],
    "ajuste_posesion.csv": ["accion", "grupo"], "onces.csv": ["jugador_id"],
    "onces_resumen.csv": ["once"], "mercado.csv": ["jugador_id"],
    "infravalorados.csv": ["jugador_id"],
    "valor_esperado.csv": ["jugador_id"], "infravalorados_seguimiento.csv": ["desde", "hasta"],
    "infravalorados_segun_ligas.csv": ["jugador_id"],
    "margen_por_puesto.csv": ["grupo"], "fuera_del_ranking.csv": ["jugador_id"],
    "modelo_paradas.csv": ["competicion"],
}


def _con_expulsion(eventos):
    roja = (eventos["falta_tarjeta"].isin(minutos.EXPULSION)
            | eventos["conducta_tarjeta"].isin(minutos.EXPULSION))
    return set(map(tuple, eventos.loc[roja, ["partido_id", "equipo"]].drop_duplicates().to_numpy()))


def test_minutos_de_cada_equipo(eventos, jugador_partido):
    """Cada equipo suma once veces la duracion del partido (90 o 120 minutos), salvo con un
    expulsado, que la deja por debajo."""
    duracion = eventos.groupby("partido_id")["periodo"].max().map(
        lambda periodo: 120.0 if periodo >= 3 else 90.0)
    por_equipo = jugador_partido.groupby(["partido_id", "equipo"])["minutos"].sum()
    diferencia = por_equipo - 11 * por_equipo.index.get_level_values("partido_id").map(duracion)
    con_expulsion = [clave in _con_expulsion(eventos) for clave in diferencia.index]
    assert diferencia[[not c for c in con_expulsion]].abs().max() < 1e-6
    assert (diferencia[con_expulsion] <= 1e-6).all()


def test_once_titulares_por_equipo(alineaciones):
    equipo = alineaciones.drop_duplicates(["partido_id", "jugador_id"]).set_index(
        ["partido_id", "jugador_id"])["equipo"]
    titulares = pd.Series([equipo[par] + f" {par[0]}" for par in minutos.titulares(alineaciones)])
    assert titulares.value_counts().eq(11).all()
    assert len(titulares) == 11 * 2 * alineaciones["partido_id"].nunique()


def test_cada_duelo_aereo_tiene_un_ganador_y_un_perdedor(jugadores):
    assert jugadores["aereos_ganados"].sum() == jugadores["aereos_perdidos"].sum()


def test_goles_y_autogoles_dan_el_marcador(eventos, jugador_partido):
    partidos = lectura.tabla_partidos(descarga.partidos()).set_index("partido_id")
    goles = jugador_partido.groupby("partido_id")["goles"].sum()
    en_propia = eventos[eventos["tipo"].eq("Own Goal For")].groupby("partido_id").size()
    total = goles.add(en_propia, fill_value=0).reindex(partidos.index, fill_value=0)
    marcador = partidos["goles_local"] + partidos["goles_visitante"]
    pd.testing.assert_series_equal(total.astype("int64"), marcador.astype("int64"),
                                   check_names=False)


def test_todos_los_tiros_a_puerta_estan_enlazados_con_su_portero(eventos, jugadores):
    a_puerta = eventos["tipo"].eq("Shot") & eventos["tiro_resultado"].isin(metricas.TIRO_A_PUERTA)
    enlazados = metricas.tiros_enlazados(eventos)
    assert enlazados.index.is_unique and len(enlazados) == a_puerta.sum()
    assert jugadores["tiros_a_puerta_recibidos"].sum() == a_puerta.sum()


def test_claves_unicas_de_las_tablas(eventos, jugadores, jugador_partido):
    assert jugadores["jugador_id"].is_unique
    assert not jugador_partido.duplicated(["partido_id", "jugador_id", "grupo"]).any()
    assert not eventos.duplicated(["partido_id", "indice"]).any()
    assert eventos["id"].dropna().is_unique


@pytest.mark.parametrize("nombre", sorted(CLAVES))
def test_claves_unicas_de_las_salidas(nombre):
    ruta = SALIDAS / nombre
    if not ruta.exists():
        pytest.skip(f"falta {ruta}")
    tabla = pd.read_csv(ruta)
    assert not tabla.duplicated(CLAVES[nombre]).any(), nombre
