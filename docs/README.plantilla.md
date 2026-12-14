# Who played best at Euro 2024, position by position?

This project rates what each player did at UEFA Euro 2024, within his position, from the
event data of all {{partidos}} matches, published by StatsBomb as open data. It describes
performance in this tournament; it does not estimate how good a player is.

<img src="docs/img/statsbomb-logo.png" alt="StatsBomb" width="220">

Data: [StatsBomb Open Data](https://github.com/hudl/open-data), read at a fixed version
(commit [`4b73468`](https://github.com/hudl/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb)).
The data are downloaded when the program runs and are not part of this repository: their
licence does not allow redistribution.

Every figure about the results in this file is computed by the code from the published
tables ([`euro2024/cifras.py`](euro2024/cifras.py)); the file itself is rebuilt from
[`docs/README.plantilla.md`](docs/README.plantilla.md).

## Terms used here

| Term | Meaning |
|---|---|
| Rating | The number beside each player, from 0 to 100: 90 % play rating and 10 % participation. It only compares players of the same position. |
| Play rating | How well he did the things his position is asked to do, per 90 minutes, compared with the ranked players of his position: the weighted mean of his block ratings. |
| Participation | How much of the tournament he played. A full match counts 1 and half a match 0.5; the total becomes a percentile within his position. |
| Percentile | The share of the ranked players of his position he beats on a statistic. 80 means better than 80 % of them; 50 is the middle. |
| Per 90 | A count divided by his minutes and multiplied by 90, so that a substitute and a starter can be compared. |
| Rate | Successes out of attempts, such as aerial duels won out of those contested. Below {{intentos_minimos}} attempts it does not count. |
| Template, block | A template is the list of statistics a position is judged on. A block is a group of them, such as defending, with its weight. |
| Top third | The best third of a position by rating. The share beside it is how often the player stays there in the simulations. |
| Simulation | The ranking recalculated with each player's matches drawn again at random from the ones he played. {{replicas}} of them show how much the order depends on which matches are counted. |
| Margin | How far a typical rating, or place, moves across the simulations. Two players closer than the margin of their position cannot be told apart. |
| xG (expected goals) | The chance that a shot ends in a goal, judged from many similar shots: 0.3 means that three in ten such shots go in. Non-penalty xG leaves penalties out. |
| xA (expected assists) | The xG of the shots that a player's passes set up. |
| xG chain, xG build-up | The xG of the attacks a player takes part in; build-up leaves out the shot and the pass just before it. |
| Possession-adjusted | Scaled for how much of the ball the opponent had: a team without the ball has more chances to defend. |
| Post-shot model | How likely a shot on target was to go in once its placement on the goal is known. It is how goalkeepers are judged. |
| Goals prevented | For a goalkeeper, the goals the post-shot model expected from the shots on target he faced minus the goals he conceded. |
| Correlation | How closely two figures move together, from −1 to 1: 0 is no relation, 1 means they always rise together, −1 that one falls when the other rises. |
| Median | The middle value: half the players are above it and half below. |

## Results

The full table is [`outputs/ranking.csv`](outputs/ranking.csv). The first three of each
position, with their rating out of 100:

| Position | 1 | 2 | 3 |
|---|---|---|---|
| Goalkeeper | {{portero_1}} | {{portero_2}} | {{portero_3}} |
| Centre back | {{central_1}} | {{central_2}} | {{central_3}} |
| Full back | {{lateral_1}} | {{lateral_2}} | {{lateral_3}} |
| Midfielder | {{centrocampista_1}} | {{centrocampista_2}} | {{centrocampista_3}} |
| Attacking midfielder or winger | {{mediapunta_1}} | {{mediapunta_2}} | {{mediapunta_3}} |
| Striker | {{delantero_1}} | {{delantero_2}} | {{delantero_3}} |

These positions are the order of one tournament, and the order is not firm. Each player
has three to seven matches, so one very good or very poor game weighs a lot. To measure
how much, the ranking is recalculated {{replicas}} times. Each of these simulations gives
every player a new set of matches drawn at random from the ones he actually played: as
many as he played, so one match can count twice and another not at all (a bootstrap by
match; no match is invented). This is how much a rating and a place move across them
([`outputs/margen_por_puesto.csv`](outputs/margen_por_puesto.csv)):

| Position | Players | Rating moves by | Place moves by | The first stays first |
|---|---|---|---|---|
| Goalkeeper | {{jugadores_portero}} | ±{{margen_nota_portero}} | ±{{margen_puesto_portero}} | {{primero_se_mantiene_portero}} |
| Centre back | {{jugadores_central}} | ±{{margen_nota_central}} | ±{{margen_puesto_central}} | {{primero_se_mantiene_central}} |
| Full back | {{jugadores_lateral}} | ±{{margen_nota_lateral}} | ±{{margen_puesto_lateral}} | {{primero_se_mantiene_lateral}} |
| Midfielder | {{jugadores_centrocampista}} | ±{{margen_nota_centrocampista}} | ±{{margen_puesto_centrocampista}} | {{primero_se_mantiene_centrocampista}} |
| Attacking midfielder or winger | {{jugadores_mediapunta}} | ±{{margen_nota_mediapunta}} | ±{{margen_puesto_mediapunta}} | {{primero_se_mantiene_mediapunta}} |
| Striker | {{jugadores_delantero}} | ±{{margen_nota_delantero}} | ±{{margen_puesto_delantero}} | {{primero_se_mantiene_delantero}} |

The ± is half the width of a band: in nine simulations out of ten, the rating of the median
player of the position stays inside a band twice that many points wide, and his place
inside one twice that many places wide. Two players closer than that margin cannot be
told apart. The margin says how much ratings move in general; it is not a range around
each player's own rating. On a 0 to 100 scale the best can only move down and the worst
only up, so the first of a position is first less often than his lead suggests. Three cases to read with care:

- Among full backs, Nuno Mendes ({{lateral_1_nota}}) and Theo Hernández
  ({{lateral_2_nota}}) are tied: they are {{laterales_diferencia}} apart. Which comes
  first depends on a rule, not on how they played: Theo won {{theo_aereos_ganados}} of his
  {{theo_aereos_disputados}} aerial duels, a rate that does not count below five attempts
  (the radar of the results page still shows it, marked as outside the rating).
  In the simulations Theo is first in {{lateral_2_veces_primero}} and Mendes in
  {{primero_se_mantiene_lateral}}.
- Among goalkeepers the order cannot be told apart from chance (see below).
- Ratings are comparable inside a position, not between positions.

The only label the project gives is **top third of the position**
(`tercio_superior` in the ranking, not used for goalkeepers). Next to it goes the share of
the simulations in which the player is in that top third (`prob_tercio_superior`): of the
{{en_el_tercio_superior}} players in a top third, {{tercio_superior_poco_firmes}} are in it
in fewer than half, and {{fuera_del_tercio_que_lo_alcanzan}} who are just outside reach
it in more than half. The label draws a line through players who cannot be told apart.

One more table comes out of the ranking: the undervalued players, in
[`outputs/infravalorados.csv`](outputs/infravalorados.csv). They are players whose market
value before the tournament was two thirds or less of what is usual for a player of their
age, position and league, and who finished in the top third of their position. There are
{{infravalorados}}: {{infravalorados_nombres}}.

The ranking can be set against the six teams of the tournament published when it ended
(UEFA's and those of Opta, WhoScored, FotMob, Flashscore and Sofascore), in
[`outputs/onces.csv`](outputs/onces.csv). Of the {{onces_jugadores}} different players they name,
{{onces_de_campo}} are outfield players, and {{onces_tercio_superior}} of those are in
the top third of their position here. That says less than it seems: ordering players only
by minutes played puts {{onces_por_minutos}} of them in a top third, and by matches played
{{onces_por_partidos}}; picking at random would give {{onces_al_azar}}. Those teams
mostly name players who went far.

## How a player is rated

**Minutes and position.** Time on the pitch is rebuilt from the events (starting line-up,
substitutions and red cards). Minutes are nominal: the share of each period the player
was on the pitch times its regulation length, so a full match is 90 minutes whatever the
added time. Brief absences for treatment are not subtracted, as in official minutes.

There are six position groups, the ones the published templates of Hudl StatsBomb, Driblab
and TransferRoom use: goalkeeper, centre back, full back, midfielder, attacking midfielder
or winger, and striker. Every action counts in the position the player occupied at that
moment. A player is rated in the position where he played most. Short spells elsewhere are
added to it: if in the whole tournament he did not reach 90 minutes in another position,
those minutes and what he did in them count in his main one, so the goal an attacking
midfielder scores in a quarter of an hour up front is not lost. This applies to
{{con_ratos_sueltos}} ranked players. From 90 minutes, what he did in another position is
listed apart ([`outputs/otros_puestos.csv`](outputs/otros_puestos.csv)). The sub-role
(wing back, single pivot, lone striker...) is published next to him.

To enter the ranking a player needs at least 270 minutes in the tournament, the length of
the three group matches, and at least 180 of them in his position: {{jugadores_ranking}} of the
{{jugadores_con_minutos}} who took the field. In the eight teams eliminated in the group
stage this leaves only those who played every minute. Everyone else is in
[`outputs/fuera_del_ranking.csv`](outputs/fuera_del_ranking.csv) with the reason;
{{fuera_por_repartir_puestos}} had the minutes but split them between positions. Arda
Güler reaches the 180 minutes as a striker only once his short spell in midfield is
added.

**Statistics.** Counts become values per 90 minutes, so that a substitute and a starter
can be compared, or rates (successes out of attempts), with the definitions data providers
publish where they exist. What is particular to this project:

- Defensive actions are adjusted for possession, because a team without the ball has
  more to defend. Match by match, each one is scaled towards what it would be with the
  ball shared evenly: `action * (0.5 / opponent's possession) ^ exponent`, where 0 is no
  adjustment and 1 a fully proportional one. The exponent is what the data show: comparing each player with himself across the 1,865 matches of the wider sample,
  clearances and blocks grow with about the square root of the opponent's possession
  (0.5), tackles and interceptions less (0.3), pressures by forwards more (0.7), and
  pressure regains not at all. A proportional adjustment, or the sigmoid StatsBomb
  published in 2014, overcorrects and ends up rewarding dominant teams.
- Penalties count as goals minus what was expected. A penalty is scored about four times
  in five, so scoring one adds 0.22 goals and missing one takes 0.78 away. Expected goals
  and shots stay penalty-free. Shoot-outs do not count.
- Touches in the box are counted once per involvement (receiving the ball inside or
  carrying it in). xG chain (the xG of every attack a player takes part in) and xG
  build-up (the same without the shot and the pass before it) are adaptations of
  StatsBomb's: several shots in
  one possession are combined as the chance of scoring at least once, and the build-up
  leaves out the whole involvement that ends in the shot or in the pass that assists it.
- Pass accuracy is over passes attempted: the {{pases_que_no_son_intentos}} balls put out
  for an injury or with no recorded outcome are not attempts.
- Fouls won count only when attacking. StatsBomb marks the fouls won by a player who is
  defending ({{faltas_recibidas_defendiendo}} of {{faltas_recibidas}}); they say nothing
  about dribbling or hold-up play.
- Blocks are the defensive ones; the {{bloqueos_ofensivos}} made by an attacker getting in
  the way of a clearance are counted apart.

**Templates and weights.** No data provider publishes how much each statistic weighs, and
these data are too few to learn the weights from results: how much a statistic goes with
winning is dominated by possession and by the level of the team. So the weights are chosen
and stated openly instead
([`euro2024/plantillas.py`](euro2024/plantillas.py), [`outputs/pesos.csv`](outputs/pesos.csv)):
the statistics of each position come from the providers' templates, grouped into blocks
(what the position is asked to do), and each block has a declared weight. Because chosen
weights are debatable, the ranking also gives each player's place under two other
splits.

| Position | What is asked of it (weight) |
|---|---|
| Centre back | Defending 40, aerial play 20, passing out 40 |
| Full back | Defending 35, progression 30, chance creation 25, ball security 10 |
| Midfielder | Ball winning 30, ball security 15, progression 35, creation and arrival 20 |
| Attacking midfielder or winger | Finishing 30, chance creation 35, dribbling 25, work off the ball 10 |
| Striker | Finishing 55, link play 20, hold-up play 10, pressing 15 |
| Goalkeeper | Shot stopping 60, command of the box 15, passing 25 |

**Rating.** The rating (`nota`) has two parts.

- The play rating (`nota_juego`), 90 % of it. Each statistic becomes the player's
  percentile among the ranked players of his position: 80 means he did better than 80 %
  of them. In each block the percentiles of
  its statistics are averaged, and that average becomes in turn the player's percentile in
  the block: better than X % of his position at defending. The play rating is the
  weighted mean of those block ratings, with the weights of his position. The second percentile gives every block
  the same spread before the weights are applied: without it, a block of five loosely
  related statistics varies far less than one of two and ends up counting half of what
  was declared. Whether a block then decides what its weight says also depends on how it
  relates to the others (below). The play rating measures what he did per 90 minutes,
  whether he played three matches or seven.
- Participation (`participacion`), 10 %. How much of the tournament he played, as a
  percentile among the ranked players of his position: a full match counts 1 and half a
  match 0.5 (`partidos_equivalentes`). A full match counts as one whether it lasts 90 minutes or
  120, and a group match counts the same as a final. The project's criterion is to reward
  both things, how a player performed and how far he went. What is counted is the number
  of matches, not their difficulty.

A rate needs at least {{intentos_minimos}} attempts to count (tackles against times
dribbled past, aerial duels, dribbles, xG per shot). Below that the statistic is left out
for that player and his block comes from the others, as it does for a player with no
attempts at all. It removes the absurd cases, a 4 out of 4 beating an 18 out of 20, and
nothing more: with the attempts one tournament gives, these rates hardly tell one player
from another beyond chance. It also leaves a step, since a player with five attempts
keeps a rate that one with four loses. On the results page the radar still draws a rate
left out, at the percentile it would have, marked as outside the rating; it changes no
rating. {{jugadores_con_un_porcentaje_sin_contar}} ranked
players have at least one rate left out; {{centrales_sin_entradas}} of the
{{jugadores_central}} centre backs made fewer than five tackles and times dribbled past
together, and with a minimum of ten the statistic would vanish for
{{centrales_con_menos_de_10}} of them.

The declared weights say what a point of each block is worth. They are not the share of
the differences between players that each block explains, which also depends on how the
blocks relate to each other (`parte_efectiva` in `pesos.csv`). For
{{puestos_con_pesos_cumplidos_nombres}} the two are within ten points in every block. For
the other {{puestos_sin_pesos_cumplidos}} they are not, for two different reasons. One
is arithmetic: in a weighted sum, a block with more than half the weight explains more
than its weight even if the blocks are unrelated. Among strikers finishing explains
{{efectiva_delantero_finalizacion}} of the differences (declared
{{declarada_delantero_finalizacion}}, which alone would already give
{{independiente_delantero_finalizacion}}), and among goalkeepers shot stopping explains
{{efectiva_portero_paradas}} (declared {{declarada_portero_paradas}};
{{independiente_portero_paradas}} with unrelated blocks). Some small blocks of those two
positions decide almost nothing: among goalkeepers, command of the box (declared
{{declarada_portero_dominio}}) explains {{efectiva_portero_dominio}}; among strikers,
hold-up play (declared {{declarada_delantero_espaldas}}) explains
{{efectiva_delantero_espaldas}} and link play (declared
{{declarada_delantero_asociacion}}) {{efectiva_delantero_asociacion}}. The other reason
is that some blocks pull against others: midfielders who create and get into the box tend
to win the ball less (correlation {{correlacion_centrocampista_creacion}} between the two
blocks), so the two cancel each other out and creation and arrival explains
{{efectiva_centrocampista_creacion}} with {{declarada_centrocampista_creacion}} declared,
so their order hardly looks at goals, xG or xA, while progression explains
{{efectiva_centrocampista_progresion}} (declared
{{declarada_centrocampista_progresion}};
{{independiente_centrocampista_progresion}} with unrelated blocks). And a
striker's finishing block measures mostly how many chances he gets and how often he is in
the box, not the goal: non-penalty xG and touches in the box carry most of it. Both
statistics are kept because both are in the reference template; they overlap only in
part.

The ranking of each position is ordered by the rating. There is no fixed scale of good
and excellent: 50 is the average player of the position, the best outfield rating is
{{mejor_nota_de_campo}}, and each position spreads differently. What to read is the place
in the position (`percentil_nota`: the share of the players of his position a player's
rating beats) and the margins above.

Participation weighs about what its 10 % says: measured by how much of the differences
in rating it explains, between {{participacion_parte_min}} and
{{participacion_parte_max}} depending on the position. It moves a player
{{participacion_cambio_medio}} places on average and {{participacion_cambio_max}} at
most, and in {{participacion_primeros_distintos}} of the six positions
({{participacion_primeros_distintos_nombres}}) the first on rating is not the first on
play alone (`puesto_juego`).

**Goalkeepers.** They are rated on statistics chosen to speak about the goalkeeper and
not about how much his team is attacked or how it plays: goals prevented per shot on
target (not in total, which would reward facing many shots), the share of high balls into
the box he claims, sweeping actions, and passes completed above what their difficulty
predicts. They are ranked by their rating like every other position, but on far less
evidence: shot stopping rests on the {{porteros_tiros_min}} to {{porteros_tiros_max}}
shots on target each goalkeeper faced ({{porteros_tiros_mediana}} for the median one),
and on whether each one went in. A striker's finishing rests on few shots too
({{delanteros_tiros_min}} to {{delanteros_tiros_max}}, {{delanteros_tiros_mediana}} for
the median one), but it is judged mostly on volume, not on the outcome of each shot. One
goal more costs the median goalkeeper {{porteros_un_gol_mas_mediana}} places and one
fewer gains him {{porteros_un_gol_menos_mediana}}: between the two his place spans
{{porteros_un_gol_mediana}} of the {{jugadores_portero}}. {{porteros_ejemplo_nombre}},
{{porteros_ejemplo_puesto}} with {{porteros_ejemplo_tiros}} shots on target faced, would
be anywhere from {{porteros_ejemplo_mejor}} to {{porteros_ejemplo_peor}}.

The order of the goalkeepers describes who did better in these matches; it does not show
who is the better goalkeeper. If they were all equally good, luck alone would make them
differ more than they actually do: the variance of their goals prevented per shot is
{{porteros_varianza_observada}}, against {{porteros_varianza_por_azar}} from luck alone. The ranking gives next to
each goalkeeper the shots he faced, the goals he prevented and their margin
(`margen_goles_evitados`, how much the goals conceded on those shots vary by chance):
none prevented more than twice his margin, and the most is
{{porteros_max_veces_margen_nombre}}, {{porteros_max_veces_margen}} times. For that reason
no label is given to goalkeepers.

**Undervalued players.** "Undervalued" is used as in recruitment analytics: a player whose
market value is below what a model estimates. It does not claim the market was wrong. The
only economic data here are Transfermarkt market values, which are that community's
estimates: there are no transfer fees, salaries or contracts, so this is about value, not
about what a signing would cost.

A single value cap does not work: 15 million is little for a winger in a big league and a
lot for a centre back in a small one. Each player's value before the tournament is
compared with his expected value: what an outfield player of his age, position and league
was worth then, from a regression on the {{valor_jugadores_de_la_regresion}} outfield
players of the tournament with a recent valuation. It does not use the rating. Fitted on
the logarithm of the value, it gives the typical value (the median) of such a player, not
the mean.

The league enters in two ways, and a player has to be cheap under both. With each of the
five big leagues on its own, the model explains {{valor_explicado_separadas}} of the
differences in value; with the five grouped as one level, {{valor_explicado_agrupadas}},
and a Bundesliga or Serie A player looks cheap only because he is compared with Premier
League ones. An undervalued player is a ranked outfield player under 30, worth two thirds
or less of his expected value under both, who finished in the top third of his position.
Those who are cheap under only one are listed apart, in
[`outputs/infravalorados_segun_ligas.csv`](outputs/infravalorados_segun_ligas.csv):
{{dependen_nombres}}. Dan Ndoye misses the list narrowly: he was worth
{{ndoye_veces}} times his expected value with the leagues apart and
{{ndoye_veces_agrupadas}} with them grouped.

The list is short, and that is what one should expect. Of the {{pueden_entrar}} players
who could enter it, only {{baratos}} were cheap: a ranked player is a starter for his
national team and is worth {{veces_lo_esperado_mediana}} times his expected value (the
median), because that value is estimated on every outfield player of the tournament,
substitutes included. And being cheap went with a weaker tournament:
{{baratos_arriba_jugadores}} of the {{baratos}} cheap ones ({{baratos_arriba}}) finished
in the top third of their position, against {{no_baratos_arriba_jugadores}} of the other
{{no_baratos}} ({{no_baratos_arriba}}). With {{baratos}} players this only describes.

None of the three is firmly in the top third. In the simulations they are in it
this often: {{infravalorados_sigue_arriba}}. What happened to their value afterwards
is given as a description, not as proof: by June 2026 the three had multiplied it by
{{seguimiento_lista}} (the median), and the {{seguimiento_resto_jugadores}} players who
were just as cheap and finished lower by {{seguimiento_resto}}
([`outputs/infravalorados_seguimiento.csv`](outputs/infravalorados_seguimiento.csv)).
Players who were cheap for their profile tend to go up anyway
({{baratos_que_subieron}} of the {{baratos}} did, against {{no_baratos_que_subieron}} of
the other {{no_baratos}}), the market watched the same tournament, and three players are
a list of cases. The expected value does not see injuries, contracts,
club minutes or how old a valuation is. Every ranked player's situation, in the list or
not, is in [`outputs/valor_esperado.csv`](outputs/valor_esperado.csv).

## Two tools calibrated on a wider sample

The ratings use only Euro 2024, but two adjustments need more matches than the
{{partidos}} of the tournament to be estimated. Both are fitted on 1,865 matches of the open data
(Euro 2024 plus ten other competitions: two World Cups, Euro 2020, Copa América 2024, the
Africa Cup of Nations 2023 and five league seasons of 2015/16, one of them only the 34
matches of Bayer Leverkusen) and describe how football works, not how good these players
are. The competitions were not collected with the same criteria, so everything compared
across them is compared inside each player or inside each competition.

- **How defensive actions grow with the opponent's possession.** The exponents above are
  estimated by comparing each player with himself across matches. The check is in
  [`outputs/ajuste_posesion.csv`](outputs/ajuste_posesion.csv): within the same player,
  the correlation of pressures with his team's possession goes from
  {{presiones_sin_ajustar}} to {{presiones_ajustadas}} for attacking midfielders and
  wingers once adjusted.
- **How dangerous a shot on target is.** The open data only carry pre-shot xG, which
  cannot tell a shot into the top corner from one at the keeper. Goals prevented come from
  a post-shot model fitted here: on {{modelo_tiros}} shots on target, penalties apart,
  its log loss (how far the predicted chances of a goal are from what happened; lower is
  better) is
  {{modelo_perdida}}, against {{modelo_perdida_recalibrado}} for pre-shot xG recalibrated
  for shots on target, which is the fair comparison (pre-shot xG as it comes, meant for
  every shot, gives {{modelo_perdida_previo}}). In Euro 2024 the model expected
  {{modelo_euro_esperados}} goals from the shots on target and {{modelo_euro_goles}} went
  in, so the goalkeepers of this tournament come out above zero on average
  ({{porteros_evitados_de_media}} goals prevented each among the ranked ones); that shifts
  them all in the same direction and barely changes their order
  ([`outputs/modelo_paradas.csv`](outputs/modelo_paradas.csv)).

## What the ranking cannot say

- **It does not separate the player from his team.** For outfield players the play rating
  correlates between {{posesion_correlacion_min}} and {{posesion_correlacion_max}} with
  his team's possession, depending on the position. The rating is not corrected for it,
  because part of having the ball is the player's and his team's doing. What the ranking
  gives instead is the place each player would have if the volume of play with the ball
  (progressive passes and carries, entries into the box, touches in it, build-up) were
  counted at equal possession (`puesto_posesion`): it moves a player
  {{posesion_cambio_medio}} places on average and {{posesion_cambio_max}} at most.
- **Participation is mostly how far the team went.** A player who played all three
  matches of a team eliminated in the group stage is at the bottom of participation; those
  of the finalists are at the top. For a goalkeeper, who is never substituted,
  participation is almost only his team's run.
- **Neither part of the rating knows the opponent.** An action counts the same against
  any team, and participation counts matches, not how hard they were. Four third-placed
  teams went through, so reaching the round of 16 also depended on the group drawn.
- **It does not say how good a player is.** It describes three to seven matches.
- **Centre backs are measured by what they do, not by what they prevent.** Robin Le
  Normand, a champion, is {{le_normand_puesto}} of {{jugadores_central}} and William
  Saliba {{saliba_puesto}}: a defender who rarely needs to tackle or clear scores low on
  tackles and clearances.
- **Goalkeepers are rated per shot.** Giorgi Mamardashvili faced the most shots on target
  ({{mamardashvili_tiros}}) and is {{mamardashvili_evitados_puesto}} in total goals
  prevented, but per shot he is mid-table, and he is {{mamardashvili_puesto}} of
  {{jugadores_portero}}.
- **Agreeing with the teams of the tournament is not proof.** Those teams also reward
  going far (UEFA's has six Spaniards), none explains its formula, and they hardly agree
  with each other on centre backs or on the striker. Of the
  {{onces_de_campo_en_tres_o_mas}} outfield players named in three or more of them,
  {{onces_de_campo_en_tres_o_mas_arriba}} are in the top third of their position here.
  The goalkeeper named in {{mamardashvili_onces}} of the six, Mamardashvili, is {{mamardashvili_puesto}} of
  {{jugadores_portero}} in an order that cannot be told from chance.
- **Role matters inside a position.** On play alone, wing backs rate
  {{carrilero_menos_que_lateral}} points below full backs, interior midfielders
  {{interior_menos_que_doble_pivote}} below those in a double pivot (two holding
  midfielders side by side), and the strikers who
  played in a front two {{dos_puntas_menos_que_punta}} below lone strikers. The front twos
  are those of Slovenia and Georgia, so role and team cannot be told apart there. The
  ranking gives each player's place among those of his sub-role when there are enough of
  them (`percentil_nota_subrol`).
- **Some positions are decided by a few minutes.** {{repartidos}} ranked players spent
  less than 60 % of their time in their main position (`puesto_repartido`). Kylian Mbappé
  is rated as a striker by {{mbappe_minutos_de_mas}} minutes.
- **Minutes off the bench count like any others.** In the wider sample, the same player
  produces more per 90 minutes off the bench than as a starter. The ranking gives the minutes each player played in matches he did not start
  (`minutos_suplente`): Daniel Olmo, {{olmo_puesto}} of his position, played
  {{olmo_suplente}} of his minutes that way.

## Outputs

What every column means is in [`docs/diccionario_de_datos.md`](docs/diccionario_de_datos.md).
Column names and values are in Spanish.

| File | Content |
|---|---|
| [`outputs/ranking.csv`](outputs/ranking.csv) | One row per ranked player: place, rating, top-third label and how often he keeps it, play rating, participation, minutes, rating of each block, place on play alone, under other weights and at equal possession and, for goalkeepers, shots faced, goals prevented and their margin |
| [`outputs/margen_por_puesto.csv`](outputs/margen_por_puesto.csv) | How much ratings and places move in each position across the simulations (each player's matches drawn again at random) |
| [`outputs/detalle.csv`](outputs/detalle.csv) | Where each play rating comes from: one row per player and statistic of his template, with its value, attempts and percentile, and the weight, rating and points of its block |
| [`outputs/infravalorados.csv`](outputs/infravalorados.csv), [`infravalorados_segun_ligas.csv`](outputs/infravalorados_segun_ligas.csv) | The undervalued players, and those who would be with only one of the two ways of grouping leagues |
| [`outputs/valor_esperado.csv`](outputs/valor_esperado.csv), [`infravalorados_seguimiento.csv`](outputs/infravalorados_seguimiento.csv) | Every ranked player's value against the expected one and his situation; and how the value of the undervalued and of the other cheap players changed afterwards |
| [`outputs/onces.csv`](outputs/onces.csv), [`onces_resumen.csv`](outputs/onces_resumen.csv) | The players of the six teams of the tournament and where each one is in the ranking; and, per team, how many are in a top third here, by minutes alone, by matches alone and at random |
| [`outputs/jugadores.csv`](outputs/jugadores.csv) | Every player who took the field: minutes, position and all statistics |
| [`outputs/fuera_del_ranking.csv`](outputs/fuera_del_ranking.csv) | Every player who took the field and is not ranked, with the reason |
| [`outputs/notas_partido.csv`](outputs/notas_partido.csv) | Play rating of every performance of 45 minutes or more in a position; descriptive, the ranking does not come from it |
| [`outputs/otros_puestos.csv`](outputs/otros_puestos.csv) | What players did outside their main position from 90 minutes, with a play rating from 180 |
| [`outputs/pesos.csv`](outputs/pesos.csv) | The templates: statistics, blocks, declared weights and the share of the differences each block explains |
| [`outputs/partidos.csv`](outputs/partidos.csv) | The {{partidos}} matches of the tournament |
| [`outputs/mercado.csv`](outputs/mercado.csv) | Age and Transfermarkt market value of every player before the tournament and up to June 2026, from [`dcaribou/transfermarkt-datasets`](https://github.com/dcaribou/transfermarkt-datasets) (CC0), downloaded on 13 December 2026 with valuations up to 12 June 2026; {{sin_cruzar}} player is not in that source |
| [`outputs/ajuste_posesion.csv`](outputs/ajuste_posesion.csv), [`modelo_paradas.csv`](outputs/modelo_paradas.csv) | The checks of the two tools calibrated on the wider sample |
| [`outputs/cifras_readme.csv`](outputs/cifras_readme.csv) | The figures of this file |

## Results website

[`web/`](web/) holds a page that shows these tables: the six rankings with filters, a
profile of every ranked player, a comparison of players of the same position, charts, the
method, the decisions and what the ranking cannot say. It is a static page with no build
step: open [`web/index.html`](web/index.html), or serve the folder with
`python -m http.server -d web`. Like this file, it is generated:
`python main.py --paso web` gathers the published tables into
[`web/datos/datos.js`](web/datos/datos.js) and fills
[`web/plantilla.html`](web/plantilla.html) with the same figures, and a test fails if the
published page is not the generated one.

Two things on the page are not in the tables above:

- An XI built from the ranking ([`euro2024/web.py`](euro2024/web.py)). There is no overall
  table, so it cannot be the eleven best players: each slot of a 4-2-3-1 goes to the
  highest-rated ranked player of that position who played mostly on that side of the
  pitch, so nobody changes position or side. One slot is set by hand (`web.A_MANO`): Pepe,
  right-footed, plays at right centre back although most of his minutes were at left
  centre back. The slot is not the role he had: a midfielder who played on one side of a
  midfield three can fill a place in a midfield of two, because his rating compares him
  with every midfielder. It is a way of showing the six rankings on a pitch, with every
  limit of theirs, not a team of the tournament.
- Player photographs ([`euro2024/fotos.py`](euro2024/fotos.py),
  [`data/referencia/fotos.csv`](data/referencia/fotos.csv)), from Wikimedia Commons under
  the licence of each file. A player is found on Wikidata by his Transfermarkt identifier
  and his date of birth has to match; a player without a photograph that can be reused
  shows three letters of his surname.

## Running it

Python 3.12 (the only version it has been tested on).

```
python -m venv .venv
.venv\Scripts\activate            # Linux and macOS: source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt -c constraints.txt
python main.py
pytest
```

The tables are already in `outputs/`; running the program rebuilds them exactly, byte for byte.
A full first run needs the network and several GB of free disk. Besides Euro 2024 it
brings in 1,814 more matches from ten other competitions and reduces each one to compact
tables; the original files of those competitions are only deleted if asked
(`--liberar-espacio`).

`python main.py --paso <step>` runs one step: `datos` (download), `muestra` (wider
sample), `porteros` (shot-stopping model), `jugadores`, `indice` (ranking), `onces`,
`mercado`, `infravalorados`, `cifras` (the figures of this file and the file
itself) and `web` (the results page). Each step checks its inputs first and rebuilds whatever is missing or was
made with another version of the code; `--rehacer` forces it, and `--salidas` and
`--intermedio` send the tables elsewhere. The files read from StatsBomb and Transfermarkt
are recorded with their hashes in [`data/referencia/`](data/referencia/).

`pytest -m "not datos"` runs the tests that need no data: each definition on small
made-up matches. With the data downloaded, the rest check facts of the tournament (the
107 goals scored by a player, the six top scorers with three goals, the 690 minutes of
the England players who played every minute), what any method must fulfil, and that the
published tables and this file are exactly what the code produces
([`tests/README.md`](tests/README.md)).

## How the decisions were made

Every methodological decision is recorded in [`docs/decisiones.md`](docs/decisiones.md)
(in Spanish): what was decided, why, the alternatives considered and what an internal
review found. It is not an external audit, and its objections were not always followed.
Several first choices did not survive it, among them weights learned from results, the sigmoid
possession adjustment, fixed thresholds for a good tournament and a list of undervalued
players that depended on how leagues were grouped. An index that pulled each rating
towards the average according to how little the player had played, calibrated on league
seasons of other players, was built and then dropped: the project describes this
tournament, and that index answered a different question.

[`reports/`](reports/) holds the review of how data providers, clubs and governing bodies
rate players. It found no industry-standard table of weights: providers share a procedure
(per-90 values, a minutes threshold, comparison within the position, possession
adjustment), not numbers.

The project started as a course assignment, kept in
[`notebooks/entregable_original.ipynb`](notebooks/entregable_original.ipynb) as it was
handed in; it is not part of the method and does not run with these requirements.

## Licence

The code is under the MIT licence. The data belong to StatsBomb and are used under the
[StatsBomb Open Data user agreement](https://github.com/hudl/open-data/blob/master/LICENSE.pdf).
The photographs, flags, typefaces and chart library served from [`web/`](web/) keep their
own licences, which are listed on the page and beside each of them.
