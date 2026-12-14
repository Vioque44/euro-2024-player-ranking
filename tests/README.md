# Pruebas

```
pytest                       # todo (con los datos en disco, unos tres minutos)
pytest -m "not datos"        # solo lo que no necesita datos: la mecanica con datos inventados
pytest -m "not instantanea"  # todo salvo las fotos del resultado actual
```

Ninguna prueba sale a la red: `conftest.py` bloquea `requests.get` para toda la suite. Las
pruebas con datos se omiten, con el motivo y la orden que los genera, si falta alguno de los
ficheros que leen. Un aviso (`warning`) se trata como un fallo (`pytest.ini`).

## Marcas

| Marca | Que comprueba | Si falla tras un cambio de metodo aprobado |
|---|---|---|
| (sin marca) | Definiciones y mecanica con datos inventados: percentiles, pesos, minutos, metricas, modelo de paradas, orquestacion | Es un error, salvo que el cambio sea justo esa definicion |
| `datos` | Necesita los datos de `data/` | Se combina con una de las tres siguientes |
| `invariante` | Lo que cumple cualquier metodo: el puesto es el orden de la nota, los puntos del detalle suman la nota del juego, claves unicas, minutos de cada equipo, salidas reproducibles | Es un error |
| `hecho_externo` | Hechos del torneo comprobables fuera del proyecto: 107 goles, maximos goleadores, 690 minutos de Inglaterra, partidos jugados, valores de Transfermarkt | Es un error de datos o de definicion |
| `instantanea` | El resultado actual del metodo: nombres en un puesto, recuentos, la lista de infravalorados, el contraste con los onces | Se regenera (abajo) |

## Regenerar las instantaneas

Una instantanea fija el resultado de hoy, no un criterio de acierto: el contraste con los onces
del torneo, por ejemplo, no decide si el ranking es bueno. Cuando se aprueba un cambio de
metodo:

1. Regenerar las salidas: `python main.py --paso <paso>` (o `python main.py`) y revisar en
   `outputs/` lo que cambia.
2. `pytest -m instantanea` y, en cada fallo, sustituir el valor esperado por el nuevo, con el
   comentario actualizado si explica el valor. No se ajusta el metodo para que salgan los
   nombres esperados.
3. Anotar en el mensaje del commit que instantaneas cambian y por que.

## Reproducibilidad

`test_reproducibilidad.py` ejecuta los pasos de `main.py` en una carpeta temporal y compara byte
a byte todas las salidas con `outputs/`, y el README que sale de ellas con el publicado. Si
falla, el codigo ha cambiado sin regenerar la salida: el mensaje dice que paso ejecutar. Lee la
muestra amplia y las tablas de porteros de `data/intermedio/muestra`, que tienen que estar
vigentes (`python main.py --paso porteros`).

## Documentacion

El README no se edita a mano: sale de `docs/README.plantilla.md` y de las cifras que calcula
`euro2024/cifras.py` con las salidas (`python main.py --paso cifras`). `test_documentacion.py`
comprueba que la plantilla solo pide cifras que se calculan y que el diccionario de datos
explica todas las columnas de todas las salidas.

## Web de resultados

La pagina de `web/` tampoco se edita a mano: `web/index.html` y `web/datos/datos.js` salen de
`web/plantilla.html` y de las tablas de `outputs/` (`python main.py --paso web`).
`test_web.py` no necesita los datos de `data/raw` y comprueba:

- la regla del once del ranking con jugadores inventados (cada hueco, para el mejor de los que
  jugaron en esa posicion; nadie se coloca donde no jugo) y, con las tablas publicadas, que el
  once respeta la posicion de cada jugador;
- que todo lo que sale en las tablas (puestos, bloques, estadisticas, motivos, situaciones)
  tiene nombre en ingles, y que los datos de la pagina son los de las tablas;
- que la pagina publicada y sus datos son los que genera el codigo, que la plantilla solo pide
  cifras que se calculan, que el flujo que ensena es el de `main.py` y que no carga nada de
  fuera;
- las fotografias: la ficha de Wikidata tiene que ser la del jugador (identificador de
  Transfermarkt y fecha de nacimiento), solo se aceptan licencias que permiten reutilizarlas, y
  cada foto publicada tiene su procedencia y su huella en `data/referencia/fotos.csv`.

`test_reproducibilidad.py` rehace ademas la pagina con el resto de pasos y la compara byte a
byte con la publicada.
