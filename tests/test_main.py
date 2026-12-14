"""Orquestacion de main.py: tablas entre pasos, entradas de cada paso y huellas."""
import numpy as np
import pandas as pd
import pytest

import main


def test_entre_pasos_es_lo_que_se_leeria_del_csv_publicado(tmp_path):
    tabla = pd.DataFrame({"n": [1, 2, 3], "x": [1 / 3, np.nan, 2.123456789],
                          "texto": ["a", None, "c"], "si": [True, False, True],
                          "fecha": pd.to_datetime(["2024-06-14", "2024-07-14", None]).date})
    main.escribir_csv(tabla, tmp_path / "t.csv")
    pd.testing.assert_frame_equal(main.entre_pasos(tabla, 4), pd.read_csv(tmp_path / "t.csv"))
    # el parquet intermedio guarda lo mismo
    main._parquet(main.entre_pasos(tabla, 4), tmp_path / "t.parquet")
    leida = pd.read_parquet(tmp_path / "t.parquet")
    assert leida["x"].tolist()[0] == 0.3333 and pd.isna(leida["x"][1])
    assert not list(tmp_path.glob("*.parcial"))
    # con precision completa la tabla pasa tal cual
    assert main.entre_pasos(tabla, None) is tabla


def test_escribir_csv_con_fin_de_linea_lf(tmp_path):
    main.escribir_csv(pd.DataFrame({"a": [1.0, 2.5]}), tmp_path / "s" / "t.csv")
    assert (tmp_path / "s" / "t.csv").read_bytes() == b"a\n1.0000\n2.5000\n"


def test_la_linea_de_ordenes_conserva_los_pasos():
    assert list(main.PASOS)[:2] == ["datos", "muestra"]
    assert {"datos", "muestra", "jugadores", "indice", "onces", "mercado",
            "infravalorados", "porteros", "cifras", "web"} == set(main.PASOS)
    # las cifras salen de todo lo demas, y la pagina, de las tablas y de las cifras
    assert list(main.PASOS)[-2:] == ["cifras", "web"]
    assert set(main.ENTRADAS) == set(main.PASOS)
    # cada productor declarado es un paso, y cada paso con tablas para otros dice cuales
    for paso, entradas in main.ENTRADAS.items():
        for carpeta, _, productor in entradas:
            assert hasattr(main.Rutas(), carpeta), paso
            assert productor is None or productor in main.PASOS, paso
            assert productor in (None, "muestra") or productor in main.DEJA, paso


# --- entradas y huellas con dos pasos inventados -------------------------------------------

@pytest.fixture
def dos_pasos(tmp_path, monkeypatch):
    """Un paso `a` que deja `a.parquet` y un paso `b` que lo lee, con el codigo de `a` en un
    fichero que la prueba puede cambiar."""
    codigo = tmp_path / "codigo_de_a.py"
    codigo.write_text("VERSION = 1\n", encoding="utf-8")
    ejecutados = []

    def paso_a(rutas, avisar=print):
        ejecutados.append("a")
        main._parquet(pd.DataFrame({"v": [1.0]}), rutas.intermedio / "a.parquet")
        main._registrar("a", rutas)

    def paso_b(rutas, avisar=print):
        ejecutados.append("b")
        pd.read_parquet(rutas.intermedio / "a.parquet")

    monkeypatch.setattr(main, "PASOS", {"a": paso_a, "b": paso_b})
    monkeypatch.setattr(main, "ENTRADAS", {"a": [], "b": [("intermedio", "a.parquet", "a")]})
    monkeypatch.setattr(main, "DEJA", {"a": ("intermedio", ["a.parquet"])})
    monkeypatch.setattr(main, "CODIGO", {"a": [codigo]})
    rutas = main.Rutas(intermedio=tmp_path / "intermedio", salidas=tmp_path / "salidas")
    return rutas, codigo, ejecutados


def test_se_rehace_la_entrada_que_falta(dos_pasos):
    rutas, _, ejecutados = dos_pasos
    main.ejecutar(["b"], rutas, avisar=lambda *_: None)
    assert ejecutados == ["a", "b"]
    assert main.vigente("a", rutas)
    # con la tabla vigente no se rehace
    main.ejecutar(["b"], rutas, avisar=lambda *_: None)
    assert ejecutados == ["a", "b", "b"]


def test_cambiar_el_codigo_invalida_la_tabla(dos_pasos):
    rutas, codigo, ejecutados = dos_pasos
    main.ejecutar(["a"], rutas, avisar=lambda *_: None)
    assert main.vigente("a", rutas)
    codigo.write_text("VERSION = 2\n", encoding="utf-8")
    assert not main.vigente("a", rutas)
    main.ejecutar(["b"], rutas, avisar=lambda *_: None)
    assert ejecutados == ["a", "a", "b"] and main.vigente("a", rutas)


def test_una_tabla_cambiada_o_borrada_no_esta_vigente(dos_pasos):
    rutas, _, _ = dos_pasos
    main.ejecutar(["a"], rutas, avisar=lambda *_: None)
    main._parquet(pd.DataFrame({"v": [2.0]}), rutas.intermedio / "a.parquet")
    assert not main.vigente("a", rutas)
    main.ejecutar(["a"], rutas, avisar=lambda *_: None)
    (rutas.intermedio / "a.parquet").unlink()
    assert not main.vigente("a", rutas)


def test_rehacer_ignora_las_tablas_vigentes(dos_pasos):
    rutas, _, ejecutados = dos_pasos
    main.ejecutar(["b"], rutas, avisar=lambda *_: None)
    main.ejecutar(["b"], rutas, rehacer=True, avisar=lambda *_: None)
    assert ejecutados == ["a", "b", "a", "b"]


def test_falta_un_dato_del_repositorio(dos_pasos, monkeypatch):
    rutas, _, _ = dos_pasos
    monkeypatch.setitem(main.ENTRADAS, "b", [("referencia", "no_existe.csv", None)])
    with pytest.raises(main.ErrorEntradas, match="no_existe.csv"):
        main.ejecutar(["b"], rutas, avisar=lambda *_: None)


def test_las_opciones_de_mantenimiento_no_ejecutan_pasos(monkeypatch):
    llamados = []
    monkeypatch.setattr(main, "ejecutar", lambda *a, **k: llamados.append("ejecutar"))
    monkeypatch.setattr(main.muestra, "adoptar_lotes", lambda *a, **k: llamados.append("adoptar"))
    assert main.main(["--adoptar-muestra"]) == 0
    assert llamados == ["adoptar"]


def test_la_ayuda_explica_las_opciones(capsys):
    with pytest.raises(SystemExit):
        main.main(["--help"])
    ayuda = capsys.readouterr().out
    for opcion in ("--paso", "--salidas", "--intermedio", "--rehacer", "--liberar-espacio",
                   "--adoptar-muestra"):
        assert opcion in ayuda
