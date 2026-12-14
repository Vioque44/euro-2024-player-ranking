# Fichas por puesto para decidir los pesos

> **Documento histórico (12 de diciembre de 2026).** Las dos propuestas de pesos que
> recoge quedaron descartadas tras la revisión del método, y varias métricas han cambiado de
> definición desde entonces. La plantilla y los pesos vigentes están en
> `euro2024/plantillas.py` y `outputs/pesos.csv`; el porqué, en `docs/decisiones.md` (D16
> y D17).

Documento de trabajo. Para cada puesto recoge que se mide, lo que dicen los datos de 1.865 partidos y que proveedores incluyen cada metrica en sus plantillas publicadas (radares de Hudl Statsbomb de 2021 y 2023, radares de Driblab de 2021 a 2024 y la metodologia del Player Rating de TransferRoom de 2023). Los pesos de la ultima columna son una propuesta: la decision es del dueno del proyecto.

## Como leer las columnas

- **Proveedores**: cuantos de los tres incluyen la metrica o un equivalente. Un equivalente aproximado (marcado con ~) cuenta medio. Las equivalencias son una lectura propia de sus listas y deben revisarse.
- **Se repite**: correlacion intraclase de un partido (de 0 a 1): que parte de lo que se observa en un partido es del jugador y no del dia. Entre parentesis, la fiabilidad de la media de cinco partidos.
- **Relacion con ganar**: correlacion entre la ventaja de la linea sobre la misma linea del rival y la diferencia de goles. *Bruta* es la medida inicial; *corregida* descuenta la posesion del partido y lo habitual de cada equipo y cada rival. Solo las metricas ligadas al tiro mantienen la relacion al corregirla; en las demas el resultado del partido no permite decir cuanto importan.
- **Peso anterior**: el que salia de relacion bruta x fiabilidad, que queda descartado por el sesgo de posesion.
- **Peso propuesto**: la dimension pesa la atencion media que le dedican los tres proveedores (que parte de las metricas de su plantilla cae en ella); dentro de la dimension, cada metrica pesa segun cuantos proveedores la incluyen y cuanto se repite. Una metrica que ningun proveedor incluye cuenta como media.

## Portero

| Dimension | Metrica | Que mide | Proveedores | Se repite | Relacion con ganar (bruta / corregida) | Peso anterior | Peso propuesto |
|---|---|---|---|---|---|---|---|
| Paradas | `goles_evitados_por_tiro` | xG de los tiros a puerta menos goles encajados, por tiro recibido | 3 de 3 (Statsbomb: GSAA%, Driblab: Goals Prevented, TransferRoom: xG conceded - goals conceded) | 0.01 (0.05) | +0.57 / +0.54 | 25 % | 16 % |
| Paradas | `porcentaje_paradas` | Paradas sobre tiros a puerta | 2.5 de 3 (Statsbomb: Shot Stopping %, Driblab: % Saves, TransferRoom: ~goals conceded) | 0.02 (0.09) | +0.65 / +0.61 | 53 % | 25 % |
| Dominio del area | `acciones_aereas_portero_90` | Balones por alto atrapados o despejados de punos | 2.5 de 3 (Statsbomb: CCAA% (claims), Driblab: % Catching, Claim Accuracy, TransferRoom: ~aerial duel win rate) | 0.06 (0.26) | +0.06 / +0.11 | 14 % | 19 % |
| Dominio del area | `salidas_fuera_area_90` | Salidas del portero fuera de su area | 1 de 3 (Statsbomb: GK Aggressive Distance) | 0.04 (0.16) | -0.07 / -0.04 | 0 % | 5 % |
| Juego con el pie | `precision_pase` | Pases completados sobre intentados | 2.5 de 3 (Statsbomb: ~Pass into Danger %, Driblab: % Passing, TransferRoom: pass success) | 0.29 (0.67) | +0.01 / -0.17 | 7 % | 21 % |
| Juego con el pie | `precision_pase_largo` | Pases largos completados sobre intentados | 1 de 3 (Statsbomb: Long Ball %) | 0.14 (0.44) | +0.00 / -0.07 | 1 % | 5 % |
| Juego con el pie | `pases_progresivos_90` | Pases que acercan el balon a la porteria rival (criterio de Wyscout) | 1.5 de 3 (Driblab: ~Passes Opp. Half, TransferRoom: progressive passes) | 0.17 (0.51) | -0.04 / +0.05 | 0 % | 9 % |

| Dimension | Metricas en la plantilla de Statsbomb / Driblab / TransferRoom | Peso anterior | Peso propuesto |
|---|---|---|---|
| Paradas | 2 / 6 / 2 | 78 % | 41 % |
| Dominio del area | 2 / 2 / 1 | 14 % | 23 % |
| Juego con el pie | 2 / 4 / 2 | 8 % | 36 % |

Metricas de los proveedores que la plantilla no tiene: Statsbomb: Positioning Error, Pass into Danger %; Driblab: % Saves in/out of Box, Shots per Goal.

## Central

| Dimension | Metrica | Que mide | Proveedores | Se repite | Relacion con ganar (bruta / corregida) | Peso anterior | Peso propuesto |
|---|---|---|---|---|---|---|---|
| Defensa | `entradas_intercepciones_aj_90` | Entradas ganadas mas intercepciones, ajustadas por posesion | 3 de 3 (Statsbomb: PAdj Tackles, PAdj Interceptions, Driblab: Successful Tackles, Interceptions, TransferRoom: interceptions) | 0.11 (0.39) | +0.04 / -0.08 | 4 % | 21 % |
| Defensa | `entrada_frente_regateado` | Entradas sobre entradas mas veces regateado | 2.5 de 3 (Statsbomb: Tack/Dribbled Past %, Driblab: Tackles/Was Dribbled, TransferRoom: ~defensive duels win rate) | 0.04 (0.16) | +0.11 / +0.08 | 3 % | 7 % |
| Defensa | `despejes_aj_90` | Despejes, ajustados por posesion | 1 de 3 (Statsbomb: PAdj Clearances (2023)) | 0.09 (0.34) | +0.16 / +0.04 | 11 % | 6 % |
| Defensa | `bloqueos_aj_90` | Bloqueos de tiros y pases, ajustados por posesion | 0.5 de 3 (Statsbomb: ~Blocks/Shot (2023)) | 0.08 (0.29) | +0.07 / -0.09 | 4 % | 3 % |
| Defensa | `-faltas_cometidas_90` | Faltas cometidas (menos es mejor) | 2 de 3 (Statsbomb: Fouls, Driblab: Fouls) | 0.07 (0.27) | +0.12 / +0.14 | 7 % | 10 % |
| Juego aereo | `aereos_ganados_90` | Duelos aereos ganados | 2 de 3 (Statsbomb: Aerial Wins, Driblab: Aerial Wins) | 0.12 (0.40) | +0.10 / -0.02 | 8 % | 12 % |
| Juego aereo | `exito_aereo` | Duelos aereos ganados sobre disputados | 3 de 3 (Statsbomb: Aerial Win %, Driblab: % Aerial Wins, TransferRoom: aerial duel win rate) | 0.05 (0.19) | +0.07 / +0.03 | 3 % | 9 % |
| Salida de balon | `precision_pase` | Pases completados sobre intentados | 2 de 3 (Statsbomb: Passing %, Driblab: % Passing) | 0.27 (0.65) | +0.14 / -0.01 | 18 % | 10 % |
| Salida de balon | `pases_progresivos_90` | Pases que acercan el balon a la porteria rival (criterio de Wyscout) | 1 de 3 (TransferRoom: progressive passes) | 0.21 (0.57) | -0.01 / -0.15 | 0 % | 5 % |
| Salida de balon | `pases_largos_completados_90` | Pases de mas de 32 m completados | 2 de 3 (Statsbomb: Pressured/Unpressured Long Balls, Driblab: Completed Long Balls, % Long Balls) | 0.19 (0.55) | +0.05 / -0.05 | 6 % | 9 % |
| Salida de balon | `xg_elaboracion_90` | xG de las jugadas en las que participa, sin contar el tiro ni el ultimo pase | 2 de 3 (Statsbomb: xGBuildup, Driblab: xG Build Up) | 0.14 (0.45) | +0.39 / +0.27 | 36 % | 7 % |
| Salida de balon | `conducciones_progresivas_90` | Conducciones que acercan el balon a la porteria rival | 0.5 de 3 (Statsbomb: ~Dribble & Carry OBV (2023)) | 0.20 (0.55) | -0.03 / -0.14 | 0 % | 2 % |

| Dimension | Metricas en la plantilla de Statsbomb / Driblab / TransferRoom | Peso anterior | Peso propuesto |
|---|---|---|---|
| Defensa | 5 / 5 / 2 | 29 % | 47 % |
| Juego aereo | 2 / 2 / 1 | 11 % | 20 % |
| Salida de balon | 4 / 4 / 1 | 60 % | 33 % |

Metricas de los proveedores que la plantilla no tiene: Statsbomb: Pressures; Driblab: High Turnovers; TransferRoom: xG (del central).

## Lateral

| Dimension | Metrica | Que mide | Proveedores | Se repite | Relacion con ganar (bruta / corregida) | Peso anterior | Peso propuesto |
|---|---|---|---|---|---|---|---|
| Defensa | `entradas_intercepciones_aj_90` | Entradas ganadas mas intercepciones, ajustadas por posesion | 1 de 3 (Statsbomb: PAdj Tackles, PAdj Interceptions) | 0.13 (0.43) | +0.14 / +0.03 | 8 % | 7 % |
| Defensa | `entrada_frente_regateado` | Entradas sobre entradas mas veces regateado | 1.5 de 3 (Statsbomb: Tack/Dribbled Past %, TransferRoom: ~defensive duels win rate) | 0.02 (0.11) | +0.07 / +0.06 | 1 % | 3 % |
| Defensa | `presiones_aj_90` | Presiones sobre el rival con balon, ajustadas por posesion | 1.5 de 3 (Statsbomb: Pressures, TransferRoom: ~pressing ball recoveries) | 0.28 (0.66) | +0.11 / -0.07 | 10 % | 16 % |
| Defensa | `exito_aereo` | Duelos aereos ganados sobre disputados | 1.5 de 3 (Statsbomb: ~Aerial Wins, Driblab: % Aerial Wins) | 0.06 (0.25) | +0.04 / -0.00 | 1 % | 6 % |
| Progresion | `pases_progresivos_90` | Pases que acercan el balon a la porteria rival (criterio de Wyscout) | 1.5 de 3 (Driblab: ~% Passing Success Forward, TransferRoom: progressive passes) | 0.19 (0.53) | +0.07 / +0.03 | 5 % | 7 % |
| Progresion | `conducciones_progresivas_90` | Conducciones que acercan el balon a la porteria rival | 2 de 3 (Driblab: Progressive Carries, TransferRoom: progressive runs) | 0.27 (0.64) | +0.06 / +0.04 | 5 % | 10 % |
| Progresion | `progresiones_ultimo_tercio_90` | Pases y conducciones que meten el balon en el ultimo tercio | 2 de 3 (Statsbomb: Deep Progressions, TransferRoom: successful passes to the final third) | 0.15 (0.48) | +0.07 / +0.01 | 5 % | 8 % |
| Progresion | `xg_elaboracion_90` | xG de las jugadas en las que participa, sin contar el tiro ni el ultimo pase | 1.5 de 3 (Statsbomb: xGBuildup, Driblab: ~xG Chain) | 0.13 (0.42) | +0.42 / +0.32 | 24 % | 5 % |
| Creacion | `xa_juego_90` | xG de los tiros que siguen a sus pases, en juego | 2.5 de 3 (Statsbomb: ~Open Play xG Assisted (2023), Driblab: Expected Assists, TransferRoom: xA) | 0.05 (0.21) | +0.21 / +0.12 | 6 % | 7 % |
| Creacion | `entradas_al_area_90` | Pases y conducciones que meten el balon en el area rival | 1 de 3 (Driblab: % OP Passes Into Opp. Box, Touches In Opponent Box) | 0.14 (0.44) | +0.12 / +0.05 | 7 % | 6 % |
| Creacion | `centros_completados_90` | Centros que llegan a un companero | 1 de 3 (Driblab: % Crossing Open Play) | 0.07 (0.28) | +0.08 / +0.06 | 3 % | 4 % |
| Creacion | `regates_completados_90` | Regates completados | 2 de 3 (Statsbomb: Successful Dribbles, Driblab: Successful Dribbles) | 0.16 (0.49) | -0.06 / -0.06 | 0 % | 13 % |
| Seguridad con balon | `precision_pase` | Pases completados sobre intentados | 1.5 de 3 (Statsbomb: Passing %, Driblab: ~% Passing Success Forward) | 0.31 (0.70) | +0.18 / +0.06 | 17 % | 5 % |
| Seguridad con balon | `-perdidas_90` | Controles fallidos y regates fallidos (menos es mejor) | 1.5 de 3 (Statsbomb: Turnovers, Driblab: ~% Ball Retention in Opp. Half) | 0.18 (0.53) | +0.09 / +0.09 | 7 % | 4 % |

| Dimension | Metricas en la plantilla de Statsbomb / Driblab / TransferRoom | Peso anterior | Peso propuesto |
|---|---|---|---|
| Defensa | 6 / 1 / 2 | 20 % | 32 % |
| Progresion | 2 / 3 / 3 | 39 % | 30 % |
| Creacion | 1 / 9 / 1 | 16 % | 30 % |
| Seguridad con balon | 2 / 1 / 0 | 24 % | 8 % |

Metricas de los proveedores que la plantilla no tiene: Statsbomb: Fouls, Aerial Wins; Driblab: Chances Created Open Play, Shots, Fouls Received.

## Centrocampista

| Dimension | Metrica | Que mide | Proveedores | Se repite | Relacion con ganar (bruta / corregida) | Peso anterior | Peso propuesto |
|---|---|---|---|---|---|---|---|
| Recuperacion | `entradas_intercepciones_aj_90` | Entradas ganadas mas intercepciones, ajustadas por posesion | 3 de 3 (Statsbomb: PAdj Tackles, PAdj Interceptions, Driblab: Tackles, Interceptions, TransferRoom: interceptions) | 0.13 (0.42) | +0.18 / +0.08 | 7 % | 13 % |
| Recuperacion | `presiones_aj_90` | Presiones sobre el rival con balon, ajustadas por posesion | 2 de 3 (Statsbomb: Pressures, Driblab: Individual Pressure) | 0.28 (0.66) | +0.17 / +0.01 | 9 % | 13 % |
| Recuperacion | `recuperaciones_presion_aj_90` | Presiones tras las que su equipo recupera el balon en 5 s | 2 de 3 (Statsbomb: Pressure Regains, TransferRoom: pressing ball recoveries) | 0.14 (0.45) | +0.19 / +0.10 | 7 % | 9 % |
| Recuperacion | `entrada_frente_regateado` | Entradas sobre entradas mas veces regateado | 2.5 de 3 (Statsbomb: Tackle/Dribbled Past % (2023), Driblab: Tackles/Was Dribbled, TransferRoom: ~defensive duels win rate) | 0.05 (0.20) | +0.08 / +0.06 | 1 % | 5 % |
| Seguridad con balon | `precision_pase` | Pases completados sobre intentados | 2 de 3 (Statsbomb: Passing %, Driblab: % Passing) | 0.31 (0.69) | +0.18 / +0.09 | 11 % | 6 % |
| Seguridad con balon | `precision_pase_presion` | Pases completados bajo presion sobre intentados | 0 de 3 (anadida por el proyecto) | 0.10 (0.36) | +0.09 / +0.01 | 3 % | 1 % |
| Seguridad con balon | `-perdidas_90` | Controles fallidos y regates fallidos (menos es mejor) | 2 de 3 (Statsbomb: Turnovers, Driblab: Dispossessed) | 0.25 (0.62) | +0.05 / +0.11 | 3 % | 5 % |
| Progresion | `pases_progresivos_90` | Pases que acercan el balon a la porteria rival (criterio de Wyscout) | 2 de 3 (Driblab: Ball Progression, TransferRoom: progressive passes) | 0.24 (0.61) | +0.10 / -0.07 | 5 % | 10 % |
| Progresion | `progresiones_ultimo_tercio_90` | Pases y conducciones que meten el balon en el ultimo tercio | 2 de 3 (Statsbomb: Deep Progressions, TransferRoom: successful passes to the final third) | 0.24 (0.62) | +0.10 / -0.08 | 5 % | 10 % |
| Progresion | `conducciones_progresivas_90` | Conducciones que acercan el balon a la porteria rival | 1.5 de 3 (Driblab: ~Ball Progression, TransferRoom: progressive runs) | 0.29 (0.67) | +0.09 / -0.02 | 5 % | 8 % |
| Progresion | `xg_elaboracion_90` | xG de las jugadas en las que participa, sin contar el tiro ni el ultimo pase | 2 de 3 (Statsbomb: xGBuildup, Driblab: xG Build Up) | 0.17 (0.50) | +0.48 / +0.40 | 21 % | 8 % |
| Creacion y llegada | `xa_juego_90` | xG de los tiros que siguen a sus pases, en juego | 3 de 3 (Statsbomb: xG Assisted, Driblab: Expected Assists, TransferRoom: xA) | 0.08 (0.31) | +0.28 / +0.18 | 7 % | 8 % |
| Creacion y llegada | `pases_clave_90` | Pases en juego que acaban en tiro | 1 de 3 (Driblab: Chances Created) | 0.11 (0.38) | +0.17 / +0.09 | 6 % | 3 % |
| Creacion y llegada | `npxg_90` | xG sin penaltis | 0 de 3 (anadida por el proyecto) | 0.10 (0.36) | +0.19 / +0.13 | 6 % | 2 % |
| Creacion y llegada | `goles_90` | Goles sin penaltis | 0 de 3 (anadida por el proyecto) | 0.02 (0.10) | +0.36 / +0.30 | 3 % | 0 % |

| Dimension | Metricas en la plantilla de Statsbomb / Driblab / TransferRoom | Peso anterior | Peso propuesto |
|---|---|---|---|
| Recuperacion | 4 / 5 / 3 | 25 % | 40 % |
| Seguridad con balon | 2 / 2 / 0 | 17 % | 12 % |
| Progresion | 3 / 4 / 3 | 37 % | 35 % |
| Creacion y llegada | 1 / 2 / 1 | 22 % | 13 % |

Metricas de los proveedores que la plantilla no tiene: Statsbomb: Successful Dribbles; Driblab: Aerial Efficiency, Completed Long Balls, Successful Dribbles.

## Mediapunta/Extremo

| Dimension | Metrica | Que mide | Proveedores | Se repite | Relacion con ganar (bruta / corregida) | Peso anterior | Peso propuesto |
|---|---|---|---|---|---|---|---|
| Finalizacion | `npxg_90` | xG sin penaltis | 3 de 3 (Statsbomb: xG, Driblab: Expected Goals, TransferRoom: xG) | 0.11 (0.39) | +0.45 / +0.34 | 12 % | 10 % |
| Finalizacion | `tiros_90` | Tiros sin penaltis | 2 de 3 (Statsbomb: Shots, Driblab: Shots) | 0.18 (0.52) | +0.25 / +0.17 | 9 % | 9 % |
| Finalizacion | `xg_por_tiro` | Calidad media de los tiros | 1.5 de 3 (Statsbomb: xG/Shot, TransferRoom: ~finishing ability) | 0.08 (0.30) | +0.36 / +0.28 | 8 % | 4 % |
| Finalizacion | `recepciones_area_90` | Balones recibidos dentro del area rival | 2 de 3 (Statsbomb: Touches in Box, Driblab: Touches In Opponent Box) | 0.17 (0.51) | +0.25 / +0.15 | 9 % | 9 % |
| Finalizacion | `goles_90` | Goles sin penaltis | 1.5 de 3 (Driblab: Non-Penalty Goals, TransferRoom: ~finishing ability) | 0.04 (0.18) | +0.59 / +0.52 | 8 % | 2 % |
| Creacion | `xa_juego_90` | xG de los tiros que siguen a sus pases, en juego | 3 de 3 (Statsbomb: Open Play xG Assisted, Driblab: Expected Assists, TransferRoom: xA) | 0.05 (0.19) | +0.45 / +0.36 | 6 % | 9 % |
| Creacion | `pases_clave_90` | Pases en juego que acaban en tiro | 1 de 3 (Driblab: Open Play Key Passes) | 0.08 (0.31) | +0.31 / +0.23 | 7 % | 5 % |
| Creacion | `entradas_al_area_90` | Pases y conducciones que meten el balon en el area rival | 2 de 3 (Statsbomb: ~Successful Box Cross %, Driblab: OP Passes Into Box, TransferRoom: ~successful passes to the final third) | 0.23 (0.59) | +0.32 / +0.23 | 13 % | 19 % |
| Desborde | `regates_completados_90` | Regates completados | 2 de 3 (Statsbomb: Successful Dribbles, Driblab: Successful Dribbles) | 0.20 (0.55) | +0.09 / +0.03 | 4 % | 7 % |
| Desborde | `conducciones_progresivas_90` | Conducciones que acercan el balon a la porteria rival | 2 de 3 (Driblab: Ball Progression, TransferRoom: progressive runs) | 0.33 (0.71) | +0.23 / +0.16 | 12 % | 9 % |
| Desborde | `faltas_recibidas_90` | Faltas recibidas | 1 de 3 (Statsbomb: Fouls Won) | 0.21 (0.57) | +0.06 / -0.01 | 2 % | 4 % |
| Desborde | `-perdidas_90` | Controles fallidos y regates fallidos (menos es mejor) | 2 de 3 (Statsbomb: Turnovers, Driblab: Dispossessed (Adjusted)) | 0.19 (0.53) | +0.00 / +0.03 | 0 % | 7 % |
| Trabajo sin balon | `presiones_aj_90` | Presiones sobre el rival con balon, ajustadas por posesion | 0.5 de 3 (Statsbomb: ~PAdj Pressures (2023)) | 0.28 (0.66) | +0.13 / +0.04 | 6 % | 2 % |
| Trabajo sin balon | `recuperaciones_presion_aj_90` | Presiones tras las que su equipo recupera el balon en 5 s | 2 de 3 (Statsbomb: Pressure Regains, TransferRoom: pressing ball recoveries) | 0.12 (0.42) | +0.15 / +0.09 | 4 % | 6 % |

| Dimension | Metricas en la plantilla de Statsbomb / Driblab / TransferRoom | Peso anterior | Peso propuesto |
|---|---|---|---|
| Finalizacion | 4 / 4 / 2 | 46 % | 33 % |
| Creacion | 3 / 5 / 2 | 26 % | 33 % |
| Desborde | 3 / 3 / 2 | 18 % | 27 % |
| Trabajo sin balon | 1 / 0 / 1 | 10 % | 8 % |

Metricas de los proveedores que la plantilla no tiene: Statsbomb: Passing %; Driblab: Completed Crosses, xG Chain; TransferRoom: progressive passes.

## Delantero

| Dimension | Metrica | Que mide | Proveedores | Se repite | Relacion con ganar (bruta / corregida) | Peso anterior | Peso propuesto |
|---|---|---|---|---|---|---|---|
| Finalizacion | `npxg_90` | xG sin penaltis | 3 de 3 (Statsbomb: xG, Driblab: Expected Goals, TransferRoom: xG) | 0.08 (0.29) | +0.46 / +0.37 | 15 % | 11 % |
| Finalizacion | `tiros_90` | Tiros sin penaltis | 2 de 3 (Statsbomb: Shots, Driblab: Shots) | 0.14 (0.44) | +0.35 / +0.25 | 17 % | 11 % |
| Finalizacion | `xg_por_tiro` | Calidad media de los tiros | 2.5 de 3 (Statsbomb: xG/Shot, Driblab: xG per Shot, TransferRoom: ~finishing ability) | 0.06 (0.24) | +0.29 / +0.25 | 8 % | 7 % |
| Finalizacion | `recepciones_area_90` | Balones recibidos dentro del area rival | 2 de 3 (Statsbomb: Touches in Box, Driblab: Touches In Opponent Box) | 0.13 (0.44) | +0.22 / +0.14 | 11 % | 11 % |
| Finalizacion | `goles_90` | Goles sin penaltis | 2 de 3 (Driblab: Non-Penalty Goals, Finishing, TransferRoom: finishing ability) | 0.04 (0.19) | +0.63 / +0.57 | 13 % | 5 % |
| Asociacion | `xa_juego_90` | xG de los tiros que siguen a sus pases, en juego | 3 de 3 (Statsbomb: xG Assisted, Driblab: Expected Assists, TransferRoom: xA) | 0.04 (0.16) | +0.32 / +0.25 | 6 % | 7 % |
| Asociacion | `pases_clave_90` | Pases en juego que acaban en tiro | 1 de 3 (Driblab: Open Play Key Passes) | 0.04 (0.17) | +0.19 / +0.13 | 4 % | 3 % |
| Asociacion | `precision_pase` | Pases completados sobre intentados | 1.5 de 3 (Driblab: % Passing, TransferRoom: ~successful passes to the final third) | 0.21 (0.57) | +0.04 / -0.04 | 2 % | 13 % |
| Juego de espaldas | `aereos_ganados_90` | Duelos aereos ganados | 2 de 3 (Statsbomb: Aerial Wins, Driblab: Aerial Wins, Header per Shot) | 0.48 (0.82) | -0.03 / +0.02 | 0 % | 12 % |
| Juego de espaldas | `faltas_recibidas_90` | Faltas recibidas | 1 de 3 (Driblab: Fouls Received) | 0.14 (0.44) | +0.09 / +0.09 | 4 % | 3 % |
| Juego de espaldas | `-perdidas_90` | Controles fallidos y regates fallidos (menos es mejor) | 1.5 de 3 (Statsbomb: Turnovers, Driblab: ~% Ball Retention in Opp. Half) | 0.14 (0.44) | -0.07 / -0.08 | 0 % | 5 % |
| Presion | `presiones_aj_90` | Presiones sobre el rival con balon, ajustadas por posesion | 1 de 3 (Statsbomb: Pressures) | 0.30 (0.68) | +0.14 / +0.08 | 11 % | 6 % |
| Presion | `recuperaciones_presion_aj_90` | Presiones tras las que su equipo recupera el balon en 5 s | 2 de 3 (Statsbomb: Pressure Regains, TransferRoom: pressing ball recoveries) | 0.13 (0.43) | +0.17 / +0.08 | 8 % | 7 % |

| Dimension | Metricas en la plantilla de Statsbomb / Driblab / TransferRoom | Peso anterior | Peso propuesto |
|---|---|---|---|
| Finalizacion | 5 / 7 / 2 | 65 % | 44 % |
| Asociacion | 1 / 3 / 2 | 12 % | 23 % |
| Juego de espaldas | 3 / 5 / 0 | 4 % | 20 % |
| Presion | 2 / 0 / 1 | 19 % | 13 % |

Metricas de los proveedores que la plantilla no tiene: Statsbomb: Shot Touch %, Successful Dribbles; Driblab: % xG Open Play in Team, Header per Shot, Successful Dribbles.

