"""Valor de mercado de los jugadores: datos de Transfermarkt y cruce con StatsBomb.

Los valores salen de `dcaribou/transfermarkt-datasets`, que publica tablas extraidas de
Transfermarkt; su descarga y su huella estan en `datos/transfermarkt.py`.

StatsBomb y Transfermarkt no comparten identificador. Los jugadores se cruzan por nombre y
nacionalidad: el nombre de Transfermarkt (el deportivo, "Dani Olmo") tiene que estar
contenido en el nombre completo de StatsBomb ("Daniel Olmo Carvajal") o en su apodo, sin
tildes ni signos. Lo que el cruce automatico no resuelve o resuelve mal se corrige a mano
en `data/referencia/transfermarkt_ids.csv`, que si esta en el repositorio.
"""
import unicodedata

import numpy as np
import pandas as pd

from euro2024.configuracion import (
    CONTROLES,
    INICIO_DEL_TORNEO,
    REFERENCIA,
    REVISION_DEL_TORNEO,
    TEMPORADA_DE_LIGA_PREVIA,
    TRANSFERMARKT,
    VALOR_RECIENTE,
)
from euro2024.datos import transfermarkt

A_MANO = REFERENCIA / "transfermarkt_ids.csv"
EDADES = (15.0, 42.0)          # el mas joven del torneo tenia 16 anos y el mayor, 41
VIGENCIA = pd.Timedelta(days=210)              # lo que vale una valoracion en un control
# como se llego a la ficha de Transfermarkt de cada jugador
CRUZADO, CRUZADO_A_MANO, NO_ESTA = "cruzado", "a mano", "no está en la fuente"
# que hay detras de la liga de cada jugador (`corregir_liga`)
LIGA_SEGUIDA, SEGUNDA, LIGA_NO_SEGUIDA = "seguida", "segunda", "no seguida"
VALORACION_ANTIGUA = "valoración antigua"
# columnas de la tabla de valores: la revision del torneo y los controles posteriores
REVISION = "valor_jul_2024"
VALORES_DE_CONTROL = [f"valor_{nombre}" for nombre in CONTROLES]

# nombres de pais que difieren entre StatsBomb y Transfermarkt
PAISES = {"Turkey": "Türkiye"}
# lineas de Transfermarkt en las que cabe cada grupo de posicion del proyecto
LINEAS = {
    "Portero": ["Goalkeeper"],
    "Central": ["Defender"],
    "Lateral": ["Defender", "Midfield", "Attack"],       # carrileros y extremos reconvertidos
    "Centrocampista": ["Midfield", "Defender"],
    "Mediapunta/Extremo": ["Midfield", "Attack"],
    "Delantero": ["Attack", "Midfield"],
}


# letras que no se descomponen en letra y tilde
LETRAS = str.maketrans({"ł": "l", "Ł": "L", "đ": "dj", "Đ": "Dj", "ı": "i", "ø": "o", "Ø": "O",
                        "ß": "ss", "æ": "ae", "Æ": "Ae"})


def normalizar(nombre):
    """Nombre en minusculas, sin tildes ni signos, como lista de palabras."""
    if not isinstance(nombre, str):
        return []
    plano = unicodedata.normalize("NFKD", nombre.translate(LETRAS))
    plano = plano.encode("ascii", "ignore").decode()
    plano = "".join(c if c.isalnum() else " " for c in plano.lower())
    return plano.split()


def _coincide(palabra, otras):
    """La palabra esta entre las otras, entera o empezando igual: "dani" y "daniel", o dos
    formas de escribir el mismo nombre ("Mykhailo" y "Mykhaylo")."""
    return any(palabra == otra or (min(len(palabra), len(otra)) >= 3
                                   and palabra[:3] == otra[:3])
               for otra in otras)


def parecido(de_transfermarkt, de_statsbomb):
    """Cuanto encaja el nombre de Transfermarkt en los nombres de StatsBomb (completo y
    apodo): la parte de sus palabras que esta en ellos. El apellido, la ultima palabra,
    tiene que estar tal cual, y el nombre de pila, la primera, al menos empezar igual; si
    no, vale cero. Un segundo nombre que StatsBomb no trae no impide el cruce."""
    if not de_transfermarkt or de_transfermarkt[-1] not in de_statsbomb:
        return 0.0
    if not _coincide(de_transfermarkt[0], de_statsbomb):
        return 0.0
    return sum(_coincide(p, de_statsbomb) for p in de_transfermarkt) / len(de_transfermarkt)


def candidatos(jugadores_tm):
    """Jugadores de Transfermarkt que por edad pudieron jugar el torneo, con su nombre ya
    partido en palabras. No se filtra por temporada: quien juega en una liga que la fuente
    no sigue figura con una temporada antigua."""
    nacimiento = pd.to_datetime(jugadores_tm["date_of_birth"], errors="coerce")
    edad = (INICIO_DEL_TORNEO - nacimiento).dt.days / 365.25
    posibles = jugadores_tm[edad.between(*EDADES)].copy()
    posibles["palabras"] = posibles["name"].map(normalizar)
    posibles["international_caps"] = posibles["international_caps"].fillna(0)
    return posibles


def cruzar(jugadores, jugadores_tm, a_mano=A_MANO):
    """Identificador de Transfermarkt de cada jugador de StatsBomb. `jugadores` lleva
    jugador_id, nombre, nombre_completo, equipo (su seleccion) y grupo de posicion.

    Primero se busca entre los jugadores de Transfermarkt de esa nacionalidad; si ninguno
    encaja, entre todos, exigiendo entonces nombre y apellido completos (hay
    internacionales con otra nacionalidad principal). Entre varios que encajan gana, por
    este orden: el que se llama igual que el apodo de StatsBomb ("Pedri" antes que
    "Pedro"), el que encaja mejor, el que juega en la misma linea (hay dos Ladislav Krejci
    checos, un central y un extremo), el de temporada mas reciente y el de mas partidos
    internacionales. Lo que haya en el fichero de correcciones a mano manda sobre lo
    automatico. Quien queda sin cruzar sale con el identificador vacio."""
    posibles = candidatos(jugadores_tm)
    por_pais = {pais: tabla for pais, tabla in posibles.groupby("country_of_citizenship")}
    filas = []
    for jugador in jugadores.itertuples():
        apodo = normalizar(jugador.nombre)
        propias = set(normalizar(jugador.nombre_completo)) | set(apodo)
        pais = PAISES.get(jugador.equipo, jugador.equipo)
        elegido, metodo = None, None
        for nombre_metodo, tabla in (("nacionalidad", por_pais.get(pais)), ("nombre", posibles)):
            if tabla is None:
                continue
            nota = tabla["palabras"].map(
                lambda palabras, propias=propias: parecido(palabras, propias))
            encajan = tabla.assign(
                nota=nota,
                igual=tabla["palabras"].map(lambda palabras, apodo=apodo: palabras == apodo),
                linea=tabla["position"].isin(LINEAS[jugador.grupo]))[nota > 0]
            if nombre_metodo == "nombre":      # sin la nacionalidad, nombre y apellido enteros
                encajan = encajan[(encajan["nota"] >= 1.0) & (encajan["palabras"].map(len) >= 2)]
            if len(encajan):
                elegido = encajan.sort_values(
                    ["igual", "nota", "linea", "last_season", "international_caps"],
                    ascending=False).iloc[0]
                metodo = nombre_metodo
                break
        filas.append({"jugador_id": jugador.jugador_id, "nombre": jugador.nombre,
                      "equipo": jugador.equipo,
                      "tm_id": None if elegido is None else int(elegido["player_id"]),
                      "tm_nombre": None if elegido is None else elegido["name"],
                      "metodo": metodo,
                      # para revisar: si el nombre encaja entero y cuantos encajaban
                      "encaje": None if elegido is None else float(elegido["nota"]),
                      "candidatos": 0 if elegido is None else len(encajan)})
    cruce = pd.DataFrame(filas)
    if a_mano.exists():
        correcciones = pd.read_csv(a_mano).set_index("jugador_id")
        nombres = jugadores_tm.set_index("player_id")["name"]
        corregidos = cruce["jugador_id"].isin(correcciones.index)
        cruce.loc[corregidos, "tm_id"] = cruce.loc[corregidos, "jugador_id"].map(
            correcciones["tm_id"])
        cruce.loc[corregidos, "tm_nombre"] = cruce.loc[corregidos, "tm_id"].map(nombres)
        cruce.loc[corregidos, "metodo"] = "a mano"
    cruce["tm_id"] = cruce["tm_id"].astype("Int64")
    return cruce


def _ultima(valoraciones, desde, hasta):
    """Ultima valoracion de cada jugador en un intervalo de fechas (desde incluido, hasta
    incluido), indexada por jugador."""
    en_fecha = valoraciones[(valoraciones["date"] >= desde) & (valoraciones["date"] <= hasta)]
    return en_fecha.sort_values("date").drop_duplicates("player_id", keep="last").set_index(
        "player_id")


def valores(cruce, jugadores_tm, valoraciones):
    """Una fila por jugador del torneo con lo que se sabe de el en el mercado. Quien no
    esta en la fuente sale con todo vacio y su `estado_cruce`:

    - `estado_cruce`: como se encontro su ficha (cruzado por nombre, a mano) o que no esta;
    - edad al empezar el torneo;
    - valor previo: la ultima valoracion anterior al torneo, con su fecha y el club y la
      liga de entonces (la liga queda vacia si el club juega en una que la fuente no
      sigue). `valor_previo_antiguo` avisa de las anteriores a mayo de 2024;
    - `valor_jul_2024`: la revision que Transfermarkt hizo el 18 de julio de 2024 a
      quienes destacaron en el torneo; vacio para el resto;
    - valor en cada control posterior: la ultima valoracion entre el torneo y esa fecha.
    """
    valoraciones = valoraciones.assign(date=pd.to_datetime(valoraciones["date"]))
    tabla = cruce[["jugador_id", "nombre", "equipo", "tm_id"]].copy()
    tabla["tm_id"] = tabla["tm_id"].astype("Int64")
    metodo = cruce.get("metodo", pd.Series(None, index=cruce.index, dtype=object))
    tabla["estado_cruce"] = np.select([tabla["tm_id"].isna().to_numpy(), metodo.eq("a mano")],
                                      [NO_ESTA, CRUZADO_A_MANO], default=CRUZADO)
    ficha = jugadores_tm.set_index("player_id")
    nacimiento = pd.to_datetime(tabla["tm_id"].map(ficha["date_of_birth"]), errors="coerce")
    tabla["fecha_nacimiento"] = nacimiento.dt.date
    tabla["edad"] = (INICIO_DEL_TORNEO - nacimiento).dt.days / 365.25
    # su posicion habitual segun Transfermarkt, para contrastar el puesto en que se le
    # valora cuando reparte el torneo entre dos; no cambia ningun puesto
    tabla["posicion_transfermarkt"] = tabla["tm_id"].map(ficha["sub_position"])

    previa = _ultima(valoraciones, pd.Timestamp.min, INICIO_DEL_TORNEO - pd.Timedelta(days=1))
    tabla["valor_previo"] = tabla["tm_id"].map(previa["market_value_in_eur"])
    fecha = tabla["tm_id"].map(previa["date"])
    tabla["fecha_valor_previo"] = fecha.dt.date
    # vacio, y no falso, para quien no tiene valoracion previa
    tabla["valor_previo_antiguo"] = fecha.lt(VALOR_RECIENTE).astype(object).where(fecha.notna())
    tabla["club"] = tabla["tm_id"].map(previa["current_club_name"])
    tabla["club_id"] = tabla["tm_id"].map(previa["current_club_id"]).astype("Int64")
    tabla["liga"] = tabla["tm_id"].map(previa["player_club_domestic_competition_id"])

    revision = _ultima(valoraciones, *REVISION_DEL_TORNEO)
    tabla[REVISION] = tabla["tm_id"].map(revision["market_value_in_eur"])
    for nombre, fecha in CONTROLES.items():
        # la ultima valoracion hasta el control, si no es de mas de siete meses antes: un
        # jugador retirado o sin seguimiento no arrastra un valor viejo
        hasta = _ultima(valoraciones, max(INICIO_DEL_TORNEO, fecha - VIGENCIA), fecha)
        tabla[f"valor_{nombre}"] = tabla["tm_id"].map(hasta["market_value_in_eur"])
        tabla[f"fecha_valor_{nombre}"] = tabla["tm_id"].map(hasta["date"]).dt.date
    return tabla.reset_index(drop=True)


def corregir_liga(valores_tabla, partidos):
    """Liga en la que jugaba de verdad el club antes del torneo. La fuente da a cada club
    la primera division de su pais aunque ese ano jugara en segunda (Leicester, Levante),
    y en las valoraciones antiguas el club ni siquiera es fiable. Con los partidos de liga
    de 2023/24 (`games`): si la liga tiene partidos y el club no jugo ninguno en casa, la
    liga pasa a "segunda"; si la valoracion previa es antigua, se deja vacia.

    `situacion_liga` dice que hay detras de la columna `liga`: una liga que la fuente sigue,
    una segunda division, una liga que la fuente no sigue (liga vacia) o una valoracion
    antigua (liga vacia). Sin valoracion previa queda vacia."""
    temporada = partidos[(partidos["season"] == TEMPORADA_DE_LIGA_PREVIA)
                         & (partidos["competition_type"] == "domestic_league")]
    con_partidos = set(temporada["competition_id"])
    en_primera = set(zip(temporada["competition_id"], temporada["home_club_id"]))
    clubes = valores_tabla["club_id"].astype("Float64").fillna(-1.0).astype(int)
    en_segunda = np.array([liga in con_partidos and (liga, club) not in en_primera
                           for liga, club in zip(valores_tabla["liga"], clubes)], dtype=bool)
    antigua = valores_tabla["valor_previo_antiguo"].eq(True).to_numpy()
    liga = valores_tabla["liga"].mask(en_segunda, "segunda").mask(antigua)
    con_valor = valores_tabla["valor_previo_antiguo"].notna().to_numpy()
    situacion = np.select([~con_valor, antigua, en_segunda, liga.notna().to_numpy()],
                          ["", VALORACION_ANTIGUA, SEGUNDA, LIGA_SEGUIDA], default=LIGA_NO_SEGUIDA)
    return valores_tabla.assign(liga=liga,
                                situacion_liga=pd.Series(situacion, index=liga.index).replace("", None))


def tabla(jugadores, carpeta=TRANSFERMARKT, referencia=REFERENCIA):
    """Cruce y valores de los jugadores del torneo con las tablas de Transfermarkt de
    `carpeta`, que se descargan si faltan y se comprueban contra el registro de
    `referencia`, donde estan tambien las correcciones a mano del cruce."""
    registro = referencia / transfermarkt.REGISTRO.name

    def leer(nombre):
        return transfermarkt.leer(nombre, carpeta, registro)

    jugadores_tm = leer("players")
    cruce = cruzar(jugadores[["jugador_id", "nombre", "nombre_completo", "equipo", "grupo"]],
                   jugadores_tm, referencia / A_MANO.name)
    valores_tabla = valores(cruce, jugadores_tm, leer("player_valuations"))
    return cruce, corregir_liga(valores_tabla, leer("games"))
