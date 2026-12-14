/* Graficos de la seccion de analisis. Cada uno responde a una pregunta sobre el ranking y
   lleva su tabla con los mismos datos. */
(function () {
  "use strict";

  const E = window.E24;
  const D = E.D;
  const f = E.f;
  const h = E.h;
  const d3 = window.d3;

  const corto = (g) => (g.id === "Mediapunta/Extremo" ? "Att. midfielders, wingers" : g.plural);
  const lienzoDe = (id) => E.id(id).querySelector(".lienzo");
  const abrir = (p) => E.abrirFicha(p.j.id);
  const marca = (v) => String(Number(v.toFixed(3)));

  // --- cuanto se separan los jugadores de un puesto -------------------------------------------
  function tiras() {
    E.g.montar(lienzoDe("fig-tiras"), (lienzo, ancho) =>
      E.g.tiras(lienzo, ancho, {
        etiqueta: "Rating of every ranked player, one row per position",
        // en pantallas estrechas el nombre del primero va en el rotulo de la fila, no sobre los puntos
        filas: D.grupos.map((g) => ({ nombre: corto(g), sub: g.jugadores + " players" + (ancho < 620 ? " · 1st " + E.apellido(g.lista[0].nombre) : ""), corchete: g.margen_nota, puntos: g.lista.map((j) => ({ x: j.nota, lleno: j.tercio === true, rotulo: j.puesto === 1 && ancho >= 620 ? E.apellido(j.nombre) : null, j: j })) })),
        dominio: [0, 100],
        eje: "Rating",
        aviso: (p) => E.avisoDeJugador(p.j, p.j.tercio === null ? [] : [["Simulations in top third", f.pct(p.j.prob)]]),
        alClic: abrir,
      })
    );
    E.tablaDeDatos(
      E.id("fig-tiras"),
      ["Position", "Players", "Best", "Median", "Lowest", "Margin of a rating, points either way", "Margin of a place, either way"],
      D.grupos.map((g) => [g.nombre, g.jugadores, f.n(g.lista[0].nota, 1), f.n(d3.median(g.lista, (j) => j.nota), 1), f.n(g.lista[g.lista.length - 1].nota, 1), f.n(g.margen_nota, 1), f.n(g.margen_puesto, 1)])
    );
  }

  // --- los primeros de un puesto, en barras ---------------------------------------------------
  function barras() {
    const figura = E.id("fig-barras");
    const selector = E.id("barras-puesto");
    let grupo = "Mediapunta/Extremo";
    let lista = [];
    E.opciones(selector, D.grupos.map((g) => [g.id, g.plural]), grupo);
    const preparar = function () {
      const g = E.grupo.get(grupo);
      lista = g.lista.slice(0, 15);
      E.id("barras-sub").textContent = "Rating of the first " + lista.length + " of the " + g.jugadores + " ranked " + g.plural.toLowerCase() + ". " + (g.id === "Portero" ? "Goalkeepers carry no top-third label." : "Highlighted bars are in the top third of the position.");
      E.id("barras-nota").textContent = E.margenEnPalabras(g) + " Bars closer than that cannot be told apart. Select a bar to open the player's profile.";
      E.tablaDeDatos(figura, ["Player", "Place", "Team", "Rating", "Play rating", "Participation"], g.lista.map((j) => [j.nombre, j.puesto, j.equipo, f.n(j.nota, 1), f.n(j.juego, 1), f.n(j.participacion)]));
    };
    preparar();
    const pintar = E.g.montar(figura.querySelector(".lienzo"), (lienzo, ancho) =>
      E.g.barras(lienzo, ancho, {
        etiqueta: "Rating of the first players of the position: " + E.grupo.get(grupo).plural,
        filas: lista.map((j) => ({ nombre: j.puesto + ". " + j.nombre, sub: j.equipo, j: j, barras: [{ v: j.nota, acento: j.tercio === true }] })),
        dominio: [0, 100],
        grosor: 12,
        anchoEtiqueta: 264,
        formato: (v) => f.n(v, 1),
        formatoEje: (v) => v,
        aviso: (fila) => E.avisoDeJugador(fila.j, fila.j.tercio === null ? [] : [["Simulations in top third", f.pct(fila.j.prob)]]),
        alClic: (fila) => E.abrirFicha(fila.j.id),
      })
    );
    selector.addEventListener("change", function () {
      grupo = selector.value;
      preparar();
      pintar();
    });
  }

  // --- peso declarado y parte que explica cada bloque -----------------------------------------
  function pesos() {
    const tanto = (v) => (Math.abs(v) < 0.5 ? "0%" : (v < 0 ? "−" : "") + Math.abs(Math.round(v)) + "%");
    E.g.montar(lienzoDe("fig-pesos"), (lienzo, ancho) =>
      E.g.mancuerna(lienzo, ancho, {
        etiqueta: "Declared weight of each block and the share of the differences it explains, by position",
        grupos: D.grupos.map((g) => ({ nombre: g.plural, filas: g.dimensiones.map((d) => ({ nombre: d.nombre, a: d.peso * 100, b: d.efectiva * 100 })) })),
        dominio: [-6, 94],
        cero: true,
        nombreA: "Declared",
        nombreB: "Explains",
        formato: tanto,
        formatoEje: tanto,
        anchoEtiqueta: 172,
      })
    );
    const filas = [];
    D.grupos.forEach((g) => g.dimensiones.forEach((d) => filas.push([g.nombre + ": " + d.nombre, f.pct(d.peso), tanto(d.efectiva * 100), f.pct(d.peso_iguales), f.pct(d.peso_metricas)])));
    E.tablaDeDatos(E.id("fig-pesos"), ["Block", "Declared weight", "Share explained", "Weight with equal blocks", "Weight with equal statistics"], filas);
  }

  // --- cuanto aguanta el orden al volver a sortear los partidos -------------------------------
  function estabilidad() {
    const tanto = (v) => Math.round(v) + "%";
    E.g.montar(lienzoDe("fig-estabilidad"), (lienzo, ancho) =>
      E.g.barras(lienzo, ancho, {
        etiqueta: "Share of the simulations in which the first stays first and a top-three player stays in the top three, by position",
        filas: D.grupos.map((g) => ({ nombre: corto(g), barras: [{ v: g.primero * 100, color: E.color.series[0] }, { v: g.tres_primeros * 100, color: E.color.series[1] }] })),
        dominio: [0, 100],
        grosor: 9,
        formato: tanto,
        formatoEje: tanto,
        aviso: (fila) => [h("b", { text: fila.nombre }), h("dl", null, h("dt", null, h("i", { class: "clave", style: "background:" + E.color.series[0] }), "The first stays first"), h("dd", { text: tanto(fila.barras[0].v) }), h("dt", null, h("i", { class: "clave", style: "background:" + E.color.series[1] }), "Top three stay"), h("dd", { text: tanto(fila.barras[1].v) }))],
      })
    );
    E.tablaDeDatos(E.id("fig-estabilidad"), ["Position", "First of the ranking", "The first stays first", "A top-three player stays in the top three"], D.grupos.map((g) => [g.nombre, g.lista[0].nombre, f.pct(g.primero), f.pct(g.tres_primeros)]));
  }

  // --- porteros: goles evitados y lo que varian por azar ---------------------------------------
  function porteros() {
    const lista = E.grupo.get("Portero").lista;
    const signo = (v) => (v > 0 ? "+" : "") + f.n(v, 1);
    E.g.montar(lienzoDe("fig-porteros"), (lienzo, ancho) =>
      E.g.intervalos(lienzo, ancho, {
        etiqueta: "Goals prevented by each ranked goalkeeper with the margin of chance",
        // la linea abarca dos margenes, que es el criterio del proyecto ("mas de dos veces su margen")
        filas: lista.map((j) => ({ orden: j.puesto, nombre: j.nombre, corto: E.apellido(j.nombre), v: j.portero[1], m: 2 * j.portero[2], j: j })),
        eje: "Goals prevented",
        referencia: "as expected",
        aviso: (fila) => E.avisoDeJugador(fila.j, [["Shots on target faced", f.n(fila.j.portero[0])], ["Goals prevented", signo(fila.v)], ["By chance, either way", f.n(fila.j.portero[2], 1)], ["The line: twice that, either way", f.n(fila.m, 1)], ["Times his margin", f.n(Math.abs(fila.v) / fila.j.portero[2], 2)]]),
        alClic: (fila) => E.abrirFicha(fila.j.id),
      })
    );
    E.tablaDeDatos(E.id("fig-porteros"), ["Goalkeeper", "Place", "Shots on target faced", "Goals prevented", "By chance, either way", "Times that margin"], lista.map((j) => [j.nombre, j.puesto, j.portero[0], signo(j.portero[1]), f.n(j.portero[2], 1), f.n(Math.abs(j.portero[1]) / j.portero[2], 2)]));
  }

  // --- dispersion: dos estadisticas de un puesto ------------------------------------------------
  const PREGUNTAS = [
    { texto: "Do strikers who get chances also live in the box?", grupo: "Delantero", x: "m:npxg_90", y: "m:toques_area_90", nota: "A striker's finishing block measures mostly how many chances he gets and how often he is in the box. Both statistics are kept because both are in the reference template; they overlap only in part." },
    { texto: "Does the play rating follow the team's possession?", grupo: "Centrocampista", x: "posesion", y: "juego", nota: "The rating is not corrected for possession, because part of having the ball is the player's and his team's doing. The place each player would have at equal possession is published beside it." },
    { texto: "Do centre backs who defend more pass out less?", grupo: "Central", x: "d:0", y: "d:2", nota: "Centre backs are measured by what they do, not by what they prevent: a defender who rarely needs to tackle or clear scores low on defending." },
    { texto: "Do midfielders who win the ball also create and arrive?", grupo: "Centrocampista", x: "d:0", y: "d:3", nota: "Among midfielders these two blocks run against each other. Creation and arrival, declared at " + D.cifras.declarada_centrocampista_creacion + ", ends up explaining " + D.cifras.efectiva_centrocampista_creacion + " of the differences in play rating." },
    { texto: "Does creating chances go with dribbling?", grupo: "Mediapunta/Extremo", x: "m:xa_juego_90", y: "m:regates_completados_90", nota: "Open-play xA and dribbles completed, per 90 minutes, among the ranked attacking midfielders and wingers." },
    { texto: "Does shot stopping go with facing many shots?", grupo: "Portero", x: "tiros", y: "d:0", nota: "Goalkeepers are rated per shot on target, not in total, so that facing many shots is not rewarded." },
  ];

  function variables(g) {
    const lista = [
      { clave: "nota", nombre: "Rating", valor: (j) => j.nota, formato: (v) => f.n(v) },
      { clave: "juego", nombre: "Play rating", valor: (j) => j.juego, formato: (v) => f.n(v) },
      { clave: "participacion", nombre: "Participation", valor: (j) => j.participacion, formato: (v) => f.n(v) },
      { clave: "posesion", nombre: "Team's possession while he played, %", valor: (j) => j.posesion * 100, formato: (v) => f.n(v) },
      { clave: "minutos", nombre: "Minutes", valor: (j) => j.minutos, formato: (v) => f.n(v) },
      { clave: "edad", nombre: "Age", valor: (j) => j.edad, formato: (v) => f.n(v) },
    ];
    if (g.id === "Portero") lista.push({ clave: "tiros", nombre: "Shots on target faced", valor: (j) => j.portero[0], formato: (v) => f.n(v) });
    g.dimensiones.forEach((d, i) => lista.push({ clave: "d:" + i, nombre: "Block: " + d.nombre, valor: (j) => j.dims[i], formato: (v) => f.n(v) }));
    g.metricas.forEach(function (m, i) {
      const escala = m.formato === "p" || m.formato === "pp" ? 100 : 1;
      const decimales = escala === 100 ? 0 : Number(m.formato.slice(1));
      lista.push({ clave: "m:" + m.id, nombre: m.nombre + (escala === 100 ? ", %" : ""), valor: (j) => (j.mets[i][0] === null ? null : j.mets[i][0] * escala), formato: (v) => (Math.abs(v) >= 10 ? f.n(v, Math.min(decimales, 1)) : f.n(v, decimales)) });
    });
    return lista;
  }

  function correlacion(puntos) {
    const n = puntos.length;
    if (n < 3) return null;
    const mx = d3.mean(puntos, (p) => p.x);
    const my = d3.mean(puntos, (p) => p.y);
    const sxy = d3.sum(puntos, (p) => (p.x - mx) * (p.y - my));
    const sxx = d3.sum(puntos, (p) => (p.x - mx) * (p.x - mx));
    const syy = d3.sum(puntos, (p) => (p.y - my) * (p.y - my));
    return sxx && syy ? sxy / Math.sqrt(sxx * syy) : null;
  }

  function dispersion() {
    const figura = E.id("fig-dispersion");
    const sel = { pregunta: E.id("dispersion-pregunta"), grupo: E.id("dispersion-puesto"), x: E.id("dispersion-x"), y: E.id("dispersion-y") };
    const estado = { pregunta: 0, grupo: PREGUNTAS[0].grupo, x: PREGUNTAS[0].x, y: PREGUNTAS[0].y };
    let control = null;

    // botones de acercar y alejar, junto al de volver
    const volver = E.id("dispersion-volver");
    const mas = h("button", { type: "button", class: "boton boton-linea boton-menor", "aria-label": "Zoom in", text: "+", onclick: () => control && control.acercar(1.6) });
    const menos = h("button", { type: "button", class: "boton boton-linea boton-menor", "aria-label": "Zoom out", text: "−", onclick: () => control && control.acercar(1 / 1.6) });
    volver.parentNode.insertBefore(mas, volver);
    volver.parentNode.insertBefore(menos, volver);
    volver.addEventListener("click", () => control && control.volver());

    function preparar() {
      const g = E.grupo.get(estado.grupo);
      const vars = variables(g);
      const vx = vars.find((v) => v.clave === estado.x) || vars[0];
      const vy = vars.find((v) => v.clave === estado.y) || vars[1];
      estado.x = vx.clave;
      estado.y = vy.clave;
      E.opciones(sel.pregunta, PREGUNTAS.map((p, i) => [i, p.texto]).concat([["", "Your own choice"]]), estado.pregunta === null ? "" : estado.pregunta);
      E.opciones(sel.grupo, D.grupos.map((x) => [x.id, x.plural]), estado.grupo);
      E.opciones(sel.x, vars.map((v) => [v.clave, v.nombre]), estado.x);
      E.opciones(sel.y, vars.map((v) => [v.clave, v.nombre]), estado.y);
      const puntos = g.lista.map((j) => ({ x: vx.valor(j), y: vy.valor(j), lleno: j.tercio === true, rotulo: E.apellido(j.nombre), peso: j.nota, j: j })).filter((p) => p.x !== null && p.y !== null);
      const r = correlacion(puntos);
      const pregunta = estado.pregunta === null ? null : PREGUNTAS[estado.pregunta];
      E.id("dispersion-titulo").textContent = pregunta ? pregunta.texto : "How do two statistics relate inside a position?";
      E.id("dispersion-sub").textContent = "Each mark is one of the " + puntos.length + " ranked " + g.plural.toLowerCase() + "; filled marks are in the top third. Use the buttons, pinch, or hold Ctrl and scroll to zoom; drag to move.";
      const nota = E.vaciar(E.id("dispersion-nota"));
      E.poner(nota, [r === null ? null : h("strong", { style: "color:var(--tinta);font-weight:600", text: "Correlation between the two: " + (r < 0 ? "−" : "") + Math.abs(r).toFixed(2) + " (" + puntos.length + " players). " }), pregunta ? pregunta.nota + " " : null, "A correlation among the " + puntos.length + " players of one position in one tournament describes these matches; it is not a rule."]);
      E.tablaDeDatos(figura, ["Player", vx.nombre, vy.nombre, "Rating"], puntos.slice().sort((a, b) => b.x - a.x).map((p) => [p.j.nombre, vx.formato(p.x), vy.formato(p.y), f.n(p.j.nota)]));
      return { g: g, vx: vx, vy: vy, puntos: puntos };
    }

    let datos = preparar();
    const pintar = E.g.montar(figura.querySelector(".lienzo"), function (lienzo, ancho) {
      control = E.g.dispersion(lienzo, ancho, {
        etiqueta: datos.vy.nombre + " against " + datos.vx.nombre + ", " + datos.g.plural.toLowerCase(),
        puntos: datos.puntos,
        ejeX: { titulo: datos.vx.nombre, formato: marca },
        ejeY: { titulo: datos.vy.nombre, formato: marca },
        rotulos: ancho < 520 ? 5 : 9,
        aviso: (p) => E.avisoDeJugador(p.j, [[datos.vx.nombre, datos.vx.formato(p.x)], [datos.vy.nombre, datos.vy.formato(p.y)]]),
        alClic: abrir,
      });
    });
    const repintar = function () {
      datos = preparar();
      pintar();
    };
    sel.pregunta.addEventListener("change", function () {
      if (sel.pregunta.value === "") {
        estado.pregunta = null;
      } else {
        estado.pregunta = Number(sel.pregunta.value);
        const p = PREGUNTAS[estado.pregunta];
        estado.grupo = p.grupo;
        estado.x = p.x;
        estado.y = p.y;
      }
      repintar();
    });
    sel.grupo.addEventListener("change", function () {
      estado.pregunta = null;
      estado.grupo = sel.grupo.value;
      repintar();
    });
    sel.x.addEventListener("change", () => ((estado.pregunta = null), (estado.x = sel.x.value), repintar()));
    sel.y.addEventListener("change", () => ((estado.pregunta = null), (estado.y = sel.y.value), repintar()));
  }

  // --- donde estan los jugadores de cada seleccion dentro de su puesto --------------------------
  /** Hasta donde llego una seleccion: lo que ordena el grafico, no cuantos jugadores tiene arriba. */
  function ronda(equipo) {
    const fases = ["Group Stage", "Round of 16", "Quarter-finals", "Semi-finals", "Final"];
    const nombres = ["Group stage", "Round of 16", "Quarter-finals", "Semi-finals", "Runners-up", "Champions"];
    let llego = 0;
    D.partidos.forEach((p) => {
      if (p.local === equipo || p.visitante === equipo) llego = Math.max(llego, fases.indexOf(p.fase));
    });
    const final = D.partidos[D.partidos.length - 1];
    const campeon = final.goles[1] > final.goles[0] ? final.visitante : final.local;
    const orden = llego + (equipo === campeon ? 1 : 0);
    return { orden: orden, nombre: nombres[orden] };
  }

  function equipos() {
    const filas = D.equipos
      .map(function (e) {
        const suyos = D.jugadores.filter((j) => j.equipo === e.id);
        const arriba = suyos.filter((j) => j.tercio === true).length;
        const hasta = ronda(e.id);
        return { nombre: e.id, bandera: e.bandera, arriba: arriba, ronda: hasta, mediana: d3.median(suyos, (j) => j.percentil) || 0, sub: hasta.nombre + " · " + suyos.length + " ranked", puntos: suyos.map((j) => ({ x: j.percentil, lleno: j.tercio === true, j: j })) };
      })
      .filter((fila) => fila.puntos.length)
      .sort((a, b) => b.ronda.orden - a.ronda.orden || a.nombre.localeCompare(b.nombre));
    E.g.montar(lienzoDe("fig-equipos"), (lienzo, ancho) =>
      E.g.tiras(lienzo, ancho, {
        etiqueta: "Place of each team's ranked players inside their positions",
        filas: filas,
        dominio: [0, 100],
        eje: "Share of the players of his position that his rating beats, %",
        altoFila: ancho < 620 ? 56 : 42,
        anchoEtiqueta: 218,
        aviso: (p) => E.avisoDeJugador(p.j, [["Beats", f.n(p.j.percentil) + "% of his position"]]),
        alClic: abrir,
      })
    );
    E.tablaDeDatos(E.id("fig-equipos"), ["Team", "Reached", "Ranked players", "In a top third", "Median share beaten", "Best placed"], filas.map((fila) => {
      const mejor = fila.puntos.slice().sort((a, b) => b.x - a.x)[0].j;
      return [fila.nombre, fila.ronda.nombre, fila.puntos.length, fila.arriba, f.n(fila.mediana) + "%", mejor.nombre + " (" + f.lugar(mejor) + ")"];
    }));
  }

  // --- como se reparten las notas en cada puesto ------------------------------------------------
  function distribucion() {
    E.g.montar(lienzoDe("fig-distribucion"), (lienzo, ancho) =>
      E.g.paneles(lienzo, ancho, {
        paneles: D.grupos.map(function (g) {
          const ultimo = g.lista[g.lista.length - 1];
          return { nombre: g.plural, mediana: d3.median(g.lista, (j) => j.nota), valores: g.lista.map((j) => ({ v: j.nota, j: j })), sub: "best " + E.apellido(g.lista[0].nombre) + " " + f.nota(g.lista[0].nota) + " · lowest " + E.apellido(ultimo.nombre) + " " + f.nota(ultimo.nota) };
        }),
        aviso: (panel, tramo, dentro) => [h("b", { text: tramo + " to " + (tramo + 10) }), h("span", { class: "sub", text: panel.nombre }), h("dl", null, h("dt", { text: "Players" }), h("dd", { text: dentro.length })), h("span", { class: "sub", style: "display:block;margin-top:6px", text: dentro.slice().sort((a, b) => b.v - a.v).slice(0, 6).map((v) => v.j.nombre).join(", ") + (dentro.length > 6 ? "…" : "") })],
      })
    );
    const tramos = d3.range(0, 100, 10);
    E.tablaDeDatos(E.id("fig-distribucion"), ["Position"].concat(tramos.map((t) => t + "–" + (t + 10))), D.grupos.map((g) => [g.nombre].concat(tramos.map((t) => g.lista.filter((j) => j.nota >= t && (j.nota < t + 10 || (t === 90 && j.nota <= 100))).length))));
  }

  E.analisis = function () {
    tiras();
    barras();
    pesos();
    estabilidad();
    porteros();
    dispersion();
    equipos();
    distribucion();
  };
})();
