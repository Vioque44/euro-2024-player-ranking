"""Cruce con Transfermarkt y valores de mercado."""
import pandas as pd
import pytest

from euro2024 import configuracion, infravalorados, mercado


def test_los_controles_se_derivan_de_los_de_mercado():
    """Las columnas de valor que usa infravalorados salen de los controles de mercado, que
    estan en la configuracion del torneo."""
    assert mercado.CONTROLES is configuracion.CONTROLES
    columnas = [f"valor_{nombre}" for nombre in configuracion.CONTROLES]
    assert mercado.VALORES_DE_CONTROL == columnas
    assert infravalorados.CONTROLES == [mercado.REVISION, *columnas]


def test_normalizar_quita_tildes_y_letras_especiales():
    assert mercado.normalizar("Przemysław Frankowski") == ["przemyslaw", "frankowski"]
    assert mercado.normalizar("Kenan Yıldız") == ["kenan", "yildiz"]
    assert mercado.normalizar("Srđan Mijailović") == ["srdjan", "mijailovic"]
    assert mercado.normalizar("Pierre-Emile Højbjerg") == ["pierre", "emile", "hojbjerg"]
    assert mercado.normalizar(None) == []


def test_parecido_entre_nombres():
    olmo = set(mercado.normalizar("Daniel Olmo Carvajal"))
    assert mercado.parecido(["dani", "olmo"], olmo) == 1.0            # diminutivo
    assert mercado.parecido(["daniel", "carvajal"], olmo) == 1.0      # otro jugador: se
    assert mercado.parecido(["marc", "olmo"], olmo) == 0.0            # desempata despues
    assert mercado.parecido(["dani", "ceballos"], olmo) == 0.0        # otro apellido
    # un segundo nombre que StatsBomb no trae no impide el cruce, pero puntua menos
    assert mercado.parecido(["timi", "max", "elsnik"], {"timi", "elsnik"}) == pytest.approx(2 / 3)
    # dos formas de transliterar el mismo nombre
    assert mercado.parecido(["mykhaylo", "mudryk"], {"mykhailo", "mudryk"}) == 1.0


def _ficha(player_id, name, pais, nacimiento, position="Midfield", last_season=2025, caps=10):
    return {"player_id": player_id, "name": name, "country_of_citizenship": pais,
            "date_of_birth": nacimiento, "position": position, "sub_position": "Left Winger",
            "last_season": last_season, "international_caps": caps}


def test_cruce_elige_al_que_se_llama_como_el_apodo_y_juega_en_su_linea():
    transfermarkt = pd.DataFrame([
        _ficha(1, "Pedro", "Spain", "1987-07-28", "Attack", caps=65),
        _ficha(2, "Pedri", "Spain", "2002-11-25", caps=20),
        _ficha(3, "Ladislav Krejci", "Czech Republic", "1992-07-05", "Attack", caps=40),
        _ficha(4, "Ladislav Krejci", "Czech Republic", "1999-04-20", "Defender", caps=10),
        _ficha(5, "Kenan Yildiz", "Germany", "2005-05-04", "Attack"),
        _ficha(6, "Old Legend", "Spain", "1960-01-01"),
    ])
    jugadores = pd.DataFrame({
        "jugador_id": [10, 11, 12, 13],
        "nombre": ["Pedri", "Ladislav Krejčí", "Kenan Yildiz", "Nadie Conocido"],
        "nombre_completo": ["Pedro González López", "Ladislav Krejčí", "Kenan Yildiz",
                            "Nadie Conocido"],
        "equipo": ["Spain", "Czech Republic", "Turkey", "Spain"],
        "grupo": ["Mediapunta/Extremo", "Central", "Mediapunta/Extremo", "Central"]})
    cruce = mercado.cruzar(jugadores, transfermarkt).set_index("jugador_id")
    assert cruce.loc[10, "tm_id"] == 2          # Pedri, no Pedro
    assert cruce.loc[11, "tm_id"] == 4          # el central, no el extremo
    assert cruce.loc[12, "tm_id"] == 5          # otra nacionalidad principal: por nombre
    assert cruce.loc[12, "metodo"] == "nombre"
    assert pd.isna(cruce.loc[13, "tm_id"])


def test_valores_antes_y_despues_del_torneo():
    cruce = pd.DataFrame({"jugador_id": [10, 11, 12], "nombre": ["Uno", "Dos", "Tres"],
                          "equipo": "Spain", "tm_id": pd.array([2, None, 3], dtype="Int64"),
                          "metodo": ["nacionalidad", None, "a mano"]})
    transfermarkt = pd.DataFrame([_ficha(2, "Uno", "Spain", "2000-06-14"),
                                  _ficha(3, "Tres", "Spain", "1999-01-01")])
    valoraciones = pd.DataFrame({
        "player_id": 2,
        "date": ["2023-12-15", "2024-05-29", "2024-07-18", "2024-12-27", "2025-12-12"],
        "market_value_in_eur": [8e6, 10e6, 14e6, 20e6, 25e6],
        "current_club_name": ["A", "A", "A", "B", "B"], "current_club_id": [7, 7, 7, 8, 8],
        "player_club_domestic_competition_id": ["ES1", "ES1", "ES1", "GB1", "GB1"]})
    tabla = mercado.valores(cruce, transfermarkt, valoraciones)
    # una fila por jugador del torneo, tambien de quien no esta en la fuente o no tiene valor
    assert tabla["jugador_id"].tolist() == [10, 11, 12]
    assert tabla["estado_cruce"].tolist() == [mercado.CRUZADO, mercado.NO_ESTA,
                                              mercado.CRUZADO_A_MANO]
    assert tabla.loc[1, ["edad", "valor_previo", "club", "valor_previo_antiguo"]].isna().all()
    assert pd.notna(tabla.loc[2, "edad"]) and pd.isna(tabla.loc[2, "valor_previo_antiguo"])
    assert str(tabla["club_id"].dtype) == "Int64" and tabla["club_id"].tolist()[0] == 7
    fila = tabla.iloc[0]
    assert fila["edad"] == pytest.approx(24.0, abs=0.01)
    assert fila["valor_previo"] == 10e6 and str(fila["fecha_valor_previo"]) == "2024-05-29"
    assert pd.notna(fila["valor_previo_antiguo"]) and not fila["valor_previo_antiguo"]
    assert fila["club"] == "A" and fila["liga"] == "ES1"
    assert fila["posicion_transfermarkt"] == "Left Winger"
    assert fila["valor_jul_2024"] == 14e6
    assert fila["valor_dic_2024"] == 20e6 and str(fila["fecha_valor_dic_2024"]) == "2024-12-27"
    assert fila["valor_jun_2025"] == 20e6       # sin valoracion nueva, sigue la de diciembre
    assert pd.isna(fila["valor_dic_2025"]) is False and fila["valor_dic_2025"] == 25e6
    assert fila["valor_jun_2026"] == 25e6       # la de diciembre aun no tiene siete meses


def test_un_valor_viejo_no_se_arrastra_a_un_control_posterior():
    cruce = pd.DataFrame({"jugador_id": [10], "nombre": ["Uno"], "equipo": ["Spain"],
                          "tm_id": pd.array([2], dtype="Int64")})
    transfermarkt = pd.DataFrame([_ficha(2, "Uno", "Spain", "1987-06-14")])
    valoraciones = pd.DataFrame({
        "player_id": 2, "date": ["2024-05-29", "2025-06-05"],
        "market_value_in_eur": [2e6, 1e6], "current_club_name": "A", "current_club_id": 7,
        "player_club_domestic_competition_id": "ES1"})
    fila = mercado.valores(cruce, transfermarkt, valoraciones).iloc[0]
    assert fila["valor_jun_2025"] == 1e6
    assert pd.isna(fila["valor_jun_2026"])      # se retiro: su ultimo valor es de un ano antes


def test_la_liga_se_corrige_si_el_club_jugaba_en_segunda():
    valores = pd.DataFrame({
        "liga": ["GB1", "GB1", "XX1", "ES1", None, None],
        "club_id": pd.array([1, 2, 3, 4, 5, None], dtype="Int64"),
        "valor_previo_antiguo": [False, False, False, True, False, None]})
    partidos = pd.DataFrame({
        "season": 2023, "competition_type": "domestic_league",
        "competition_id": ["GB1", "ES1"], "home_club_id": [1, 4]})
    corregida = mercado.corregir_liga(valores, partidos)
    liga = corregida["liga"]
    assert liga.iloc[0] == "GB1"                # jugo en primera
    assert liga.iloc[1] == "segunda"            # su liga tiene partidos y el no jugo ninguno
    assert liga.iloc[2] == "XX1"                # liga sin partidos en la fuente: no se toca
    assert pd.isna(liga.iloc[3])                # valoracion antigua: club poco fiable
    # y se dice por que la liga es la que es, o por que esta vacia
    assert corregida["situacion_liga"].tolist()[:5] == [
        mercado.LIGA_SEGUIDA, mercado.SEGUNDA, mercado.LIGA_SEGUIDA, mercado.VALORACION_ANTIGUA,
        mercado.LIGA_NO_SEGUIDA]
    assert pd.isna(corregida["situacion_liga"].iloc[5])     # sin valoracion previa


@pytest.mark.datos
@pytest.mark.invariante
def test_cruce_de_los_jugadores_del_torneo(jugadores, mercado_del_torneo):
    cruce, valores = mercado_del_torneo
    assert cruce["jugador_id"].is_unique and set(cruce["jugador_id"]) == set(jugadores["jugador_id"])
    assert not cruce["tm_id"].dropna().duplicated().any()
    # una fila por jugador del torneo, este o no en la fuente
    assert valores["jugador_id"].is_unique
    assert set(valores["jugador_id"]) == set(jugadores["jugador_id"])
    en_la_fuente = valores[valores["estado_cruce"] != mercado.NO_ESTA]
    assert en_la_fuente["edad"].between(*mercado.EDADES).all()
    fuera = valores[valores["estado_cruce"] == mercado.NO_ESTA]
    assert fuera[["tm_id", "edad", "valor_previo", "situacion_liga"]].isna().all().all()
    # la situacion de la liga dice lo que hay en la columna `liga`
    con_liga = valores["situacion_liga"].isin([mercado.LIGA_SEGUIDA, mercado.SEGUNDA])
    assert (valores["liga"].notna() == con_liga).all()
    assert (valores["situacion_liga"].notna() == valores["valor_previo"].notna()).all()


@pytest.mark.datos
@pytest.mark.hecho_externo
def test_datos_de_mercado_conocidos(mercado_del_torneo):
    """Casos comprobados a mano: dos tocayos y una revalorizacion conocida."""
    _, valores = mercado_del_torneo
    por_nombre = valores.set_index("nombre")
    assert por_nombre.loc["Pedri", "edad"] == pytest.approx(21.6, abs=0.1)
    assert por_nombre.loc["Ladislav Krejčí", "edad"] == pytest.approx(25.2, abs=0.1)
    assert por_nombre.loc["Lamine Yamal", "edad"] == pytest.approx(16.9, abs=0.1)
    olmo = por_nombre.loc["Daniel Olmo"]
    assert olmo["valor_previo"] == 50e6 and olmo["valor_jul_2024"] == 60e6
    assert olmo["club"] == "RB Leipzig"


@pytest.mark.datos
@pytest.mark.instantanea
def test_instantanea_del_cruce(jugadores, mercado_del_torneo):
    cruce, valores = mercado_del_torneo
    assert cruce["tm_id"].notna().sum() >= 490           # falta Kwadwo Duah, que no esta
    duah = valores.set_index("nombre").loc["Kwadwo Duah"]
    assert duah["estado_cruce"] == mercado.NO_ESTA
    con_minutos = valores.merge(jugadores[["jugador_id", "minutos"]], on="jugador_id")
    del_ranking = con_minutos[con_minutos["minutos"] >= 270]
    assert del_ranking["valor_previo"].notna().mean() > 0.98
    assert del_ranking["edad"].between(16, 42).all()
