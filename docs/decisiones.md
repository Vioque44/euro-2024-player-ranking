# Registro de decisiones

Inventario de las decisiones metodológicas del proyecto. Cada entrada dice qué se decidió y
por qué, qué señaló la revisión interna y qué se resolvió. Los informes completos de revisión
son notas de trabajo y no se publican; este registro resume lo que señalaron.

Estados: **cerrada** (decidida y aplicada), **aprobada** (decidida, falta aplicarla o
terminarla), **pendiente** (falta la decisión).

Última actualización: 14 de diciembre de 2026 (D35: Pepe en el once, puesto a mano, y el radar de los porcentajes que no cuentan).

## Qué está vigente hoy

Las entradas de más abajo conservan la historia de cada decisión, con las propuestas que se
descartaron. Lo que se aplica hoy, con el fichero donde está, es esto; donde una entrada
antigua diga otra cosa, manda esta tabla y la entrada D32.

| Asunto | Vigente | Dónde | Entradas |
|---|---|---|---|
| Quién entra en el ranking | 270 minutos en el torneo y 180 en su puesto, contando en él los ratos de menos de 90 minutos en otros puestos: 174 jugadores | `configuracion.py`, `indice.en_sus_puestos` | D07, D09, D32 |
| Nota del juego | Percentil de cada estadística entre los del puesto; media por dimensión; percentil de esa media entre los del puesto; media de las dimensiones con los pesos declarados | `indice.py`, `plantillas.py` | D16, D17, D32 |
| Porcentajes con pocos intentos | No cuentan con menos de cinco intentos (ni sin intentos) | `indice.INTENTOS_MINIMOS` | D32 |
| Nota | 90 % nota del juego y 10 % participación (percentil de los partidos equivalentes) | `configuracion.PESO_PARTICIPACION` | D28 |
| Etiquetas | Una sola: tercio superior del puesto, con la parte de las réplicas en que se conserva. Ninguna para porteros. Sin umbrales fijos de nota | `indice.TERCIO_SUPERIOR`, `indice.permanencia` | D20, D32 |
| Incertidumbre | Una cifra de margen por puesto, por remuestreo de partidos | `indice.remuestrear`, `indice.margenes` | D21, D31, D32 |
| Porteros | Se ordenan por la nota, con sus tiros, sus goles evitados y el margen de estos; su orden no se distingue del azar y así se declara | `porteros.py`, `indice.py` | D15, D31 |
| Posesión | Acciones defensivas ajustadas por la posesión del rival. El volumen con balón no se ajusta en la nota; se publica el puesto a igualdad de posesión | `ajuste.py` | D14, D31, D32 |
| Infravalorados | Menor de 30 años, valor de dos tercios o menos del esperado con las ligas separadas y con las ligas agrupadas, y en el tercio superior de su puesto. Una sola categoría | `infravalorados.py` | D26, D32 |
| Cifras del README | Las calcula el código; el README sale de una plantilla | `cifras.py`, `docs/README.plantilla.md` | D32 |
| Web de resultados | Enseña las tablas publicadas, sin calcular nada; la página sale de una plantilla y de las mismas cifras. Sin clasificación general. Un once por huecos: cada hueco, para el de mejor nota de ese puesto que jugó en ese lado del campo, salvo uno puesto a mano (Pepe de central derecho). El radar dibuja, fuera de la nota, el percentil que tendría un porcentaje con pocos intentos | `web.py`, `fotos.py`, `web/` | D22, D33, D34, D35 |

## Datos

**D01. Fuente y versión.** StatsBomb Open Data, leído en un commit fijo del repositorio
(`configuracion.COMMIT_DATOS`); los datos no se suben al repositorio.
*Por qué:* reproducibilidad y licencia. *Revisión:* correcta. *Estado:* cerrada.

**D02. Muestra amplia.** Para estimar lo que 51 partidos no permiten se usan otras diez
competiciones masculinas absolutas de los datos abiertos (1.814 partidos más): Mundiales
2018 y 2022, Eurocopa 2020, Copa América 2024, Copa África 2023 y cinco ligas de 2015/16.
De la Bundesliga 2015/16 solo hay los 34 partidos del Bayer Leverkusen. La Indian Super
League 2021/22 también está completa y se deja fuera por nivel de juego (al principio se
omitió por descuido; el criterio se declara el 13-12-2026).
*Revisión:* correcta con cambios. Las competiciones no se recogieron con el mismo criterio
(intercepciones por partido: 2,20 veces las de la Eurocopa 2024 en La Liga 2015/16;
salidas del portero: 0,19 veces en el Mundial 2018).
*Decisión (13-12-2026):* aplicar lo que propuso la revisión. *Aplicado:* los percentiles de la
nota se calculan solo con la Eurocopa 2024, y lo que se mide en la muestra amplia
(fiabilidad, ajuste por posesión, márgenes) se calcula dentro de cada competición.
*Estado:* cerrada.

**D03. Los ficheros originales de la muestra amplia no se conservan.** Se traen, se
reducen a tablas compactas y se borran. *Por qué:* fue un requisito del proyecto.
*Revisión:* correcta. *Estado:* cerrada. *Actualización (13-12-2026, D31):* el programa ya no
los borra por su cuenta; se borran solo si se pide (`python main.py --liberar-espacio`),
porque sin ellos un lote de la muestra no se puede rehacer sin descargarlo otra vez. En el
equipo del proyecto ya están borrados.

## Minutos y puestos

**D04. Minutos reconstruidos con los eventos**, no con las horas de las alineaciones.
*Revisión:* correcta; la detección de titulares por el motivo «Starting XI» fallaba en dos
partidos de la muestra amplia. *Aplicado (13-12-2026):* es titular quien tiene un tramo de
posición que empieza con el partido; salen once por equipo en los 3.730 equipos-partido.
*Estado:* cerrada.

**D05. Escala nominal de minutos.** Un partido completo son 90 minutos con independencia
del tiempo añadido. *Revisión:* correcta; pide declarar que un «90» real dura entre 94 y
102 minutos según la competición. *Decisión:* aplicar lo que propuso la revisión.
*Estado:* cerrada; declarado en el README.

**D06. No se descuentan las salidas momentáneas para ser atendido.** *Por qué:* los
minutos oficiales tampoco las descuentan, y así quien jugó tres partidos enteros no se
queda fuera del corte por unos segundos. Son 72 ausencias y 41,5 minutos en todo el
torneo; como mucho, el 0,74 % de los minutos de un jugador. *Revisión:* correcta.
*Decisión:* mantener y explicar la decisión en la metodología.
*Estado:* cerrada; explicado en el README.

**D07. Mínimo de 270 minutos nominales para entrar en el ranking** (177 jugadores los
alcanzan; 174 tienen además 180 en su puesto y entran, D32).
*Revisión:* correcta con cambios; proponía bajar a 200 o declarar el efecto: en las ocho
selecciones eliminadas en la fase de grupos solo entra quien jugó todos los minutos.
*Decisión (13-12-2026):* mantener 270. *Estado:* cerrada; el efecto se declara
en el README.

**D08. Seis grupos de posición:** portero, central, lateral, centrocampista,
mediapunta/extremo y delantero. *Revisión:* correcta con cambios; mantener los seis y
publicar el subrol, porque el rol sesga algunas métricas (carrileros, dos puntas).
*Decisión:* aplicar lo que propuso la revisión. *Aplicado (13-12-2026):* columna `subrol` en
`jugadores.csv` y `ranking.csv` (`configuracion.SUBROL_DE_POSICION`). *Comprobado en la
revisión con la plantilla definitiva:* carrilero 45,4 frente a lateral 51,7; interior 46,6
frente a doble pivote 51,7; dos puntas 38,1 frente a punta único 54,3; y los dos jugadores
de banda de un 4-4-2 (Eslovenia) son los dos últimos de su grupo. Se declara en el README.
*Estado:* cerrada.

**D09. Puesto del jugador.**
*Regla (13-12-2026):* cada jugador se evalúa en su puesto (el ideal o el que más
ha jugado) y se añade que puede jugar en otros puestos, con el rendimiento que tuvo en
ellos. Cómo se enseña en la web queda por definir.
*Aplicado:* el tiempo por posición se reconstruye con el comienzo de cada tramo y el
tiempo en el campo (ya no se duplica en las prórrogas); el puesto principal es el de más
minutos; el índice usa solo los partidos en los que ese fue su puesto del día, y
`otros_puestos.csv` da la nota en los demás puestos con 90 minutos o más.
*Revisión (tercera):* regla defendible; la aplicación mezclaba dos unidades (el
puesto se elegía por minutos de tramo y las estadísticas se sumaban por puesto del día).
Propone sumar las estadísticas por tramo de posición, exigir 180 minutos en el puesto
además de los 270 totales (salen McTominay, Gvardiol, Güler y Ayhan) y dar nota en un
puesto secundario solo con 180 minutos o más.
*Decisión (13-12-2026):* aplicar lo que propuso la revisión. *Aplicado:* cada acción cuenta en la
posición que ocupaba el jugador en ese momento (`metricas.CLAVES`), con los mínimos de
`configuracion.MINUTOS_EN_EL_PUESTO`; `otros_puestos.csv` lista lo jugado fuera del puesto
principal desde 90 minutos y da nota desde 180.
*Comprobado:* con el puesto del día, Olmo salía 17.º de 30 por nota, porque sus partidos
ante Georgia y Alemania contaban enteros como centrocampista; contando cada acción en la
posición que ocupaba es 3.º (334 de sus 426 minutos son de mediapunta). Valorar todo el
torneo con la plantilla del puesto principal le deja también 3.º; esa otra cuenta solo
mueve tres puestos o más a 13 jugadores (Rabiot, Depay y Nuno Mendes entre ellos).
*Desempate con Transfermarkt:* la receta de la revisión pedía, para quien pasa menos del
60 % de su tiempo en su puesto, contrastarlo con su posición habitual en Transfermarkt.
Comprobado al cruzar los datos de mercado: en los cuatro del ranking (Saka, Mbappé, Yılmaz
y Ndoye) coincide con el puesto en que se les valora, así que no cambia nada. Se publica
como columna (`posicion_transfermarkt` en `mercado.csv`) y el ranking marca a esos cuatro
(`puesto_repartido`). Mbappé es delantero por 14 minutos: su nota es 45 como delantero y
63 como extremo.
*Actualización (14-12-2026, D33):* la ficha de cada jugador en la web enseña lo que jugó
fuera de su puesto principal desde 90 minutos, con su nota desde 180, y marca a quien pasó
menos del 60 % de su tiempo en su puesto. *Estado:* cerrada.

## Definiciones de las estadísticas

**D10. Penaltis.**
*Regla (13-12-2026):* los penaltis cuentan dentro de las métricas de juego,
porque valen eliminatorias e influyen en la valoración del partido.
*Revisión (tercera):* defendible con condiciones. Contar el gol entero premia ser el
lanzador designado y deja sin coste el penalti fallado (Havertz pasaba a primer delantero
con cero goles de jugada; el fallo de Cristiano Ronaldo no le restaba). Propone contar el
gol de penalti menos 0,78 por lanzamiento, mantener el xG sin penaltis, llevar los
penaltis a puerta a los goles evitados del portero (parada +0,80; gol −0,20) y dejar
fuera las tandas. Con 1 a 5 lanzamientos no se puede hablar de especialista: harían falta
unos 60.
*Decisión (13-12-2026):* aplicar lo que propuso la revisión. *Aplicado:* la plantilla usa los
goles netos (`goles_netos`: los de jugada más el saldo de penaltis, gol menos su xG); el
xG y los tiros siguen sin penaltis; los penaltis a puerta entran en los goles evitados del
portero; la tanda no cuenta. `goles` conserva el recuento real. *Estado:* cerrada.

**D11. Pase y conducción progresivos con las distancias de Wyscout** (30, 15 o 10 metros
según la zona), solo pases completados en juego. *Revisión:* correcta; es un híbrido,
porque Wyscout cuenta también los fallados. *Estado:* cerrada.

**D12. Aproximaciones propias de métricas de proveedor.** *Revisión:* correcta con
cambios. *Decisión:* corregir los errores. *Aplicado (13-12-2026)* y verificado en la
tercera revisión:
- Intercepciones: se añaden las que StatsBomb anota como pase de tipo «Interception»
  (347 de 1.156 en la Eurocopa). Se calculan dos recuentos, todas y solo las ganadas. La
  revisión recomienda usar todas: es lo que suma la métrica de StatsBomb, se repite más y
  evita decidir qué es «ganar» una intercepción. *Decisión (13-12-2026):* todas.
- xGBuildup: quedan fuera las intervenciones enteras que acaban en el tiro o en el pase de
  asistencia. Pasa del 95,5 % al 76 % del xGChain (44 % en delanteros).
- Toques en el área: se cuentan las intervenciones con balón dentro del área rival, una
  por intervención, en lugar de las recepciones.
- Salidas del portero: la métrica cuenta todas las salidas (evento «Keeper Sweeper») y se
  llama `salidas`; `salidas_fuera_area` cuenta solo las 20 de 130 que ocurren fuera.
- Distancias: se miden en un campo de 105 × 68 m en lugar de tratar las unidades de
  StatsBomb como yardas.

*Estado:* cerrada.

**D13. Posesión = parte de los pases del partido que da cada equipo.**
*Revisión:* correcta (correlación 0,98 con el tiempo de balón). *Estado:* cerrada.

**D14. Ajuste por posesión de las acciones defensivas.** El factor sigmoide de StatsBomb
(2014) sobrecorregía. *Decisión (13-12-2026):* la fórmula de la revisión.
*Aplicado:* acción × (0,5 / posesión del rival) ^ exponente, partido a partido, con 0,5
para despejes y bloqueos, 0,3 para entradas e intercepciones y sin ajuste para las
recuperaciones tras presión ni las contrapresiones (`euro2024/ajuste.py`). Las presiones
llevan 0,7: la cuarta revisión comprobó por puesto que solo entran en la
plantilla de mediapuntas, extremos y delanteros, y que en ellos 0,5 se quedaba corto.
Comprobado en la muestra amplia, en conjunto y por puesto (`outputs/ajuste_posesion.csv`):
dentro del mismo jugador, la relación de las presiones con la posesión pasa de −0,29 a
+0,02 en mediapuntas y extremos y de −0,34 a −0,05 en delanteros; la de los despejes de
los centrales, de −0,14 a +0,01. *Estado:* cerrada.

**D15. Portero.**
*Regla (13-12-2026):* evaluar a los porteros por su fiabilidad con el balón y
por sus paradas (goles evitados), contando también salidas e intercepciones; de acuerdo
con tres bloques más penaltis, presentados por tramos y con su margen.
*Revisión (tercera):* los tres bloques están bien, pero cinco de las seis métricas
actuales de área y de pie miden al equipo. Propone: paradas con el modelo propio; área con
el porcentaje de balones altos cortados y las salidas más achiques; pie con una sola
métrica, pases completados sobre lo esperado. Ningún orden entre porteros se sostiene:
publicaría solo la nota del torneo y etiquetas («destacado», «sin diferencias
apreciables», «bajo»), sin índice ni puesto.
*Decisión (13-12-2026):* aplicar lo que propuso la revisión. *Aplicado* (`euro2024/porteros.py`,
con la receta de la cuarta revisión): modelo propio posterior al disparo (pérdida
logarítmica 0,427 frente a 0,599 del xG previo, en 15.027 tiros), porcentaje de balones
altos cortados, salidas y achiques, y pases completados sobre lo esperado. Los porteros no
llevan índice ni puesto: nota y etiqueta, que sale de repetir el torneo 20.000 veces
moviendo cada métrica dentro de su error. Destacados: Maignan, Oblak, Unai Simón y
Verbruggen; bajos: Livaković, Nita y Sommer; los otros 14, sin diferencias apreciables.
*Cambio (13-12-2026, después):* no se comparte que a los porteros no se les pueda
ordenar. Se les ordena por su nota, como a los demás puestos, y se deja dicho que en los
otros puestos hay más datos y la valoración es mejor. *Aplicado:* los 21 porteros llevan
puesto y percentil (con la participación de D28: 1.º Maignan, 2.º Oblak, 3.º Unai Simón,
4.º Verbruggen; 20.º Sommer, 21.º Livaković); desaparecen las etiquetas, la repetición del
torneo y `etiquetas.py`.
*Lo que se declara:* las paradas, que son el 60 % de la nota del juego (el 54 % de la
nota), salen de entre 10 y 36 tiros a puerta por portero (la mediana es 17), y las salidas
y achiques, de entre 1 y 11 acciones. Un jugador de campo del ranking da entre 48 y 562
pases (mediana 200). En los demás puestos la valoración es más firme.
*Revisión (séptima):* aprobada con modificaciones. Sigue considerando que el orden es
débil, pero lo ve defendible si se declara mejor: recalculó la nota de cada portero con un
gol encajado más y con uno menos, y el puesto se mueve una mediana de 7 de los 21
(Rajković, 9.º con 10 tiros a puerta, iría del 5.º al 19.º; el primero, del 1.º al 3.º).
El proyecto lo ha comprobado, también con la participación en partidos equivalentes, y
sale lo mismo. Pide publicar junto a la nota los tiros a puerta
y los goles evitados (*aplicado:* columnas `tiros_a_puerta_recibidos` y `goles_evitados`
en `ranking.csv`), decir el caso de Mamardashvili (está en cuatro de cinco onces del
torneo y aquí es 15.º: 10.º en goles evitados por tiro, el peor con el pie y una sola
salida; además el modelo propio espera 9,8 goles de sus tiros y el de Opta 12,7) y no
aplicar a los porteros la leyenda 60/70, o avisar al lado: cuatro pasan de 70 con la nota
menos firme del proyecto. Deja como opción medir las paradas por 90 minutos en lugar de por
tiro, con lo que Mamardashvili sería 2.º en paradas; no lo cambiaría por defecto.
*Pendiente:* la leyenda en los porteros (se resolverá con la web). La octava revisión,
de verificación, la da por aprobada sin objeciones.
*Estado:* cerrada.

## Plantillas, pesos y nota

**D16. Plantillas de métricas por puesto.** *Revisión:* correcta con cambios: revisar
equivalencias, añadir regates y porcentaje aéreo, fusionar las redundantes.
*Decisión:* aplicar lo que propuso la revisión. *Aplicado (13-12-2026)* en
`euro2024/plantillas.py`: fuera el xGBuildup del central y el número de tiros (el xG ya
lo incluye); entran las recuperaciones tras presión en el lateral, los regates en el
centrocampista y el porcentaje aéreo en el delantero. La revisión del resultado dio la
plantilla exacta, con seis cambios más:
fuera los pases clave donde ya está el xA (centrocampista, mediapunta/extremo y
delantero), fuera las progresiones al último tercio del centrocampista y las conducciones
progresivas del mediapunta/extremo, y porcentaje de éxito en el regate en lugar de las
pérdidas en el desborde. Límites que se declaran: Saliba queda 40.º de 46 centrales (los
eventos miden lo que el central hace, no lo que evita), y los delanteros que juegan con
dos puntas tienen unos 16 puntos menos de nota media que los de punta único (son cuatro,
de Eslovenia y Georgia). *Estado:* cerrada.

**D17. Pesos.** La fórmula «relación con el resultado × fiabilidad» y la propuesta de las
fichas quedan descartadas. *Decisión:* aplicar lo que propuso la revisión. *Aplicado:* perfil
declarado por puesto, pesos iguales dentro de cada dimensión y el puesto de cada jugador
con otros dos repartos (`puesto_dimensiones_iguales`, `puesto_metricas_iguales`).
*Estado:* cerrada.

| Puesto | Reparto entre dimensiones |
|---|---|
| Portero | Paradas 60 / Dominio del área 15 / Juego con el pie 25 (sujeto a D15) |
| Central | Defensa 40 / Juego aéreo 20 / Salida de balón 40 |
| Lateral | Defensa 35 / Progresión 30 / Creación 25 / Seguridad 10 |
| Centrocampista | Recuperación 30 / Seguridad 15 / Progresión 35 / Creación 20 |
| Mediapunta/Extremo | Finalización 30 / Creación 35 / Desborde 25 / Sin balón 10 |
| Delantero | Finalización 55 / Asociación 20 / Juego de espaldas 10 / Presión 15 |

**D18. Corrección de la nota por lo poco que se jugó (retirada).** Durante el 13-12-2026
se programaron tres versiones de un índice que acercaba la nota a la media cuando el
jugador había jugado poco: con la fiabilidad de cada estadística frente a los compañeros
de línea, con una medida directa y, por recomendación de la cuarta revisión,
con una constante K por puesto estimada en torneos simulados con las cuatro ligas
completas de la muestra amplia (K de 1,8 a 4,4 partidos). La verificación final dio esa
última por bien calibrada.
*Decisión (13-12-2026):* retirarla. El proyecto evalúa el rendimiento en esta
competición, y un índice calibrado con ligas de otros jugadores y de otro año responde a
otra pregunta (cuánto de la nota se mantendría con más partidos). *Aplicado:* se eliminan
el índice, la simulación (`simulacion.py`) y la fiabilidad por estadística. *Estado:* cerrada.

**D19. Nota por partido.** *Decisión:* aplicar lo que propuso la revisión. *Aplicado:* mínimo de
45 minutos; es un dato descriptivo (`notas_partido.csv`) y el ranking no sale de su media.
*Estado:* cerrada.

**D20. Finalidad y cifra del ranking.**
*Decisión (13-12-2026):* el proyecto evalúa lo que cada jugador hizo en esta
competición, no lo bueno que es. *Aplicado* (`euro2024/indice.py`): una sola cifra, la
nota del torneo (percentiles de lo que hizo en su puesto, entre los jugadores con minutos
suficientes, con los pesos de la plantilla), y el ranking de cada puesto se ordena por
ella. Sale solo de los 51 partidos del torneo.
*Escala:* las notas no son de examen: 50 es el jugador medio del puesto y la mejor de un
jugador de campo es 76, porque nadie es de los mejores en todo. Junto a la nota se
publica «mejor que el X % de los de su puesto» (`percentil_nota`) y la leyenda 50 media,
60 notable, 70 excepcional (la revisión desaconsejaba el percentil porque exagera
diferencias mínimas; se decidió dejar las dos cosas).
*Consecuencia que se declaraba:* esa nota no corregía que unos jugaran más que otros.
Quien hizo tres partidos muy buenos podía quedar por delante de quien sostuvo un nivel
algo menor durante siete: Baumgartner (287 minutos) quedaba por delante de Yamal (494), y
Pepe (404) por delante de Laporte (525). Después se decidió que los minutos cuenten
(D28): la nota de esta decisión pasa a llamarse nota del juego (`nota_juego`) y la nota
del ranking le añade la participación. *Estado:* cerrada.

**D21. Incertidumbre (retirada para los jugadores de campo).** Se programaron un margen
de error por jugador y, después, etiquetas (destacado, en el grupo, bajo), los dos
calculados con la simulación de D18. *Decisiones (13-12-2026):* primero se eliminó el
margen, por considerar que no aportaba nada; al retirar la simulación desaparecen también
las etiquetas de los jugadores de campo. Los porteros conservan las suyas (D15), que no
dependen de la simulación: salen del número de tiros, pases y balones altos que cada
portero tuvo en el torneo. La revisión había pedido no quitar esta información; la
advertencia que queda para el lector es la de D20. Más tarde se decidió ordenar también a
los porteros (D15) y sus etiquetas se eliminaron: el proyecto ya no publica ninguna.
*Estado:* cerrada.

**D22. El ranking se presenta por puesto, sin clasificación general.**
*Revisión:* correcta. *Estado:* cerrada.

**D28. Participación: llegar lejos cuenta en la nota.**
*Decisión (13-12-2026):* los jugadores que más jugaron en el torneo tienen que
quedar mejor valorados. La razón, tras leer la revisión: llegar más lejos es jugar partidos
de más nivel, en los que destacar es mucho más difícil, así que hay que premiar las dos
cosas, el rendimiento y haber llegado lejos. No se distingue entre la fase de grupos y las
eliminatorias: en la fase de grupos también hay que rendir para pasar, y todos los
partidos cuentan lo mismo.
*Aplicado* (`euro2024/indice.py`, `PESO_PARTICIPACION` en `configuracion.py`), con el
peso del 10 %, confirmado el mismo día:

    nota = 0,90 × nota del juego + 0,10 × participación

La nota del juego es la de D20 (lo que el jugador hizo por cada 90 minutos). La
participación es el percentil, entre los jugadores del ranking de su puesto, de sus
partidos equivalentes: de cada partido cuenta la parte que estuvo en el campo, y un
partido entero vale 1 dure 90 minutos o 120. Va de 0 a 100, como todo lo demás, y tiene
media 50, así que la escala de la nota no cambia. Se cuentan todos sus partidos, no solo
lo jugado en su puesto. El ranking publica las cuatro cifras (`nota`, `nota_juego`,
`participacion`, `partidos_equivalentes`) y el puesto que tendría cada jugador sin contar
la participación (`puesto_juego`). No se aplica a la nota por partido, ni a lo jugado en
otros puestos, ni a los jóvenes de fuera del ranking (D27).
La primera versión medía la participación en minutos; la séptima revisión encontró que eso
premiaba las prórrogas (su punto 3, más abajo) y se decidió pasar a partidos
equivalentes.
*Por qué así y no de otra forma:* acercar a la media la nota de quien jugó poco es lo que
se retiró en D18 y, además, no premia a quien jugó mucho; subir el mínimo de minutos deja
jugadores fuera, pero no ordena a los que quedan; contar totales en lugar de acciones por
90 minutos mezcla en cada estadística lo que se hizo con lo que se jugó y deja de saberse
cuánto pesa cada cosa.
*Qué cambia con cada peso* (puestos que se mueve un jugador respecto al orden por juego):

| Peso | Cambio medio | Cambio máximo | Jugadores que cambian 3 puestos o más (de 173) |
|---|---|---|---|
| 5 % | 1,0 | 6 | 18 |
| 10 % | 2,0 | 8 | 53 |
| 15 % | 2,8 | 15 | 70 |
| 20 % | 3,6 | 18 | 93 |

Con el 10 %: Yamal (5,3 partidos equivalentes) pasa a ser el primer mediapunta/extremo y
Baumgartner (3,2), que tiene mejor nota del juego, queda segundo; Laporte pasa a Pepe;
Maignan (6 partidos) pasa a Oblak (4) en la portería; Kane sube de 8.º a 4.º delantero y
Højlund baja de 3.º a 7.º; Rice sube de 14.º a 7.º centrocampista, Stones de 21.º a 13.º
central y Saliba de 40.º a 32.º; Barella baja de 6.º a 12.º y Vertonghen de 10.º a 17.º. La
diferencia máxima entre quien más jugó y quien menos es de entre 8 y 10 puntos de nota,
según el puesto. De media, los jugadores de las ocho selecciones eliminadas en la fase de
grupos pierden 2,9 puntos y los de las dos finalistas ganan 2,9.
*Límite que se declara:* la participación mide sobre todo hasta dónde llegó la selección.
Quien jugó enteros los tres partidos de una selección eliminada en la fase de grupos no
pasa del percentil 18, y los cuatro ingleses que jugaron enteros los siete tienen el
máximo. En el portero, que no se cambia, es casi solo el recorrido de su selección. La
nota del juego no sabe contra quién se juega: una acción vale lo mismo ante cualquier
rival, y la dificultad de las rondas finales solo se reconoce por esta vía, contando
partidos.
*Revisión (séptima, recibida después de fijar el peso y hecha sobre la versión en
minutos):* aprobada con modificaciones.
(1) *El peso.* El 10 % es el correcto: es el mayor con el que la participación solo
reordena a jugadores cuyo juego no se distingue. Midió el ruido de la nota del juego
remuestreando los partidos de cada jugador (6,5 puntos de error típico en jugadores de
campo, 16,5 en porteros). Con el 10 % la participación da la vuelta a 210 parejas de
jugadores y solo en una la diferencia de juego supera ese ruido (Calafiori frente a
Guéhi); con el 15 % son 22 y con el 20 %, 57. Los onces del torneo no sirven para fijarlo:
el acuerdo con ellos sube con cualquier peso porque premian lo mismo.
(2) *La justificación.* No comparte que jugar más signifique haber jugado mejor: los
minutos que jugó la selección explican el 80 % de las diferencias de participación, y la
parte de esos minutos que jugó cada uno (la confianza del seleccionador) apenas añade
nada. Además hay doble conteo: en centrocampistas y laterales la nota del juego ya favorece
a las selecciones que llegaron lejos (0,50 y 0,44 de correlación de rangos con los minutos
de la selección) y la participación suma el mismo efecto encima. De media, los eliminados
en la fase de grupos pierden 3,0 puntos y los finalistas ganan 3,2. Una sanción cuenta como
menos participación (Calafiori se perdió los octavos).
(3) *Un defecto que pide corregir: la medida cuenta las prórrogas.* España, campeona, jugó
660 minutos e Inglaterra, subcampeona, 690; Eslovenia y Eslovaquia (390, con prórroga en
octavos) quedan por encima de las otras eliminadas en octavos (360), y Oblak es primer
portero por esos 30 minutos. Propone medir la participación en partidos equivalentes: la
suma, partido a partido, de los minutos del jugador entre la duración de ese partido, de
modo que un partido entero cuenta 1 dure 90 o 120 minutos. Con el mismo 10 % cambian 69
jugadores, medio puesto de media y tres como máximo: Maignan pasa a primer portero y Oblak
a segundo, Baumgartner a segundo mediapunta/extremo y Olmo a tercero, Rice de 5.º a 7.º,
Nuno Mendes de 5.º a 8.º y Kadıoğlu de 7.º a 5.º. El proyecto lo ha comprobado y sale lo
mismo.
(4) Mantendría el percentil dentro del puesto, el mismo peso en todos los puestos y la
participación también en los porteros. La leyenda 50/60/70 se sostiene como escala (la
media sigue en 50), con el aviso de que trece jugadores cruzan el 60 por la participación
(suben Rice, Schouten y Reijnders; bajan Barella, Wirtz, Vertonghen y siete más).
*Decisiones tras la revisión (13-12-2026):* (a) partidos equivalentes, como pide la
revisión (*aplicado*); (b) se da la razón a la revisión en que jugar más no es jugar mejor,
y el premio se justifica por la dificultad de llegar lejos, como queda escrito arriba; (c) no
separar la fase de grupos de las eliminatorias ni comprobar si en unas se rinde menos que
en otras: son igual de importantes.
*Revisión (octava, de verificación):* aprobada; bien aplicada y con la tabla de
pesos exacta. Ve defendible la justificación como criterio del proyecto, con una objeción: si
la razón es la dificultad, contar todos los partidos igual premia la cantidad de partidos,
no su dificultad, porque uno de la fase de grupos vale lo mismo que la final; y que en las
eliminatorias se rinda menos es una premisa sin comprobar, que los textos daban como hecho
(*corregido:* el código y el README lo presentan como criterio del proyecto). Pide
declarar tres límites, ya añadidos al README: no se ha comprobado que en las eliminatorias
se rinda menos, ninguna de las dos partes de la nota mide al rival, y pasaron cuatro
terceros de grupo, así que llegar a octavos dependió también del grupo que tocó.
*Estado:* cerrada.

## Proyecto y comparación

**D23. Convenciones del repositorio.** *Revisión:* correcta con cambios; el README
describía los pesos antiguos y faltaban los scripts de las fichas. *Aplicado
(13-12-2026):* README reescrito con el método definitivo, sus comprobaciones y sus
límites. `docs/fichas_por_puesto.md` recoge propuestas de pesos ya descartadas y queda
como documento histórico. *Estado:* cerrada.

**D24. Comparación con Sofascore limitada a su once publicado.** *Revisión:* correcta.
*Estado:* cerrada.

**D29. Contraste con los onces del torneo.** *Decisión (13-12-2026):* publicar
el ranking frente a los onces ideales. *Aplicado* (`euro2024/onces.py`,
`data/referencia/onces.csv`, `outputs/onces.csv` y `outputs/onces_resumen.csv`): seis
onces publicados al acabar el torneo, el oficial de UEFA y los de Opta, WhoScored (a
través de GiveMeSport), FotMob, Flashscore y Sofascore (solo ese once, D24). Suman 27
jugadores para 66 plazas. De cada jugador se dice en cuántos onces está y dónde queda en
el ranking de su puesto, que es el puesto en que lo valora el proyecto y no siempre el del
once. *Lo que sale:* los 27 están en el ranking; 19 están en el tercio superior de su
puesto y 9 entre los tres primeros; su percentil mediano es 84,5. De cada once, entre 8 y
10 de sus 11 jugadores están en el tercio superior. De los once jugadores que figuran en
tres o más onces, diez están en el tercio superior (Fabián Ruiz 2.º, Olmo 3.º, Yamal 1.º,
Cucurella 3.º, Gakpo 4.º, Nico Williams 6.º, Pepe 2.º, Kimmich 2.º, Kroos 4.º y Musiala
5.º) y uno no: Mamardashvili, 15.º de 21 porteros (D15). Los otros que quedan fuera del
tercio superior son Mbappé (9.º de 15 delanteros), Saliba (32.º de 46 centrales), Bijol,
Rüdiger, Guéhi, Bellingham y Bernardo Silva, todos en un solo once salvo Mbappé.
*Límites que se declaran:* no es una prueba de acierto. Los onces premian también haber
llegado lejos (el de UEFA tiene seis españoles), igual que la participación de D28;
ninguno explica su fórmula; y entre ellos coinciden mucho en el centro del campo y en los
extremos y casi nada en los centrales (ocho nombres para doce plazas) y en el delantero
centro. La séptima revisión ya había advertido de que el acuerdo con los onces sube con
cualquier peso de la participación y no sirve para elegirlo. Los onces
están transcritos del informe de investigación del proyecto
(`reports/Valoración de jugadores cotejada con proveedores.md`), que cita cada fuente.
*Revisión:* esta tabla no se ha revisado todavía. *Estado:* cerrada.

**D30. Detalle por estadística.** Para que se vea de dónde sale cada nota del juego,
`outputs/detalle.csv` lleva una fila por jugador del ranking y métrica de la plantilla de
su puesto: el valor de la métrica, su percentil entre los jugadores del ranking del puesto
(100 siempre es lo mejor), lo que pesa y los puntos que aporta (peso por percentil), que
sumados dan la nota del juego. No hay método nuevo: es lo que ya se calculaba, publicado.
*Estado:* cerrada.

## Revisión completa del proyecto

**D31. Revisión completa del proyecto y decisiones que dejó abiertas.** El 13-12-2026 se
hizo una revisión de solo lectura de todo el proyecto, por áreas: arquitectura, código,
datos, estadística, scouting, mercado, rankings, pruebas y documentación. El informe y los
registros de trabajo son notas internas y no se publican con el repositorio. Resultado: 83
hallazgos, ningún error de cálculo en las cifras publicadas (las 15 salidas se reproducen
byte a byte) y siete problemas de método de prioridad alta. El informe dejó nueve
decisiones abiertas (DD-1 a DD-9); en las nueve se resolvió seguir la recomendación que se
presentó:

| | Asunto | Lo que proponía la revisión | Decisión (13-12-2026) |
|---|---|---|---|
| DD-1 | Orden de los porteros (D15) | Publicar bandas en lugar de puestos | Mantener el orden: el proyecto describe quién lo hizo mejor en el torneo, no quién es mejor. Declarar lo medido: las diferencias de goles evitados por tiro entre los 21 porteros (varianza 0,0048) son menores que las que daría el azar solo (0,0089) y ninguno se separa de la media. No aplicarles la leyenda de notable y excepcional |
| DD-2 | Incertidumbre de los puestos (D18, D21) | Un intervalo por jugador | Sin margen por jugador. Una cifra por puesto en la leyenda (cuánto puede variar un puesto si se vuelven a sortear los partidos), calculada por el código |
| DD-3 | Participación en la nota (D28) | Ordenar solo por el juego, o reescalar para que el 10 % sea un 10 % | Mantener el efecto elegido. Corregir el texto: el 10 % nominal pesa en la práctica entre un 17 % y un 32 %, y cambia el primer puesto en cuatro posiciones |
| DD-4 | Pesos declarados y reales (D16, D17) | Publicar los pesos efectivos y recalibrar para que igualen a los declarados | Igualar la dispersión de cada dimensión antes de aplicar los pesos, para que una dimensión con muchas métricas no quede comprimida. No aplanar los perfiles: en una suma ponderada, un 60 % siempre explica más del 60 % de las diferencias. Retirar o sustituir métricas concretas se verá una a una |
| DD-5 | Ajuste por posesión del juego con balón (D14) | Aplicarlo a la nota | No ajustar la nota: parte de la posesión es mérito del jugador y de su equipo. Publicar el puesto que tendría cada jugador con ese ajuste |
| DD-6 | Infravalorados (D26) | Ligas separadas, selección como variable y lista solo con los estables | Ligas separadas y columna de estabilidad. Sin la selección: que un jugador valga menos por su nacionalidad es parte de lo que se busca |
| DD-7 | Datos y dependencias sin uso | Retirarlos | Retirarlos |
| DD-8 | Idioma y qué se publica (D23) | Un solo idioma; no publicar registros internos | Añadir un diccionario de columnas. Los registros internos de trabajo y los informes completos de revisión no se publican. Idioma, pendiente |
| DD-9 | Mínimo de minutos (D07) | Mantener 270 y ampliar la población de referencia | Mantener 270 y la referencia actual; declarar que entra el 16 % de los jugadores de las selecciones eliminadas en la fase de grupos frente al 40-54 % del resto |

Las correcciones se aplicaron en el orden que fija el informe (arquitectura y pruebas,
definiciones, método, rankings y, al final, documentación). Lo que cambió, con sus cifras,
está en D32. *Estado:* cerrada.

**D32. Correcciones tras la revisión completa y cierre de las consultas (13 y 14-12-2026).**

*Ingeniería, sin cambiar ningún resultado.* Una sola ruta de cálculo por partido; tablas
intermedias anotadas con la huella del código y de los datos, que se rehacen solas si
cambian; dependencias reducidas a las que se usan; datos sin uso retirados (530 MB); registro
con la huella de los ficheros de StatsBomb y de Transfermarkt; una prueba que rehace todas
las salidas y las compara byte a byte con las publicadas. Las pruebas distinguen lo que
cumple cualquier método, los hechos del torneo y las instantáneas del resultado de hoy.

*Definiciones (aprobadas el 13-12-2026).*

- Faltas recibidas: en «Desborde» y «Juego de espaldas» cuentan solo las recibidas
  atacando. De 1.272, StatsBomb marca 390 como recibidas por quien defiende.
- Acierto de pase: sobre pases intentados. No son intentos los 308 balones echados fuera
  por una lesión o sin resultado anotado.
- Bloqueos: los defensivos; los 25 ofensivos se cuentan aparte.
- Ratos sueltos: lo jugado en un puesto en el que no se llega a 90 minutos en todo el torneo
  se suma, con sus minutos, al puesto principal. Afecta a 37 jugadores del ranking.
  Bellingham recupera un gol y una asistencia y Wirtz un gol. Arda Güler entra en el
  ranking (174 jugadores): con sus 7 minutos de centrocampista llega a 180 de delantero.
- Goles del centrocampista en «Creación y llegada»: no se tocan.
- Presiones entre equipos, pérdidas del delantero y salidas del portero (M-11, M-61, M-62):
  se dejan como están.

*Nota del juego (DD-4).* Cada dimensión pasa a ser el percentil, entre los jugadores del
puesto, de la media de los percentiles de sus estadísticas. Con ello los pesos declarados se
cumplen en centrales, laterales y mediapuntas (cada dimensión explica lo declarado con menos
de diez puntos de diferencia). No se cumplen en delanteros (la finalización explica el 87 %
de las diferencias, con un 55 % declarado), porteros (paradas, 87 % frente a 60 %) y
centrocampistas (progresión, 54 % frente a 35 %): ahí las dimensiones van al revés unas de
otras y se compensan (*corregido el 14-12-2026, D33:* eso vale para los centrocampistas; en
delanteros y porteros es sobre todo aritmética, porque una dimensión que pesa más de la
mitad explica más que su peso aunque las demás no tengan relación con ella). No se recalibra, como se decidió en DD-4; se publica en
`pesos.csv` (`parte_efectiva`) y se declara. La escala se abre: la mejor nota de un jugador
de campo pasa de 76 a 82. Efecto no buscado: la participación, que con la escala antigua
pesaba en la práctica como un 17-32 %, pesa ahora entre el 4 % y el 11 %, y solo cambia al
primero en dos puestos (antes, en cuatro).

*Lo que acompaña a la nota.* Margen por puesto por remuestreo de partidos (DD-2): de ±12 a
±20 puntos de nota y de ±6 a ±12 puestos; el primero se mantiene primero entre el 2 % y el
62 % de las réplicas. Puesto a igualdad de posesión (DD-5): la nota del juego se relaciona
con la posesión de la selección entre 0,37 y 0,68 según el puesto, y contar el volumen con
balón a igualdad de posesión mueve a un jugador 2,1 puestos de media y 12 como máximo.
Margen de los goles evitados de cada portero (DD-1): ninguno evitó más de dos veces su
margen (el que más, Oblak, 1,84 veces) y la varianza entre los 21 (0,0048) es menor que la
que daría el azar (0,0089). Percentil de la nota dentro del subrol cuando el subrol tiene
ocho jugadores o más (M-14). Minutos jugados saliendo del banquillo (M-12). Modelo de
paradas comparado con el xG previo recalibrado para tiros a puerta (0,427 frente a 0,497),
que es la referencia justa, y no con el xG previo tal cual (0,599) (M-44).

*Consultas cerradas el 14-12-2026.* Pasaron por la novena revisión, que encontró dos
errores de cálculo en la propuesta de la consulta 3 y dos conclusiones exageradas. Se
decidió aplicar lo que propuso la revisión en todas las consultas salvo la 3, de la que solo
se acepta que los porteros no reciban nota: el rendimiento de esos jugadores se valora en
los minutos que jugaron, indicando el papel que tuvieron, porque si el modelo dice que
rindieron bien en menos tiempo, es mérito suyo.

1. *Porcentajes con pocos intentos (M-10).* Con menos de cinco intentos el porcentaje no
   cuenta para ese jugador y su dimensión sale de las demás estadísticas, igual que si no
   tuviera ninguno. Se aplica a entrada frente a regateado, éxito aéreo, éxito en el regate y
   xG por tiro. *Revisión:* de acuerdo; se había aprobado «valor neutro» y se aceptó «no
   cuenta». Con diez intentos la estadística desaparecía para 33 de los 46 centrales.
   Consecuencias: 41 jugadores del ranking tienen algún porcentaje sin contar; Theo Hernández
   pierde sus 3 duelos aéreos de 4 y queda empatado con Nuno Mendes a 75,5 (Mendes delante
   por centésimas; se presenta como empate). Lo que el mínimo no arregla, y se declara: con
   los intentos de un torneo estos porcentajes apenas distinguen a un jugador de otro más
   allá del azar, y queda un escalón entre cuatro y cinco intentos.
2. *npxG y toques en el área (M-09).* Se quedan las dos. El 0,85 de la revisión completa
   salía de totales sin dividir por minutos; por 90 minutos la relación es 0,67 en
   delanteros y 0,13 en mediapuntas del ranking (0,48 con todos los que jugaron 90
   minutos). *Revisión:* de acuerdo en no quitar ninguna, porque las dos están en la
   plantilla de referencia; no en que sean casi independientes. Se declara que la
   finalización del delantero mide sobre todo cuántas ocasiones tiene y cuánto pisa el
   área, no el gol.
3. *Nota de quien no entra en el ranking (M-06).* Se propuso corregirla comparándola con
   trozos igual de cortos del torneo de los jugadores del ranking (Conceição pasaba de 89 a
   83). *Decisión:* no corregirla. Se valora lo que el jugador hizo en esos minutos, tal
   cual, y se indica el papel que tuvo (`papel`: titular, suplente o las dos cosas); jugar
   bien en poco tiempo es mérito suyo. De las condiciones de la revisión se acepta una: los
   porteros de fuera del ranking no reciben nota. Se declara lo demás: detrás hay
   entre 90 y 270 minutos; la nota está en la misma escala que la del ranking pero no se
   compara con ella, porque con menos minutos cae más a menudo en los extremos (el 88 de
   Conceição está por encima de todos los mediapuntas del ranking y no dice que jugara mejor
   que ellos); y el mismo jugador produce más por 90 minutos saliendo del banquillo.
4. *Leyenda.* Se retiran «60 notable, 70 excepcional»: con la escala nueva había 56
   jugadores con 60 o más y cada puesto reparte sus notas de forma distinta. Queda una sola
   etiqueta, tercio superior del puesto (51 jugadores de campo), con la parte de las réplicas
   del remuestreo en que cada uno la conserva (`prob_tercio_superior`); tres de los 51 la
   conservan en menos de la mitad. *Revisión:* de acuerdo con el tercio superior; rechazó la
   décima parte superior («excepcional»), que no aguanta el remuestreo, y los umbrales fijos.
5. *Infravalorados (DD-6, M-64).* Una sola categoría: menor de 30 años, barato (dos tercios
   o menos del valor esperado) con las dos formas de agrupar las ligas y en el tercio
   superior de su puesto. Salen tres: Kochorashvili, Embolo y Bijol, que conservan el tercio
   superior en el 57 %, el 70 % y el 54 % de las réplicas. Ndoye (0,68 con las ligas
   separadas) y Baumgartner (0,80) solo son baratos con las ligas agrupadas y van aparte
   (`infravalorados_segun_ligas.csv`). *Revisión:* es lo que propuso. Deja sin efecto los dos
   niveles y la lista de cinco de D26. Por qué salen tan pocos: de los 106 jugadores que
   pueden entrar, 18 son baratos, porque quien está en el ranking es titular y vale 1,34
   veces lo esperado (la mediana); y de los 18 acaban en el tercio superior 3 (17 %), frente
   al 39 % de los que no eran baratos. El seguimiento del valor se da como descripción, sin
   prueba de significación.
6. *Idioma y revisiones (DD-8).* README en inglés, con un diccionario de columnas
   (`docs/diccionario_de_datos.md`); los informes completos de revisión son notas de
   trabajo y no se publican: este registro resume lo que señalaron.

*Cifras del README (M-40).* Las calcula `euro2024/cifras.py` con las tablas publicadas y el
README se genera con ellas desde `docs/README.plantilla.md`; una prueba comprueba que el
README publicado es ese. Varias cifras del README anterior no tenían código que las
generara y se han retirado o sustituido.

*Verificación final (14-12-2026).* La décima revisión comprobó el resultado y lo dio por
aprobado con modificaciones: recalculó por su cuenta las cifras del README y coinciden
todas, y confirmó el nuevo peso de la participación. Pidió correcciones, casi todas de
texto, que se aplicaron: dos frases sobre el mercado que afirmaban de más (ni «los
baratos suben casi siempre»: subieron 12 de 18; ni «el mercado acierta»); el efecto de un
gol en los porteros (un gol mueve 3 o 4 puestos; 8 es el recorrido entre uno menos y uno
más); declarar las dimensiones que casi no deciden (creación y llegada del centrocampista
explica el 3 % con un 20 % declarado); declarar que la nota de quien jugó poco no se
compara con la del ranking; y no contar a los porteros en el tercio superior del contraste
con los onces (queda en 19 de 25 jugadores de campo, frente a 21 ordenando por minutos y 8
al azar).

*No se ha hecho, y por qué.* Figuras (M-39): se dejaron para la página de resultados (hechas
después, D33).
Reconstrucción del tiempo por posición con las alineaciones de los eventos (M-52): no cambia
ningún resultado medido y toca la base de todo. *Estado:* cerrada.

## Mercado, infravalorados y jóvenes

**D25. Valor de mercado.** Los valores son los de Transfermarkt, tomados de
`dcaribou/transfermarkt-datasets` (licencia CC0; actualizaciones en pausa, última
valoración del 12 de junio de 2026). No comparte identificador con StatsBomb: el cruce es
por nombre y nacionalidad (`euro2024/mercado.py`), con tres correcciones a mano en
`data/referencia/transfermarkt_ids.csv`. Resultado: 492 de los 493 jugadores cruzados
(falta Kwadwo Duah, que no está en la fuente); de los 173 del ranking, 172 tienen valor
previo al torneo (2 con una valoración anterior a mayo de 2024) y 168 lo tienen en cada
control posterior. El valor previo es la última valoración anterior al 14 de junio de
2024. *Revisión (sexta):* aprobada con modificaciones. Validó el cruce por una vía
que no depende del nombre (los cambios, goles y tarjetas de los 51 partidos, que la fuente
trae con su identificador): 431 jugadores comprobados y ningún error. Pidió dos arreglos,
ya aplicados: (1) la liga que la fuente asigna al club es la primera división de su país
aunque ese año jugara en segunda; con los partidos de liga de 2023/24 se corrige a
«segunda» en ocho jugadores del ranking (Leicester, Levante, Southampton, Norwich, Hertha,
Sampdoria y Pisa) y se deja vacía en dos con valoración antigua; (2) cada control guarda
la fecha de su valoración y no arrastra una de más de siete meses (Vertonghen, retirado,
ya no figura con valor en junio de 2026). *Estado:* cerrada.

**D26. Infravalorados (al principio, «gangas»).** *Primera propuesta (13-12-2026):* jugador
de campo del ranking que
(1) rindió claramente por encima de la media de su puesto (índice de 55 o más: 40 de 151),
(2) valía 15 millones o menos antes del torneo (la mediana es 18) y (3) tenía menos de 30
años, para que el valor bajo no se deba a la edad; los veteranos baratos que rindieron se
listan aparte. Seguimiento: su valor en diciembre de 2024, junio y diciembre de 2025 y
junio de 2026, comparado con el de los jugadores baratos de su edad que no destacaron.
*Lo que sale:* seis gangas (Embolo, Posch, Bah, Ndoye, Vavro y Elšnik) y seis veteranos
(Kanté, Pepe, De Vrij, Kroos, Akaydin y Vestergaard). De las seis, cuatro valen más en
junio de 2026 (Ndoye de 14 a 32 millones, Elšnik de 1,5 a 6) y dos valen la mitad (Posch,
Bah). Los 29 jugadores baratos de su edad que no destacaron subieron más (mediana × 1,38
frente a × 1,25). En los 147 jugadores de campo con seguimiento, el índice apenas se
relaciona con el cambio de valor posterior (correlación de rangos 0,07); la edad, mucho
(−0,70). *Alternativa descartable:* definir la ganga por el residuo de una regresión del
valor sobre el índice, la edad, el puesto y la liga; con 151 jugadores y una liga mal
medida (D25), señala sobre todo a quien juega en un club de segunda.
*Revisión (sexta):* no aprobada así. (1) La lista depende del tope: un precio
único mide cosas distintas en cada puesto (la mediana va de 14 millones en laterales a 50
en mediapuntas y extremos), y por eso entraban Vavro y Bah, que valían más de lo normal
para su edad, puesto y liga, y quedaba fuera Baumgartner. (2) La conclusión de que el
torneo no anticipó el mercado sale de no descontar el valor de partida: a igual edad,
valor previo, puesto y liga, quien más rindió se revalorizó más (un 13 % en dos años por
cada 7,6 puntos, con un intervalo del 2 al 25 %). (3) Propone definir la ganga como quien
destacó y valía dos tercios o menos de lo esperado para su edad, puesto y nivel de liga,
con ese valor esperado estimado con los 449 jugadores de campo del torneo; salen
Baumgartner y Embolo, y como candidatos Ndoye y Elšnik. (4) Quitaría la lista de
veteranos (Kroos y Pepe se retiraban) y dejaría fuera a los porteros. (5) El seguimiento
puede incluir titularidades de liga en 2025/26, que la fuente trae para 140 de los 152
jugadores de campo. Su análisis usó el índice y las etiquetas, retirados después (D18,
D20): hay que rehacerlo con la nota.
*Decisión (13-12-2026):* la regla de la revisión, con dos niveles según la nota, y
dar una vuelta a los nombres de las categorías. *Aplicado* (`euro2024/infravalorados.py`,
`outputs/infravalorados.csv`, paso `python main.py --paso infravalorados`):

- *Quién entra:* jugadores de campo del ranking menores de 30 años con una valoración
  reciente antes del torneo (105 de los 149 que tienen esa valoración).
- *Valor esperado:* lo que valía antes del torneo un jugador de su edad, su puesto y su
  nivel de liga. Sale de una regresión del logaritmo del valor previo sobre la edad, la
  edad al cuadrado, el puesto y el nivel de liga (las cinco grandes; Turquía, Países
  Bajos, Portugal, Bélgica y Arabia Saudí; el resto, con las segundas divisiones),
  estimada con los 449 jugadores de campo del torneo con valoración reciente. Explica el
  56 % de las diferencias de valor. La nota no entra en ella.
- *Categorías:* valor previo de dos tercios o menos del esperado y, además, torneo notable
  (nota de 60 o más) en la primera o torneo por encima de la media (nota de 55 a 60) en
  la segunda.
- *Seguimiento:* valor en julio y diciembre de 2024, junio y diciembre de 2025 y junio de
  2026, y por cuánto se multiplicó hasta junio de 2026 frente a lo que cabía esperar de un
  jugador de su edad, su valor, su puesto y su liga (otra regresión, con los 437 jugadores
  de campo que tienen los dos valores).

*Lo que sale:*

| Jugador | Puesto y nota | Valor previo (veces lo esperado) | Junio de 2026 | Cambio (esperado) |
|---|---|---|---|---|
| Ndoye | 7.º mediapunta/extremo, 63,6 | 14 M (0,44) | 32 M | × 2,29 (× 1,05) |
| Embolo | 2.º delantero, 62,6 | 12 M (0,52) | 15 M | × 1,25 (× 0,65) |
| Baumgartner | 2.º mediapunta/extremo, 70,6 | 18 M (0,63) | 40 M | × 2,22 (× 0,85) |
| Kochorashvili | 14.º centrocampista, 56,0 | 1 M (0,25) | 4 M | × 4,00 (× 1,32) |
| Elšnik | 13.º centrocampista, 56,6 | 1,5 M (0,42) | 6 M | × 4,00 (× 1,06) |

Los tres primeros son de la primera categoría y los dos últimos de la segunda. Los cinco
valen más en junio de 2026 y los cinco subieron más de lo que cabía esperar, pero eso solo
no dice mucho: lo supera el 63 % de los 105 jugadores que podían entrar en la lista. La
comparación que vale es con los otros 19 jugadores igual de baratos (dos tercios o menos
de lo esperado) que no llegaron a 55 de nota: los cinco multiplicaron su valor una mediana
de 2,6 veces lo esperado y los otros 19, 1,4 veces.
Bijol (0,39 veces lo esperado) se queda a dos décimas de la segunda categoría, con nota
54,8: entraba cuando la participación contaba la prórroga de Eslovenia. De los que estaban
en la primera propuesta, Vavro y Bah valían bastante más de lo normal para su edad, puesto
y liga (1,49 y 1,41 veces lo esperado) y Posch (0,85) no llega al tope de dos tercios. De
Vrij (0,72) tampoco, y además tenía 32 años; Depay (0,66) es el único que queda fuera solo
por la edad.
*Límites que se declaran:* (1) el valor esperado se estima con todos los jugadores de
campo del torneo, suplentes incluidos, y los del ranking son los que más jugaron: su
mediana es 1,5 veces lo esperado, así que valer dos tercios es, entre ellos, valer menos
de la mitad de lo habitual. (2) Cinco jugadores son una lista de casos, no una prueba de
que el torneo acierte, y el mercado vio el mismo torneo (Transfermarkt revisó valores en
julio de 2024): el seguimiento no es una validación independiente. (3) El valor esperado
no ve lesiones, contrato, minutos en el club ni lo atrasada que esté una valoración: el
valor de Embolo había caído de 22 a 12 millones durante 2023, antes del torneo. (4) El
nivel de liga «otra» junta segundas divisiones y ligas que la fuente no sigue con primeras
como la checa, la ucraniana o la austriaca (118 de los 449 jugadores); los dos de la
segunda categoría salen de ahí.
*Revisión (octava, de verificación):* aprobada con modificaciones. Sin errores de
cálculo; la adaptación es fiel a su receta y la lista es muy estable: no cambia con ningún
tope entre 0,67 y 0,80, ni usando la nota del juego en lugar de la nota (Bijol queda fuera
con las dos), ni estimando el valor esperado solo con los jugadores del ranking o
añadiendo los minutos. El proyecto ha comprobado lo primero y lo segundo. Objeta el texto:
el seguimiento se presentaba sin su tasa base (*corregido*: es el párrafo de arriba; con
la comparación con los otros 19 baratos, una prueba de rangos da p = 0,001), y la segunda
categoría no es un «buen torneo»: Kochorashvili y Elšnik son 14.º y 13.º de 32
centrocampistas, en la mitad alta pero fuera del tercio superior, y 55 está a menos de un
error típico de la media (*corregido* en los textos: «por encima de la media»). El umbral
de 60 sí equivale a su antiguo «destacado». Para los nombres propone, por este orden:
«Notable y barato» y «Por encima de la media y barato» (el que elegiría: usa las palabras
de la leyenda y no promete nada sobre el mercado); «Torneo notable, valor bajo» y «Torneo
por encima de la media, valor bajo»; «Ganga» y «Posible ganga». Evitaría «Infravalorado»,
que afirma un error del mercado, y «A seguir», que recomienda sin decir qué.
*Nombres (decisión, 13-12-2026):* se revisó cómo se llama esto fuera. La prensa
habla de «gangas» y «chollos» («bargain», «best value»), pero para fichajes ya hechos y
sobre el precio pagado; de los jugadores que sorprenden en un torneo dice «revelación» o
«los que más se han revalorizado», sin mirar si eran baratos; y la analítica y los
artículos académicos llaman «infravalorado» («undervalued») al jugador cuyo valor de
mercado queda por debajo del que estima un modelo, que es la cuenta que se hace aquí.
Nadie usa dos niveles. Se eligió «Infravalorados» para la sección y, para los dos
niveles, el torneo que hicieron, con las palabras de la leyenda de la nota: «Torneo
notable» (60 o más) y «Torneo por encima de la media» (55 a 60), que es la segunda opción
de la revisión. La revisión desaconsejaba «infravalorado» porque puede leerse como que el
mercado se equivocó: por eso la palabra va siempre con su definición (valía dos tercios o
menos de lo habitual para su edad, puesto y nivel de liga). El módulo, el paso y la tabla
dejan de llamarse «gangas».
*Pendiente, opcional:* ampliar el seguimiento con traspasos y titularidades de
liga, que exigen dos tablas más de la fuente (una de 125 MB).
*Estado:* cerrada.

**D27. Jóvenes (retirada el 14-12-2026, D34).** Todo lo que sigue describe una parte del
proyecto que ya no existe; se conserva como historia. *Propuesta (13-12-2026), sin decidir:* nacidos desde el 1 de enero de
2002, el criterio del premio al mejor jugador joven de UEFA: 18 en el ranking. De cada
uno, su puesto, índice y etiqueta frente a todos los jugadores de su puesto (no solo
frente a otros jóvenes), su edad y su valor antes del torneo y en junio de 2026. Sin
proyección: con tres a siete partidos no hay base para una. *Lo que sale:* seis
destacados (Yamal, Musiala, Nico Williams, Doku, Nuno Mendes y Verbruggen) y cuatro bajos
(Asllani, Šeško, Mitaj y Yildiz). El torneo tampoco anticipó su mercado: Yildiz pasó de 30
a 75 millones y Šeško de 50 a 75 con etiqueta «bajo», y Nico Williams bajó de 60 a 40 con
«destacado». *Alternativas:* menores de 23 años al empezar (20 jugadores) o de 21 (5).
*Revisión (sexta):* aprobada con modificaciones. El corte de 2002 y compararlos con
todos los de su puesto están bien (la edad y el rendimiento no se relacionan: −0,04).
Añadiría un bloque «sin nota» con los ocho jóvenes de 180 minutos o más que no entran en
el ranking (Güler, Gvardiol, Pedri, Kerkez, Zalewski, Sudakov, Rieder y Conceição).
Hablaría de precocidad, no de potencial, con estas columnas: titularidades de liga en
2023/24, valor en junio de 2023, antes del torneo, en julio de 2024 y en junio de 2026, y
titularidades y liga en 2025/26; «sin datos» donde la fuente no llega, nunca cero.
Quitaría la frase de que el torneo no anticipó su mercado: sale de tres casos.
*Decisión (13-12-2026):* a los jóvenes que jugaron menos de lo que pide el
ranking hay que valorarlos de otra manera, para enseñar a los que se quedaron fuera por
estar en una selección pequeña o por lesionarse en el torneo. Tienen que haber jugado.
*Aplicado* (`euro2024/jovenes.py`, `outputs/jovenes.csv`), con el mínimo de 90 minutos,
confirmado el mismo día: dos bloques.

- *En el ranking* (18): puesto y nota del ranking, frente a todos los de su puesto.
- *Fuera del ranking* (18): los que jugaron al menos 90 minutos en su puesto principal, el
  equivalente a un partido (`MINUTOS_FUERA_DEL_RANKING`). Se les valora solo por lo que
  hicieron mientras jugaron: la nota del juego, por cada 90 minutos y frente a los
  jugadores del ranking de su puesto, sin la participación de D28 y sin puesto. Junto a
  la nota van sus minutos, los partidos que empezó y las veces que salió desde el
  banquillo, los partidos que jugó su selección, la parte de los minutos de su selección
  que jugó él, si se retiró lesionado de algún partido y por qué no entra en el ranking.

La nota del juego se calcula igual en los dos bloques, pero detrás de la de un joven de
fuera hay mucho menos juego y no sirve para decir que rindió más que uno de dentro.
*Lo que sale:* Conceição 83,0 en 172 minutos (una titularidad y tres veces desde el
banquillo), Barcola 64,7 en 103, Pedri 62,9 en 125 (se lesionó en cuartos), Debast 54,3
en 90; Güler 47,1 y Gvardiol 43,4, que repartieron el torneo entre dos puestos; Palmer
33,5 en 144 minutos, siempre saliendo desde el banquillo; Sudakov 29,0. Con menos de 90
minutos en su puesto quedan sin nota otros 18 jóvenes que jugaron, entre ellos João Neves
(79), António Silva (75), Hložek (74) y Fermín (30).
*Límite que se declara:* es una nota con mucho menos juego detrás que la del ranking. El
proyecto no da nota en un puesto secundario con menos de 180 minutos (D09) porque es casi
toda ruido; aquí se da desde 90 por la decisión de arriba, y se presenta aparte, con los
minutos al lado y sin puesto. Los minutos de un suplente, además, no son como los de un
titular: se juegan con el partido roto y contra rivales cansados.
Las columnas de trayectoria que propuso la revisión (titularidades de liga, valor en junio
de 2023) siguen sin decidir; la tabla lleva la edad, el club y el valor antes del torneo,
en julio de 2024 y en junio de 2026.
*Revisión (séptima, recibida después de fijar el mínimo):* aprobada
con modificaciones. Comparte el bloque y recomienda el mismo mínimo de 90 minutos: con 45
o 60 la nota la decide una sola acción y con 135 se cae Pedri (125 minutos en su puesto),
que es el caso que se quería enseñar. Lo que objeta es presentar la cifra como comparable
con la del ranking. Sus medidas: (1) la nota de un mismo jugador cambia 13,5 puntos de un
partido a otro y 9,2 con dos partidos, cuando la diferencia típica entre jugadores del
ranking es de 12,5; el 4,5 % de los partidos sueltos supera la mejor nota de su puesto en
todo el torneo, así que con 18 jóvenes es esperable que uno «supere al mejor» sin que haya
nada detrás. (2) El 83,0 de Conceição baja a 66,6 sin los cinco minutos ante Chequia en
los que marcó el gol de la victoria; quitar una sola actuación mueve la nota una mediana
de 12,4 puntos (Kristiansen, de 28 a 63). (3) Un mismo jugador produce más por 90 minutos
cuando sale del banquillo que cuando es titular (en la muestra amplia, entre un 13 % y un
43 % más de xG y de xA según el puesto); no lo corregiría en la nota, lo declararía y
enseñaría las titularidades. (4) De los 18, doce encajan en el caso que describe la
decisión (ocho de selecciones eliminadas en la fase de grupos, tres de eliminadas en
octavos y Pedri, lesionado) y seis son suplentes o rotación de selecciones que llegaron lejos
(Conceição, Barcola, Camavinga, Palmer, Rieder y Güler). (5) La lesión se puede
identificar: el evento de sustitución trae el motivo, y entre los jóvenes de fuera solo
marca a Pedri.
Propone: añadir las columnas `titularidades`, `entradas_desde_el_banquillo`,
`lesionado_en_el_torneo` y `nota_sin_su_mejor_actuacion`; afinar el motivo (lesión,
selección eliminada en la fase de grupos, eliminada en octavos, suplente o rotación,
puesto repartido); quitar `mejor_partido` o explicarlo, porque sale de otra población de
referencia; quitar la frase de que un joven de fuera se puede comparar con uno de dentro
(*aplicado*), y ordenar el bloque del ranking por la nota que enseña (*aplicado*).
Opcional: listar sin nota a los 18 con menos de 90 minutos y aplicar el mínimo a los
minutos totales en casos como Hložek (107 minutos, 74 en su puesto).
*Decisión tras la revisión (13-12-2026):* de acuerdo con las columnas y el motivo,
salvo `nota_sin_su_mejor_actuacion`: una buena actuación es parte del torneo y no hay por
qué enseñar la nota sin ella. *Aplicado:* `titularidades`, `entradas_desde_el_banquillo`
y `lesionado_en_el_torneo` (del motivo que StatsBomb anota en el cambio; no recoge las
lesiones de fuera del partido); se quita `mejor_partido`; el motivo pasa a ser, por este
orden: lesión (se retiró lesionado, no volvió a jugar y su selección siguió: solo Pedri),
repartió el torneo entre dos puestos (Güler y Gvardiol, que tenían los 270 minutos), su
selección cayó en la fase de grupos (siete), su selección cayó en octavos (tres) y suplente
o rotación (cinco: Conceição, Barcola, Camavinga, Rieder y Palmer).
*Revisión (octava, de verificación):* aprobada con modificaciones. Las columnas
están bien calculadas y Pedri es el único lesionado. Corrige la revisión anterior en
el motivo: atribuye a la eliminación de la selección lo que en siete de diez casos es
rotación. Su prueba: ¿habría llegado el jugador a 270 minutos si su selección hubiera
jugado un partido más, al ritmo al que jugó él? Solo llegan Zalewski (327), Kerkez (299) y
Sudakov (346). No llegan Brazhko (237), Dárdai (231), Urbański (201) ni Sučić (183), de
selecciones eliminadas en la fase de grupos, ni Kristiansen (200), Suslov (165, sin
ninguna titularidad) ni Debast (133), de eliminadas en octavos. Con esa condición el
reparto sería: lesión 1, puesto repartido 2, fase de grupos 3, octavos 0 y suplente o
rotación 12. El proyecto ha comprobado esas cifras. El dato de cuántos partidos jugó la
selección seguiría en su columna.
*Decisión (13-12-2026):* aplicar esa condición. *Aplicado:* la eliminación de la
selección solo es el motivo si con un partido más, jugando la misma parte de los minutos,
el jugador habría llegado a 270. Queda: lesión 1 (Pedri), repartió el torneo entre dos
puestos 2 (Güler y Gvardiol), su selección cayó en la fase de grupos 3 (Zalewski, Kerkez y
Sudakov), su selección cayó en octavos 0 y suplente o rotación 12. Además se publica de
dónde sale la nota del juego de estos 18 (`outputs/jovenes_detalle.csv`, como en D30).
*Pendiente, opcional:* las columnas de trayectoria de la sexta revisión.
*Estado:* cerrada.

## Web de resultados

**D33. Web de resultados (14-12-2026).** El objetivo: una página que presente el proyecto
(resumen, datos y método, rankings, once, fichas, gráficos, decisiones, conclusiones y
créditos) con dos condiciones: no inventar resultados y no cambiar el método para que quede
más vistoso. *Aplicado* (`web/`, `euro2024/web.py`, `euro2024/fotos.py`, paso
`python main.py --paso web`):

- *La página no calcula nada.* `web.py` reúne las tablas de `outputs/` en un fichero
  (`web/datos/datos.js`) con los nombres en inglés, y rellena `web/plantilla.html` con las
  cifras del README y unas pocas propias de la página (`web.cifras_de_la_web`), igual que
  `cifras.py` hace con el README. `web/index.html` no se edita a mano y una prueba falla si
  no es el que genera el código. Es una página estática, sin paso de construcción: HTML, CSS
  y JavaScript, con D3 para los gráficos; todo se sirve desde la propia carpeta.
- *Sin clasificación general (D22).* El planteamiento inicial incluía un «ranking general»
  con un top 10 y un top 20. No se hace: las notas solo se comparan dentro de un puesto. La página enseña seis
  rankings; «top 10» y «top 20» son los diez o veinte primeros de cada puesto; la vista de
  todos los puestos los lista puesto a puesto; y donde se cruzan puestos (vista por
  selección, gráfico de selecciones) se ordena por la parte de los jugadores de su puesto a
  los que supera cada uno (`percentil_nota`), no por la nota.
- *El once del ranking.* Es lo único que la página añade a los resultados. Como no hay
  clasificación general, un once no puede ser «los once mejores». Regla: una formación es
  una lista de huecos, cada uno con una posición de StatsBomb; en cada hueco entra el
  jugador del ranking con mejor nota entre los que tienen esa posición como la más jugada
  (columna `posicion`). Nadie se coloca donde no jugó. Una formación solo se ofrece si todos
  sus huecos tienen al menos seis jugadores entre los que elegir (`web.CANDIDATOS_MINIMOS`),
  y hoy solo lo cumple el 4-2-3-1: Maignan; Nuno Mendes, Laporte, De Vrij, Cancelo; Fabián,
  Rodri; Musiala, Olmo, Yamal; Havertz. Quedan fuera, con mejor nota que alguno de dentro,
  Pepe (2.º central, mismo perfil que Laporte), Theo Hernández y Cucurella (laterales
  izquierdos, como Nuno Mendes) y Kanté (1.er centrocampista, que jugó de interior). Cada
  hueco enseña los dos siguientes. Va junto al contraste con los seis onces publicados
  (D29), que no cambia. *Alternativas:* los mejores de cada puesto sin mirar el perfil (dos
  laterales izquierdos en el mismo once); un 4-3-3, que se programó y se retiró (abajo), y
  una defensa de tres, que no llegó a ofrecerse.
- *Fotografías.* De Wikimedia Commons, con la licencia de cada fichero. El jugador se busca
  en Wikidata por su identificador de Transfermarkt (el del cruce de D25), nunca por el
  nombre, y la fecha de nacimiento tiene que coincidir; la foto es la imagen de esa ficha.
  Solo se aceptan Creative Commons BY y BY-SA, CC0 y dominio público. Encima, una revisión
  a ojo (`data/referencia/fotos_a_mano.csv`) descarta las fotos en las que no se ve al
  jugador y fija el encuadre. Tienen foto 176 de los 192 jugadores con ficha; el resto
  enseña tres letras de su apellido. La procedencia de cada una está en
  `data/referencia/fotos.csv` y en la página. La foto de portada es del Olympiastadion de
  Berlín, sede de la final, tomada en 2015 (se dice en los créditos): las fotos libres del
  torneo que se encontraron enseñan a aficionados reconocibles y marcas de patrocinadores.
- *Gráficos (M-39).* Cada uno responde a una pregunta y lleva su tabla con los mismos datos:
  cuánto se separan los jugadores de un puesto, con el margen de cada puesto como una
  anchura y no como un intervalo por jugador (DD-2); peso declarado frente a parte efectiva
  de cada bloque (DD-4); cuántas veces aguanta el orden un nuevo sorteo; goles evitados de
  cada portero con su margen (DD-1); dos estadísticas de un puesto, con su correlación entre
  los jugadores de ese puesto; dónde quedan los jugadores de cada selección dentro de su
  puesto; cómo se reparten las notas; valor previo frente a valor esperado; y las
  comprobaciones de las dos herramientas de medida.
- *Idioma.* Inglés, como el README (DD-8).

*Revisión (undécima):* aprobada con modificaciones. La página reproducía bien las tablas,
pero decía más que el proyecto en trece puntos. *Aplicado todo:*

1. *El once.* Defendible como «el ranking colocado en un campo», no como un once ideal. Se
   quita «Best XI» del menú y de los rótulos (queda «The XI» y «An XI by slot»; el planteamiento
   inicial decía «Best XI»). Se retira el 4-3-3: tenía cuatro candidatos a pivote único y tres a
   interior derecho, su pivote era el 13.º de 32 centrocampistas y dejaba fuera a catorce
   jugadores con mejor nota que uno de dentro; el criterio pasa a estar escrito en el código
   (seis candidatos por hueco). Se añaden los avisos que faltaban: la posición es la etiqueta
   de StatsBomb con más minutos, a veces por poco (Musiala pasó 202 de sus 410 minutos en la
   banda izquierda); la nota es la de todo el puesto, no la del hueco; y en ninguno de los
   once huecos el elegido saca al siguiente más que el margen de su puesto (los dos
   laterales y el extremo izquierdo se deciden por menos de 0,2 puntos).
2. *Una clasificación general a un clic.* En la vista de todos los puestos, ordenar por la
   columna de la nota ponía a los 174 en una sola lista, contra D22. Ahora esa vista ordena
   siempre puesto a puesto y, dentro de cada uno, por la columna elegida. Las tablas de
   jóvenes también van puesto a puesto.
3. *Selecciones.* El gráfico las ordenaba por el número de jugadores en el tercio superior,
   que depende de cuántos tiene cada una en el ranking (de 2 a 11; correlación 0,67). Ahora
   las ordena por la ronda a la que llegaron y lo dice.
4. *Tres frases que los datos contradicen.* (a) «Los puestos con menos jugadores y menos
   estadísticas reparten más sus notas»: falso (la mayor dispersión es la de mediapuntas y
   laterales); se suprime. (b) «Los delanteros que más rematan son los que menos presionan y
   asocian, y esos bloques se compensan»: la correlación de la finalización con la presión es
   +0,09 y con la asociación +0,04. La explicación buena es aritmética: con bloques sin
   relación entre sí, cada uno explica su peso al cuadrado entre la suma de los cuadrados, y
   un 55 % ya explicaría el 81 % (en porteros, un 60 %, el 81 %). Lo de «van al revés» sí
   vale para los centrocampistas (creación y llegada frente a recuperación: −0,42). La frase
   venía del README y de `indice.py`, y la décima revisión había verificado la cifra pero no
   la explicación: se corrigen los dos, el README con cifras nuevas calculadas
   (`independiente_*`, `correlacion_centrocampista_creacion`). (c) Una de las preguntas del
   gráfico de dispersión afirmaba bloques enfrentados donde la correlación es −0,01; se
   cambia por la pareja que sí lo está.
5. *Signo al revés.* El gráfico del ajuste por posesión decía «con la posesión del rival» y
   la correlación publicada es con la posesión del propio equipo. Corregido.
6. *Porteros.* El gráfico dibujaba un margen a cada lado y el criterio del proyecto es dos;
   con uno, cuatro porteros parecían separados de cero. Ahora dibuja dos y dice que el cero
   es lo que espera el modelo, no la media de estos porteros (+0,66).
7. *Lo que se descartó y por qué se descartó.* La lista «primeras opciones que no pasaron
   la revisión» mezclaba lo que cayó por una revisión con lo que se retiró por decisión del
   proyecto contra el criterio de la revisión o más allá de él (el índice hacia la media, el
   margen por jugador, las etiquetas de los porteros). Ahora son dos listas.
8. *Avisos del README que se habían caído* (repuestos): que con 18 jugadores lo de los
   baratos solo describe; que el mismo jugador produce más por 90 minutos saliendo del
   banquillo; que el orden no es firme, junto a los primeros de la portada; y que una
   correlación entre los jugadores de un puesto describe estos partidos y no es una regla.
9. *Redacción:* el modelo de paradas se «comprueba» en 15.027 tiros (los 461 del Mundial 2018
   no lo entrenan); Havertz sigue primero sin los penaltis; «páginas de estadísticas» en
   lugar de «proveedores de datos»; 431 jugadores comprobados en el cruce.

*No aplicado:* publicar la parte de los minutos de cada jugador en su posición más jugada y
la parte de las réplicas en que cada elegido conserva su hueco (su recomendación R6): son
columnas nuevas del método, no de la página.

*Lo que se planteó al principio y no se ha hecho, por no inventar:* una clasificación general; una
comparación del «rendimiento» entre puestos o entre selecciones (se enseña dónde queda cada
jugador dentro de su puesto y se dice que no es un ranking de selecciones); un once llamado
«el mejor»; y más de una formación.

*Verificación (undécima revisión, segunda parte):* las trece correcciones
están aplicadas y ninguna ha quedado mal; aprobada con modificaciones menores, ya hechas:
el ancla de la sección tampoco dice «best»; el gráfico de porteros dice «dos márgenes a cada
lado»; una frase nueva de las conclusiones («un bloque que pesa más de la mitad lo decide
casi todo») afirmaba de más y se sustituye por la suya; de las fotos se dice lo que consta
(una revisión a ojo descartó una, y no comprueba quién sale en la imagen); y en el README,
«algunos bloques pequeños» en lugar de «los bloques pequeños», la progresión del
centrocampista con lo que explicaría sin relación entre bloques (45 %), y fuera una frase
sobre el once que no salía de una cifra calculada.

*Actualización (14-12-2026, D34):* se confirmó el once y se cambió su regla; la que se
describe arriba (la posición exacta de StatsBomb) ya no es la vigente.

*Decisión (14-12-2026):* la sección se queda como «The XI».
*Estado:* cerrada.

**D34. Decisiones al ver la web (14-12-2026).** Con la página delante se decidió aplicar
al once la regla de mismo puesto y mismo lado; revisar el cálculo del valor esperado,
porque parecía que a los jugadores muy caros se les penalizaba demasiado por hacer un mal
torneo; quitar los jóvenes por completo del proyecto y de la presentación, porque esa parte
no acababa de convencer; y revisar si se entendía el «±».

1. *El once: mismo puesto y mismo lado.* Se planteó por qué Kanté, el
   centrocampista con mejor nota (82), no estaba en el once si lo están Fabián (72) y Rodri
   (70). Con la regla de D33 cada hueco pedía la posición exacta de StatsBomb, y Kanté jugó
   de interior derecho, no en un doble pivote. Pero la nota de un centrocampista se calcula
   entre todos los centrocampistas, interiores y pivotes juntos: exigir después la etiqueta
   exacta era más estricto que la propia nota. *Regla nueva* (`web.once_del_ranking`): cada
   hueco es de un puesto y de un lado del campo, y entra el jugador del ranking con mejor
   nota de ese puesto que jugó sobre todo en ese lado (el lado sale de su posición más
   jugada). Quien jugó por el centro vale para los dos lados si la línea no tiene hueco
   central; si un jugador vale para dos huecos, elige primero el de mejor nota. Nadie cambia
   de puesto ni de lado. *Lo que cambia:* entra Kanté por la derecha del medio y sale Rodri,
   3.º de los centrocampistas; el resto del once es el mismo. Pepe, Theo Hernández y
   Cucurella siguen fuera: jugaron en el mismo lado que Laporte y Nuno Mendes. *Lo que se
   declara en la página:* el hueco no es el papel que tuvo el jugador (Kanté fue interior
   de un medio de tres y aparece en un medio de dos). Se sigue enseñando una sola
   formación, el 4-2-3-1, que es la más parecida a como jugaron los jugadores del ranking;
   un 4-3-3 elegiría a su pivote único entre cuatro jugadores.
2. *Los jóvenes, fuera del proyecto.* Se retiran la tabla de jóvenes, la nota de quien no
   entra en el ranking y todo lo que colgaba de ellas: `jovenes.py`, el paso `jovenes`,
   `outputs/jovenes.csv` y `jovenes_detalle.csv`, `indice.en_lo_jugado`,
   `minutos.retirados_por_lesion`, el corte de edad de la configuración, sus pruebas, su
   sección del README y del diccionario, y en la página la vista de jóvenes, la marca de
   edad y las fichas de quien no está en el ranking. Quedan sin efecto D27 y el punto 3 de
   las consultas de D32. La edad de cada jugador sigue en `mercado.csv`, porque la usa el
   valor esperado. Las fotografías pasan a ser solo las de los jugadores del ranking.
3. *El «±».* Había dudas de que se entendiera. Donde la página y el README decían «±14»
   ahora lo dicen con palabras: al volver a sortear los partidos, nueve veces de cada diez
   la nota de un jugador típico del puesto queda a 14 puntos o menos de donde estaba, por
   arriba o por abajo. Es la misma cifra (`margen_nota` de `margen_por_puesto.csv`).
4. *El valor esperado.* Se deja como está (abajo).

*Revisión (duodécima):*

- *El once.* La regla nueva es mejor: es coherente con la nota, que compara a todos los del
  puesto, y deja de depender del dibujo que anota StatsBomb. Pidió, y está aplicado: corregir
  el README, que seguía contando la regla vieja; decir que mantener a cada uno en su lado es
  una convención del once (la nota tampoco distingue el lado: Pepe, 2.º, queda fuera y De
  Vrij, 3.º, dentro); y decir por qué no se enseña una defensa de tres (así jugaron 17 de
  los 46 centrales y 8 de los 30 laterales). Con la regla nueva son 10 de los 11 huecos los
  que se deciden por menos que el margen del puesto: Kanté saca 12,1 a Rodri.
- *Los jóvenes.* Retirada limpia. Quedaba un resto en un mensaje de `transfermarkt.py`
  (quitado) y se había caído un aviso que vuelve al README y a la página: el mismo jugador
  produce más por 90 minutos saliendo del banquillo, y Olmo, 2.º de su puesto, jugó así el
  43 % de sus minutos.
- *El «±».* La frase «a N puntos o menos de donde estaba, nueve de cada diez veces» era casi
  fiel pero no exacta: `margen_nota` es la mitad de la franja central del 90 % de las
  réplicas, y esa franja no está centrada en la nota publicada (a N puntos de la nota cae
  entre el 80 % y el 89 % de las réplicas). *Aplicado:* la página y el README dicen lo que
  la cifra es, una franja de 2N puntos de ancho. La revisión recomendaba
  cambiar la definición del margen a la distancia desde la nota publicada que se cumple
  nueve de cada diez veces (22/14/14/12/14/21 puntos en lugar de 20/12/12/12/14/18), que es
  más clara de explicar y algo más prudente. Es un cambio de método. *Decisión
  (14-12-2026):* se mantiene la definición actual del margen.
- *El valor esperado.* Ningún error de cálculo, y el torneo no entra en él (entre los 27
  jugadores de 60 millones o más, la relación entre lo que valían de más y su nota es 0,06).
  Lo que el modelo no sabe es el club: por eso da 31 millones para Mbappé y 12 para Kane.
  La lista de infravalorados aguanta (con una regresión mediana salen los mismos tres). El
  problema real está en otra cifra, el cambio de valor «típico» que la ficha ponía al lado
  del cambio real (`cambio_esperado`): esperaba subidas en 12 de los 38 jugadores de 60
  millones o más (para Bellingham, hasta 238 millones, por encima de cualquier valor de los
  datos), y los caros menores de 23 años quedaron en 0,82 veces lo «esperado». *Aplicado:*
  la ficha ya no enseña ese cambio típico, y llama al valor esperado «típico para su edad,
  puesto y liga», diciendo que no sabe del nivel del jugador ni de su torneo. *Decisión
  (14-12-2026):* se deja como está: el club no entra en el modelo y `cambio_esperado`
  sigue en las tablas, aunque ya no en las fichas.

*Las «simulaciones» (14-12-2026, después de la duodécima revisión).* Con la página delante,
no quedaba claro qué eran las simulaciones y había que explicarlo de forma más sencilla. La
página y el README llamaban «redraws» al remuestreo de partidos de D18 sin decir en ningún
sitio qué era. No cambia ningún cálculo; cambia cómo se cuenta:

- Se llama «simulations», que es la palabra con la que se planteó la duda, y se dice qué es
  cada vez que aparece sola: la clasificación vuelta a calcular con los partidos de cada
  jugador elegidos otra vez al azar entre los que jugó, tantos como jugó, de modo que uno
  puede contar dos veces y otro ninguna. No se inventa ningún partido. El nombre técnico
  (bootstrap por partido, con reposición y semilla fija) sigue en la lista de técnicas de la
  página y en el README.
- La explicación larga está en el paso 6 de la metodología de la página, con un ejemplo que
  sale de `ranking.csv` por una regla fija: de los jugadores con la etiqueta de tercio
  superior, el que está en él en más réplicas y el que está en menos (Laporte, 399 de 400;
  Morata, 161 de 400). Se dan en número y no en porcentaje porque 399 de 400 no es «el 100 %».
  El margen pasa a ser el paso 7.
- La cifra que acompaña a la etiqueta deja de llamarse de dos maneras («Keeps top third» si
  la tiene, «Reaches top third» si no): es siempre lo mismo, la parte de las simulaciones en
  que el jugador está en el tercio superior de su puesto (`prob_tercio_superior`), y se rotula
  «Simulations in top third».
- Cifras nuevas, todas sacadas de las tablas: `replicas` en el README; `web_partidos_min` y
  `web_partidos_max` (con cuántos partidos se hace una nota: de 3 a 7), `web_firme_*` y
  `web_dudoso_*` en la página.

*Estado:* cerrada.

**D35. Pepe en el once y el radar de lo que no cuenta (14-12-2026).** Con la página delante
se plantearon dos cosas.

1. *Pepe, de central derecho, puesto a mano.* Pepe es el 2.º central del ranking (78,6) y
   con la regla de D34 se quedaba fuera: jugó casi todo el torneo de central izquierdo, como
   Laporte (1.º, 82,3), y el hueco de central derecho era para De Vrij (3.º, 75,6). Es
   diestro y puede jugar por la derecha. Se decidió ponerlo a mano, sin una regla general:
   `web.A_MANO` dice qué jugador ocupa qué hueco y por qué. Ese hueco se llena antes que los
   demás y su jugador ya no vale para ningún otro; si no está en el ranking, el hueco sigue
   la regla. *Lo que cambia:* entra Pepe de central derecho y sale De Vrij, que pasa a ser el
   siguiente de ese hueco; Laporte sigue de central izquierdo. No cambia ninguna nota. La
   página lo dice en la regla del once, en la lista hueco a hueco y en el aviso del hueco
   («set by hand»). *Descartado:* leer la pierna buena de Transfermarkt y dejar que un
   central valga también para el lado de su pierna. Se llegó a programar y se quitó: no hacía
   falta una regla para un solo caso.
2. *Los porcentajes que no cuentan, en el radar.* En el radar de Theo Hernández no se veía
   el éxito aéreo: ganó 3 de 4 duelos (75 %) y un porcentaje necesita cinco intentos para
   contar (D32). Se miró qué pasaría si contara para todos, sin mínimo: cambian de puesto 86
   de los 174 jugadores y Theo pasa a 1.º de los laterales (81,8, por 75,5 de Nuno Mendes).
   Se decidió dejarlo *solo en el gráfico*: la nota y el ranking no cambian. En los radares
   de la ficha y del comparador, cada porcentaje que no cuenta y tiene valor se dibuja en el
   percentil que tendría entre los jugadores del puesto para los que sí cuenta, con el mismo
   cálculo que el índice (`web.tendria`): punto hueco y línea de puntos, sin relleno, y el
   eje dice «not in the rating». Theo queda en el percentil 90. Son 45 estadísticas de 41
   jugadores. Las tablas siguen diciendo que no cuenta («n/c» en el comparador, con los
   intentos al pasar por encima).

*Estado:* cerrada.
