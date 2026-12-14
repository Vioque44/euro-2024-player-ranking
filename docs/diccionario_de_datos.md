# Data dictionary

What every column of every table in [`outputs/`](../outputs/) means. Column names and
values are in Spanish, the language the project is written in; this file gives their
meaning in English. A test checks that no column is missing from it.

## Conventions

- One CSV per table, UTF-8, comma-separated, with a header row. Numbers have four
  decimals. An empty cell means the value does not exist or does not apply; it never means
  zero.
- `jugador_id` and `partido_id` are StatsBomb's identifiers. `tm_id` is Transfermarkt's.
- Minutes are nominal: a full match is 90 (120 with extra time), whatever the added time.
- Percentiles go from 0 to 100 and are midpoint percentiles: a tie counts half and the
  player counts himself, so the first of 30 has 98.3, not 100.
- Market values are Transfermarkt's, in euros.

## Spanish terms

| Spanish | English |
|---|---|
| `Portero`, `Central`, `Lateral`, `Centrocampista`, `Mediapunta/Extremo`, `Delantero` | Goalkeeper, centre back, full back, midfielder, attacking midfielder or winger, striker (the six position groups, column `grupo`) |
| `Carrilero`, `Pivote unico`, `Doble pivote`, `Interior`, `Banda`, `Extremo`, `Mediapunta`, `Punta unico`, `Dos puntas`, `Segundo delantero`, `Central en defensa de tres`, `Central en defensa de cuatro` | Wing back, single pivot, double pivot, interior midfielder, wide midfielder, winger, attacking midfielder, lone striker, front two, second striker, centre back in a back three, centre back in a back four (column `subrol`) |
| `Paradas`, `Dominio del area`, `Juego con el pie` | Shot stopping, command of the box, passing (goalkeeper blocks) |
| `Defensa`, `Juego aereo`, `Salida de balon` | Defending, aerial play, passing out (centre back blocks) |
| `Progresion`, `Creacion`, `Seguridad con balon` | Progression, chance creation, ball security |
| `Recuperacion`, `Creacion y llegada` | Ball winning, creation and arrival (midfielder blocks) |
| `Finalizacion`, `Desborde`, `Trabajo sin balon` | Finishing, dribbling, work off the ball |
| `Asociacion`, `Juego de espaldas`, `Presion` | Link play, hold-up play, pressing (striker blocks) |

## Columns that appear in several tables

| Column | Meaning |
|---|---|
| `jugador_id`, `nombre`, `equipo` | Player identifier, name (StatsBomb's nickname if there is one) and national team |
| `grupo` | Position group the player is rated in: the one where he played most minutes |
| `subrol`, `posicion` | Sub-role and StatsBomb position label where he played most inside his group |
| `cuota_grupo` | Share of his minutes spent in his position group, from 0 to 1 |
| `minutos` | Minutes played in the tournament |
| `minutos_puesto` | Minutes counted in his position: those played in it, plus any spell of under 90 minutes in another position |
| `minutos_suplente` | Minutes played in matches he did not start |
| `partidos`, `partidos_puesto` | Matches played, and matches counted in his position |
| `puesto` | Place in the ranking of his position, 1 being the best |
| `nota` | Rating, 0 to 100: 90 % play rating and 10 % participation |
| `nota_juego` | Play rating, 0 to 100: what he did per 90 minutes, against the ranked players of his position |
| `percentil_nota` | Share of the players of his position whose rating his beats |
| `tercio_superior` | Whether he is in the top third of his position (`percentil_nota` of 66.7 or more). Empty for goalkeepers |
| `prob_tercio_superior` | Share of the 400 redraws of matches in which he stays in the top third, from 0 to 1. Empty for goalkeepers |
| `valor_previo`, `fecha_valor_previo` | Last market value before the tournament, and its date |
| `valor_jul_2024` | Value in Transfermarkt's review of 18 July 2024, which covered 34 players of the tournament; empty for the rest |
| `valor_dic_2024`, `valor_jun_2025`, `valor_dic_2025`, `valor_jun_2026` | Last value up to each checkpoint, if it is not more than seven months older |
| `edad`, `club`, `liga` | Age when the tournament began; club and league (Transfermarkt code) at the last valuation before it. `liga` is `segunda` for a second division and empty if the source does not follow the league or the valuation is old |

## `ranking.csv`

One row per ranked player. Besides the columns above:

| Column | Meaning |
|---|---|
| `participacion` | Percentile, among the ranked players of his position, of `partidos_equivalentes` |
| `partidos_equivalentes` | Matches played, counting of each one the share he was on the pitch; a full match is 1 with or without extra time |
| `posesion` | Share of possession of his team while he played in his position, from 0 to 1 |
| `Paradas` … `Presion` (17 columns) | Rating of the player in each block of his position's template, 0 to 100: the percentile, among the ranked players of the position, of the mean percentile of the block's statistics. Empty for the blocks of other positions |
| `tiros_a_puerta_recibidos`, `goles_evitados`, `margen_goles_evitados` | Goalkeepers only: shots on target faced, goals prevented (expected goals of those shots minus goals conceded) and their margin (how much the goals conceded on those shots vary by chance: the square root of the sum of p(1 - p)) |
| `muestra_corta` | Fewer than 270 minutes in his position |
| `puesto_repartido` | Less than 60 % of his minutes in his position group |
| `percentil_nota_subrol` | Share of the players of his position and sub-role whose rating his beats; only for sub-roles of eight players or more that are not the whole position |
| `puesto_juego` | Place he would have on the play rating alone |
| `puesto_dimensiones_iguales`, `puesto_metricas_iguales` | Place with every block weighing the same, and with every block weighing by how many statistics it has |
| `puesto_posesion` | Place with the volume of play with the ball counted at equal possession |

## `margen_por_puesto.csv`

One row per position: what happens when each ranked player's matches are drawn again with
replacement, 400 times, and every rating and place is recomputed.

| Column | Meaning |
|---|---|
| `grupo`, `jugadores` | Position and number of ranked players |
| `margen_nota`, `margen_puesto` | Half the interval that holds 90 % of the redraws, for the median player of the position: rating points and places |
| `primero_se_mantiene` | Share of the redraws in which the first of the ranking stays first |
| `tres_primeros_se_mantienen` | Share in which a top-three player stays in the top three, averaged over the three |

## `detalle.csv`

One row per ranked player and statistic of his position's template.

| Column | Meaning |
|---|---|
| `dimension`, `peso_dimension` | Block of the template and its declared weight, from 0 to 1 |
| `nota_dimension` | The player's rating in the block (repeated in every row of the block) |
| `puntos_dimension` | `peso_dimension` times `nota_dimension`; over a player's blocks they add up to his play rating |
| `metrica`, `mas_es_mejor` | Statistic (a column of `jugadores.csv`) and whether more is better |
| `valor` | Value of the statistic for the player in his position |
| `intentos` | For a rate, the attempts it is computed on; empty for other statistics |
| `percentil` | Percentile of the statistic among the ranked players of the position, oriented so that 100 is best. Empty if the statistic does not count for him: no attempts, or fewer than five |

## `fuera_del_ranking.csv`

One row per player who took the field and is not ranked.

| Column | Meaning |
|---|---|
| `motivo` | `Menos de 270 minutos en el torneo`, or `Menos de 180 minutos en su puesto: repartió el torneo entre varios` |

## `otros_puestos.csv`

One row per player with 270 minutes and position other than his main one in which he
played 90 minutes or more.

| Column | Meaning |
|---|---|
| `grupo_principal`, `grupo` | His main position and the other one |
| `minutos`, `partidos` | Minutes and matches in the other position |
| `nota_juego` | Play rating in the other position against its ranked players, from 180 minutes; empty below |

## `notas_partido.csv`

One row per performance of 45 minutes or more in a position. Descriptive: the ranking does
not come from it.

| Column | Meaning |
|---|---|
| `partido_id` | Match |
| `minutos` | Minutes in that position in that match |
| `nota` | Play rating of the performance against the other performances in the same position in the tournament |
| `Paradas` … `Presion` | Rating of the performance in each block |

## `pesos.csv`

One row per position and statistic of its template.

| Column | Meaning |
|---|---|
| `metricas_de_la_dimension` | Number of statistics in the block |
| `peso_dimension` | Declared weight of the block, from 0 to 1 |
| `peso_dimension_dimensiones_iguales`, `peso_dimension_metricas_iguales` | Weight of the block in the two alternative splits |
| `parte_efectiva` | Share of the differences in play rating between the players of the position that the block explains (weight times covariance of the block with the play rating, over the variance of the play rating). The shares of a position add up to 1 |

## `valor_esperado.csv`, `infravalorados.csv` and `infravalorados_segun_ligas.csv`

`valor_esperado.csv` has one row per ranked player. The other two are its rows in the
situations `Infravalorado` and `Depende de cómo se agrupen las ligas`.

| Column | Meaning |
|---|---|
| `nivel_liga` | League as it enters the model: each of the five big leagues (`ES1`, `GB1`, `IT1`, `L1`, `FR1`), `media` (Turkey, Netherlands, Portugal, Belgium, Saudi Arabia), `segunda`, `no seguida` (not followed by the source) or `resto` |
| `valor_esperado` | Typical value (median) before the tournament of an outfield player of his age, position and league |
| `veces_lo_esperado` | `valor_previo` over `valor_esperado`; cheap is two thirds or less |
| `veces_lo_esperado_agrupadas` | The same with the five big leagues as one level |
| `situacion` | `Infravalorado` (under 30, cheap both ways, top third of his position); `Depende de cómo se agrupen las ligas` (cheap only one way, top third); `Valía poco, pero no acabó en el tercio superior de su puesto`; `Valía lo normal o más`; `Tenía 30 años o más`; `Valoración anterior a mayo de 2024`; `Sin valoración previa al torneo`; `Portero: sin modelo de valor` |
| `cambio_dic_2024`, `cambio_jun_2026` | Value at the checkpoint over `valor_previo` |
| `cambio_esperado_dic_2024`, `cambio_esperado_jun_2026` | What that ratio was for a typical player of his age, value, position and league |

## `infravalorados_seguimiento.csv`

One row per period. A description, not a test.

| Column | Meaning |
|---|---|
| `desde`, `hasta` | Start and end of the period: `previo` (before the tournament) or a checkpoint |
| `infravalorados`, `mediana_infravalorados` | Undervalued players with both values, and the median of the ratio between them |
| `igual_de_baratos`, `mediana_igual_de_baratos` | The same for the other players under 30 who were cheap both ways and did not finish in the top third |

## `mercado.csv`

One row per player who took the field.

| Column | Meaning |
|---|---|
| `fecha_nacimiento` | Date of birth (Transfermarkt) |
| `tm_id`, `estado_cruce` | Transfermarkt identifier and how it was found: `cruzado` (matched by name and nationality), `a mano` (set by hand in `data/referencia/transfermarkt_ids.csv`) or `no está en la fuente` |
| `posicion_transfermarkt` | His usual position according to Transfermarkt |
| `valor_previo_antiguo` | Whether the last valuation before the tournament is older than May 2024 |
| `club_id` | Transfermarkt identifier of the club |
| `fecha_valor_dic_2024`, `fecha_valor_jun_2025`, `fecha_valor_dic_2025`, `fecha_valor_jun_2026` | Date of the value used at each checkpoint |
| `situacion_liga` | What is behind `liga`: `seguida` (a league the source follows), `segunda`, `no seguida` or `valoración antigua` |

## `onces.csv` and `onces_resumen.csv`

`onces.csv` has one row per player named in any of the six teams of the tournament;
`onces_resumen.csv` one row per team, plus one for all the players together.

| Column | Meaning |
|---|---|
| `onces`, `listas` | Number of teams he is in, and which |
| `once` | Team: `UEFA`, `Opta`, `WhoScored`, `FotMob`, `Flashscore`, `Sofascore` or `Todos los jugadores` |
| `jugadores_del_puesto` | Ranked players in his position |
| `jugadores` | Players of the team |
| `en_el_ranking`, `entre_los_tres_primeros` | Whether he is ranked and in the top three of his position; in the summary, how many are |
| `de_campo_en_el_ranking` | Ranked outfield players of the team: the top third is counted among them, because goalkeepers do not carry that label |
| `en_el_tercio_superior` | Whether he is in the top third of his position (empty for goalkeepers); in the summary, how many are |
| `percentil_mediano` | Median `percentil_nota` of the team's players |
| `tercio_superior_por_minutos`, `tercio_superior_por_partidos`, `tercio_superior_por_juego` | The same top third if players were ordered only by minutes, by matches played or by the play rating |
| `tercio_superior_al_azar` | How many would be in a top third picking at random: a third of the ranked outfield players |

## `partidos.csv`

| Column | Meaning |
|---|---|
| `fecha`, `fase` | Date and stage of the match |
| `local`, `visitante`, `goles_local`, `goles_visitante` | Teams and score (after extra time, without the shoot-out) |

## `ajuste_posesion.csv`

One row per action and position (`Todos` for all outfield players), from the wider sample.

| Column | Meaning |
|---|---|
| `accion` | Action whose count is adjusted (a column of `jugadores.csv`) |
| `posesion` | Whose possession it is related to: `del rival` (defensive actions) or `propia` (volume with the ball) |
| `exponente`, `exponente_estimado` | Declared exponent and the one estimated within players |
| `relacion_sin_ajustar`, `relacion_ajustada` | Correlation of the action per 90 with the team's possession within the same player, before and after the adjustment |
| `actuaciones`, `jugadores` | Performances of 45 minutes or more and players with five or more of them |

## `modelo_paradas.csv`

One row for the whole wider sample and one per competition: shots on target from open play.

| Column | Meaning |
|---|---|
| `competicion` | `Toda la muestra` or the competition |
| `tiros`, `goles`, `goles_esperados` | Shots on target, goals, and goals the post-shot model expected |
| `perdida_modelo`, `perdida_xg_recalibrado`, `perdida_xg_previo` | Log loss of the model, of pre-shot xG recalibrated for shots on target, and of pre-shot xG as it comes |
| `brier_modelo`, `brier_xg_recalibrado` | Brier score of the model and of the recalibrated pre-shot xG |

## `cifras_readme.csv`

| Column | Meaning |
|---|---|
| `clave`, `valor` | Name of each figure of the README and its text |

## `jugadores.csv`

One row per player who took the field, with everything he did in the tournament in any
position. Besides `nombre_completo` (full name) and the identity columns above, it has:

- **Counts**, listed below.
- **The same per 90 minutes**, with the suffix `_90`.
- **Rates**, from 0 to 1, empty without attempts.

Suffixes: `_aj` is a defensive count adjusted for the opponent's possession, match by
match; `_ajp` is a count of play with the ball at equal possession (multiplied by 0.5 over
the team's possession). `posesion` is the team's share of possession while he played and
`posesion_x_min` that share times his minutes.

| Columns | Meaning |
|---|---|
| `tiros`, `goles`, `goles_sin_penalti`, `npxg`, `penaltis`, `goles_penalti`, `xg_penaltis` | Shots and non-penalty xG (both without penalties), goals, penalties taken, scored and their xG |
| `goles_netos` | Goals from open play plus penalties scored minus the xG of the penalties taken |
| `recepciones_area`, `toques_area` | Passes received inside the box; involvements with the ball inside the box, one per involvement |
| `pases`, `pases_intentados`, `pases_completados` | Passes, passes attempted (without balls put out for an injury or with no recorded outcome) and completed |
| `pases_presion`, `pases_presion_intentados`, `pases_presion_completados` | The same under pressure |
| `pases_largos`, `pases_largos_completados` | Passes of 35 units of pitch (about 30 metres) or more |
| `pases_progresivos`, `conducciones_progresivas` | Completed open-play passes and carries that bring the ball 30, 15 or 10 metres closer to goal depending on where they start and end (Wyscout's distances) |
| `pases_ultimo_tercio`, `conducciones_ultimo_tercio`, `progresiones_ultimo_tercio` | Passes and carries into the final third, and their sum |
| `pases_al_area`, `conducciones_al_area`, `entradas_al_area` | Passes and carries into the box, and their sum |
| `pases_clave`, `asistencias`, `xa`, `xa_juego` | Open-play passes leading to a shot, assists, xG of the shots that follow his passes, and the same without set pieces |
| `centros`, `centros_completados`, `pases_filtrados` | Open-play crosses, completed crosses, completed through balls |
| `regates`, `regates_completados` | Dribbles attempted and completed |
| `controles_fallidos`, `desposesiones`, `perdidas` | Miscontrols, times dispossessed, and turnovers (miscontrols plus failed dribbles) |
| `faltas_recibidas`, `faltas_recibidas_ataque`, `faltas_cometidas` | Fouls won, fouls won when attacking, fouls committed |
| `entradas`, `entradas_ganadas`, `regateado` | Tackles, tackles that win the ball, times dribbled past |
| `intercepciones`, `intercepciones_ganadas` | Interceptions, and those that win the ball |
| `entradas_intercepciones`, `entradas_intercepciones_ganadas` | Tackles plus interceptions, all and won |
| `presiones`, `contrapresiones`, `recuperaciones_presion` | Pressures, counterpressures, and pressures after which his team has the ball within 5 seconds |
| `recuperaciones`, `despejes`, `bloqueos`, `bloqueos_ofensivos` | Ball recoveries, clearances, defensive blocks, offensive blocks |
| `aereos_ganados`, `aereos_perdidos` | Aerial duels won and lost |
| `xg_cadena`, `xg_elaboracion` | xG of the possessions with a shot he is involved in (xGChain), and the same without the involvement that shoots or assists (xGBuildup) |
| `goles_encajados`, `paradas`, `tiros_a_puerta_recibidos`, `penaltis_a_puerta_recibidos`, `penaltis_parados` | Goalkeeper: goals conceded, saves, shots on target faced, penalties on target faced and saved |
| `xg_a_puerta`, `varianza_paradas`, `goles_evitados` | Goalkeeper: goals the post-shot model expected from the shots on target, the variance of the goals conceded on them by chance, and expected minus conceded |
| `blocajes`, `punos`, `achiques`, `salidas`, `salidas_fuera_area`, `acciones_aereas_portero`, `salidas_achiques` | Goalkeeper: catches, punches, smothers, sweeper actions, those outside the box, catches plus punches, sweeper actions plus smothers |
| `pases_portero`, `pases_portero_completados`, `pases_portero_esperados`, `pases_portero_sobre_esperado` | Goalkeeper: passes, completed, expected to be completed given their difficulty, and completed minus expected |
| `balones_altos_al_area` | Goalkeeper: crosses and high passes the opponent sent into his box |
| `precision_pase`, `precision_pase_presion`, `precision_pase_largo`, `precision_centro` | Rates: passes completed over attempted, under pressure, long, and crosses |
| `exito_regate`, `exito_aereo`, `entrada_frente_regateado`, `xg_por_tiro` | Rates: dribbles completed, aerial duels won, tackles over tackles plus times dribbled past, non-penalty xG per shot |
| `porcentaje_paradas`, `goles_evitados_por_tiro`, `balones_altos_cortados`, `pases_sobre_lo_esperado`, `cuota_pases_largos` | Rates: saves over shots on target, goals prevented per shot on target, catches and punches over high balls into the box, passes completed above expected per pass, long passes over passes |

## Outside `outputs/`: the results page

[`web/datos/datos.js`](../web/datos/datos.js) is what the results page reads. It is
generated from the tables above by `python main.py --paso web` and adds no figure of its
own, with one exception: the XI built from the ranking (`once`), in which each slot of a
formation holds the ranked players whose main position (`posicion`) is that of the slot,
ordered by `nota`. Names of positions, blocks and statistics are in English there.

[`data/referencia/fotos.csv`](../data/referencia/fotos.csv) has one row per player with a
profile on the page (the ranked players):

| Column | Meaning |
|---|---|
| `wikidata` | Wikidata item found through the player's Transfermarkt identifier (`tm_id`) whose date of birth matches |
| `fichero`, `sha256` | File of the photograph in `web/img/jugadores` and its hash; empty if the player has none |
| `encuadre` | Where the photograph is centred when it is cropped (CSS `object-position`) |
| `titulo_commons`, `url_commons` | File on Wikimedia Commons and its page |
| `autor`, `licencia`, `url_licencia` | Author and licence as Commons gives them |
| `ancho`, `alto` | Size of the stored copy, in pixels |
| `motivo` | Why the player has no photograph: no image on his Wikidata item, a licence that is not accepted, an image too small, or discarded on sight (`fotos_a_mano.csv`) |
