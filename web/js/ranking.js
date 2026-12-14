/* Seccion de rankings: por puesto (podio y tabla con filtros), por seleccion,
   infravalorados y los que no entran en el ranking. */
(function () {
  "use strict";

  const E = window.E24;
  const D = E.D;
  const f = E.f;
  const h = E.h;

  const TODOS = "";
  const estado = { vista: "puestos", grupo: "Mediapunta/Extremo", equipo: "", busca: "", tope: 20, orden: null, sentido: 1 };
  const ordenDeGrupo = new Map(D.grupos.map((g, i) => [g.id, i]));
  const sinAcentos = (t) => t.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

  /** Celda con foto, nombre (boton que abre la ficha) y seleccion. */
  function celdaJugador(j, conEquipo) {
    return h(
      "td",
      null,
      h(
        "div",
        { class: "jugador-celda" },
        E.foto(j.id, j.nombre),
        h("div", null, h("button", { type: "button", onclick: (e) => (e.stopPropagation(), E.abrirFicha(j.id)) }, h("b", { text: j.nombre })), conEquipo === false ? null : h("small", null, E.bandera(j.equipo), j.equipo))
      )
    );
  }
  function fila(j, celdas, clase) {
    return h("tr", { class: "pulsable " + (clase || ""), onclick: () => E.abrirFicha(j.id) }, celdas);
  }
  const num = (v, d, clase) => h("td", { class: "n " + (clase || ""), text: f.n(v, d) });

  // --- por puesto -----------------------------------------------------------------------------

  function columnas() {
    const g = estado.grupo ? E.grupo.get(estado.grupo) : null;
    const cols = [
      { clave: "puesto", nombre: "#", valor: (j) => j.puesto },
      { clave: "nombre", nombre: "Player", valor: (j) => sinAcentos(j.nombre), texto: true },
    ];
    if (!g) cols.push({ clave: "grupo", nombre: "Position", valor: (j) => ordenDeGrupo.get(j.grupo), texto: true });
    cols.push(
      { clave: "nota", nombre: "Rating", n: true, valor: (j) => j.nota, baja: true },
      { clave: "prob", nombre: "Top third · simulations", valor: (j) => (j.prob === null ? -1 : (j.tercio ? 1 : 0) + j.prob), baja: true },
      { clave: "juego", nombre: "Play", n: true, valor: (j) => j.juego, baja: true, pista: "Play rating: what he did per 90 minutes, 90% of the rating" },
      { clave: "participacion", nombre: "Part.", n: true, valor: (j) => j.participacion, baja: true, pista: "Participation: percentile of the matches he played, 10% of the rating" },
      { clave: "minutos", nombre: "Min", n: true, valor: (j) => j.minutos, baja: true }
    );
    if (g) g.dimensiones.forEach((d, i) => cols.push({ clave: "d" + i, nombre: d.nombre, n: true, valor: (j) => j.dims[i], baja: true, bloque: i, pista: "Rating in the block, weight " + f.pct(d.peso) }));
    if (g && g.id === "Portero") cols.push({ clave: "tiros", nombre: "Shots faced", n: true, valor: (j) => j.portero[0], baja: true }, { clave: "evitados", nombre: "Goals prevented", n: true, valor: (j) => j.portero[1], baja: true }, { clave: "azar", nombre: "By chance, either way", n: true, valor: (j) => j.portero[2], baja: true, pista: "How much the goals conceded on his shots vary by chance alone: goals prevented within about twice this are not told apart from zero" });
    return cols;
  }

  function filtrados() {
    const busca = sinAcentos(estado.busca.trim());
    return D.jugadores.filter((j) => (!estado.grupo || j.grupo === estado.grupo) && (!estado.equipo || j.equipo === estado.equipo) && (!busca || sinAcentos(j.nombre + " " + (j.completo || "")).includes(busca)) && (!estado.tope || j.puesto <= estado.tope));
  }

  function pintarTabla() {
    const tabla = E.id("tabla-ranking");
    const cols = columnas();
    const lista = filtrados();
    const col = cols.find((c) => c.clave === estado.orden);
    const porColumna = (a, b) => (col ? (col.valor(a) < col.valor(b) ? -1 : col.valor(a) > col.valor(b) ? 1 : 0) * estado.sentido : 0) || a.puesto - b.puesto;
    // Con todos los puestos a la vista se ordena siempre puesto a puesto y, dentro de cada
    // uno, por la columna elegida: no hay clasificacion general (D22).
    lista.sort((a, b) => ordenDeGrupo.get(a.grupo) - ordenDeGrupo.get(b.grupo) || porColumna(a, b));

    E.vaciar(tabla.tHead).appendChild(
      h(
        "tr",
        null,
        cols.map(function (c) {
          const activa = estado.orden === c.clave || (!estado.orden && c.clave === "puesto");
          return h(
            "th",
            { scope: "col", class: c.n ? "n" : "", "aria-sort": activa ? ((estado.orden ? estado.sentido : 1) > 0 ? "ascending" : "descending") : null, title: c.pista || null },
            h("button", {
              type: "button",
              text: c.nombre,
              onclick: function () {
                if (estado.orden === c.clave) estado.sentido *= -1;
                else {
                  estado.orden = c.clave;
                  estado.sentido = c.baja ? -1 : 1;
                }
                pintarTabla();
              },
            })
          );
        })
      )
    );
    const cuerpo = E.vaciar(tabla.tBodies[0]);
    let anterior = null;
    lista.forEach(function (j) {
      const g = E.grupo.get(j.grupo);
      if (!estado.grupo && j.grupo !== anterior) {
        anterior = j.grupo;
        cuerpo.appendChild(h("tr", { class: "grupo-fila" }, h("td", { colspan: cols.length, text: g.plural + " · " + lista.filter((x) => x.grupo === j.grupo).length + " of " + g.jugadores })));
      }
      const celdas = [h("td", { class: "puesto-celda", text: j.puesto }), celdaJugador(j)];
      if (!estado.grupo) celdas.push(h("td", { class: "tenue", title: g.nombre + ", " + f.lugar(j), text: g.corto }));
      celdas.push(
        h("td", { class: "n" }, h("span", { class: "nota-celda" }, h("b", { text: f.nota(j.nota) }), h("span", { class: "barra" }, h("i", { style: "width:" + j.nota + "%" })))),
        h("td", null, j.tercio === null ? h("span", { class: "tenue", style: "color:var(--tinta-3)", text: "no label" }) : [E.tercio(j), h("span", { class: "cifra", style: "margin-left:8px;color:var(--tinta-3);font-size:12.5px", text: f.pct(j.prob) })]),
        num(j.juego),
        num(j.participacion),
        num(j.minutos)
      );
      if (estado.grupo) {
        g.dimensiones.forEach((d, i) => celdas.push(h("td", { class: "n" }, h("span", { class: "mini" }, f.n(j.dims[i]), h("span", { class: "barra" }, h("i", { style: "width:" + j.dims[i] + "%" }))))));
        if (g.id === "Portero") celdas.push(num(j.portero[0]), h("td", { class: "n", text: (j.portero[1] > 0 ? "+" : "") + f.n(j.portero[1], 1) }), num(j.portero[2], 1));
      }
      cuerpo.appendChild(fila(j, celdas, j.tercio ? "arriba" : ""));
    });
    if (!lista.length) cuerpo.appendChild(h("tr", null, h("td", { colspan: cols.length, class: "tenue", style: "padding:22px 12px;color:var(--tinta-3)", text: "No ranked player matches. A player with fewer than 270 minutes is under \"Not ranked\"." })));
    const total = D.jugadores.filter((j) => !estado.grupo || j.grupo === estado.grupo).length;
    E.id("tabla-cuenta").textContent = "Showing " + lista.length + " of " + total + (estado.grupo ? " ranked " + E.grupo.get(estado.grupo).plural.toLowerCase() : " ranked players, position by position") + ".";
  }

  function podio() {
    const caja = E.vaciar(E.id("podio-caja"));
    const nota = E.id("margen-nota");
    E.vaciar(nota);
    if (!estado.grupo) {
      E.poner(nota, [h("strong", { text: "Ratings are comparable inside a position, not between positions. " }), "In this view players are always listed position by position, each with his place in his own ranking; sorting by a column reorders each position, never all of them together. Choose a position to see its first three and its block ratings."]);
      return;
    }
    const g = E.grupo.get(estado.grupo);
    const piezas = g.lista.slice(0, 3).map(function (j, i) {
      const mejor = g.dimensiones.map((d, k) => ({ nombre: d.nombre, v: j.dims[k] })).sort((a, b) => b.v - a.v)[0];
      const tercera = g.id === "Portero" ? ["Goals prevented", (j.portero[1] > 0 ? "+" : "") + f.n(j.portero[1], 1)] : ["Simulations in top third", f.pct(j.prob)];
      return h(
        "button",
        { class: "podio-pieza" + (i === 0 ? " primero" : ""), type: "button", onclick: () => E.abrirFicha(j.id), "aria-label": f.ordinal(j.puesto) + ": " + j.nombre + ", " + j.equipo + ", rating " + f.nota(j.nota) },
        h("span", { class: "orden", text: j.puesto }),
        E.foto(j.id, j.nombre, { pronto: true }),
        h(
          "div",
          { class: "podio-texto" },
          h("span", { class: "nombre", text: j.nombre }),
          h("span", { class: "linea" }, E.equipo(j.equipo), h("span", { text: j.subrol }), h("span", { text: f.n(j.minutos) + " min" })),
          h("span", { class: "linea", text: "Strongest block: " + mejor.nombre.toLowerCase() + " (" + f.nota(mejor.v) + ")" }),
          h("div", { class: "podio-cifras" }, h("span", { class: "nota", text: f.nota(j.nota) }), h("dl", null, h("dt", { text: "Play" }), h("dd", { text: f.n(j.juego) }), h("dt", { text: "Part." }), h("dd", { text: f.n(j.participacion) }), h("dt", { text: tercera[0] }), h("dd", { text: tercera[1] })))
        )
      );
    });
    caja.appendChild(h("div", { class: "podio" }, piezas));
    const partes = [h("strong", { text: "How firm is this order? " }), "A rating rests on " + D.cifras.web_partidos_min + " to " + D.cifras.web_partidos_max + " matches, so the order was tested with " + D.cifras.web_replicas + " simulations. " + E.simulacion + " " + E.margenEnPalabras(g) + " Two players closer than that cannot be told apart. The first stays first in " + f.pct(g.primero) + " of the simulations."];
    if (g.id === "Lateral") partes.push(" The first two are " + D.cifras.laterales_diferencia + " apart: a tie. Which comes first depends on a rule, not on how they played.");
    if (g.id === "Portero") partes.push(" The order of the goalkeepers cannot be told apart from chance: it describes who did better in these matches, not who is the better goalkeeper.");
    E.poner(nota, partes);
  }

  function pintarPuestos() {
    document.querySelectorAll("#puestos button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.grupo === estado.grupo ? "true" : "false"));
    document.querySelectorAll("#tope button").forEach((b) => b.setAttribute("aria-pressed", Number(b.dataset.tope) === estado.tope ? "true" : "false"));
    podio();
    pintarTabla();
  }

  // --- por seleccion --------------------------------------------------------------------------

  function campeon() {
    const final = D.partidos[D.partidos.length - 1];
    return final.goles[1] > final.goles[0] ? final.visitante : final.local;
  }

  function pintarEquipo(equipo) {
    document.querySelectorAll("#equipos-rejilla button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.equipo === equipo ? "true" : "false"));
    const suyos = D.jugadores.filter((j) => j.equipo === equipo).sort((a, b) => b.percentil - a.percentil);
    const arriba = suyos.filter((j) => j.tercio).length;
    const caja = E.vaciar(E.id("equipo-detalle"));
    caja.appendChild(h("h3", { class: "titular", style: "display:flex;align-items:center;gap:12px" }, E.bandera(equipo), equipo));
    caja.appendChild(h("p", { class: "nota-pie", style: "margin:8px 0 14px", text: suyos.length + " ranked player" + (suyos.length === 1 ? "" : "s") + "; " + arriba + " in the top third of " + (arriba === 1 ? "his" : "their") + " position. Ordered by the share of the players of his position each one's rating beats. It orders the list; it does not make positions comparable." }));
    caja.appendChild(
      h(
        "div",
        { class: "tabla-caja" },
        h(
          "table",
          { class: "tabla" },
          h("thead", null, h("tr", null, ["Player", "Position", "Place", "Beats", "Rating", "Top third · simulations", "Play", "Min"].map((t, i) => h("th", { scope: "col", class: i > 2 && i !== 5 ? "n" : "", text: t })))),
          h(
            "tbody",
            null,
            suyos.map((j) =>
              fila(
                j,
                [
                  celdaJugador(j, false),
                  h("td", { class: "tenue", text: E.grupo.get(j.grupo).nombre }),
                  h("td", { text: f.lugar(j) }),
                  h("td", { class: "n" }, h("span", { class: "mini" }, f.n(j.percentil) + "%", h("span", { class: "barra" }, h("i", { style: "width:" + j.percentil + "%" })))),
                  num(j.nota),
                  h("td", null, j.tercio === null ? h("span", { style: "color:var(--tinta-3)", text: "no label" }) : [E.tercio(j), h("span", { class: "cifra", style: "margin-left:8px;color:var(--tinta-3);font-size:12.5px", text: f.pct(j.prob) })]),
                  num(j.juego),
                  num(j.minutos),
                ],
                j.tercio ? "arriba" : ""
              )
            )
          )
        )
      )
    );
  }

  function equipos() {
    const rejilla = E.id("equipos-rejilla");
    D.equipos.forEach((e) => rejilla.appendChild(h("button", { type: "button", "data-equipo": e.id, "aria-pressed": "false", onclick: () => pintarEquipo(e.id) }, E.bandera(e.id), e.id, h("span", { class: "cuenta", text: e.jugadores }))));
    pintarEquipo(campeon());
  }

  // --- infravalorados -------------------------------------------------------------------------

  function fichaDeValor(j, aparte) {
    return h(
      "button",
      { class: "ficha-valor" + (aparte ? " aparte" : ""), type: "button", onclick: () => E.abrirFicha(j.id) },
      E.foto(j.id, j.nombre),
      h(
        "div",
        null,
        h("span", { class: "nombre", text: j.nombre }),
        h("span", { class: "equipo" }, E.bandera(j.equipo), j.equipo + " · " + j.club),
        h(
          "dl",
          null,
          h("dt", { text: E.grupo.get(j.grupo).nombre }),
          h("dd", { text: f.lugar(j) }),
          h("dt", { text: "Value before" }),
          h("dd", { text: f.euros(j.valores[0]) }),
          h("dt", { text: "Expected" }),
          h("dd", { text: f.euros(j.esperado) }),
          h("dt", { text: "Times expected: leagues apart · grouped" }),
          h("dd", { text: f.n(j.veces, 2) + " · " + f.n(j.veces_agr, 2) }),
          h("dt", { text: "Simulations in the top third" }),
          h("dd", { text: f.pct(j.prob) }),
          h("dt", { text: "Value in June 2026" }),
          h("dd", { text: f.euros(j.valores[5]) })
        )
      )
    );
  }

  let valorMontado = false;
  function infravalorados() {
    const lista = D.jugadores.filter((j) => j.situacion === "undervalued").sort((a, b) => a.veces - b.veces);
    const dependen = D.jugadores.filter((j) => j.situacion === "depends");
    lista.forEach((j) => E.id("infravalorados-caja").appendChild(fichaDeValor(j)));
    dependen.forEach((j) => E.id("dependen-caja").appendChild(fichaDeValor(j, true)));
    const periodo = { previo: "Before the tournament", dic_2024: "December 2024", jun_2025: "June 2025", dic_2025: "December 2025", jun_2026: "June 2026" };
    const tabla = E.id("tabla-seguimiento");
    tabla.tHead.appendChild(h("tr", null, ["From", "To", "The " + lista.length + " undervalued", "The others just as cheap"].map((t, i) => h("th", { scope: "col", class: i > 1 ? "n" : "", text: t }))));
    D.seguimiento.forEach((s) => tabla.tBodies[0].appendChild(h("tr", null, h("td", { style: "white-space:nowrap", text: periodo[s.desde] }), h("td", { style: "white-space:nowrap", text: periodo[s.hasta] }), h("td", { class: "n", text: "× " + f.n(s.mediana_lista, 2) }), h("td", { class: "n", text: "× " + f.n(s.mediana_resto, 2) + "  (" + s.resto + ")" }))));
    E.id("fig-valor-leyenda").appendChild(h("span", null, h("i", { class: "clave-punto" }), "Undervalued"));
    E.id("fig-valor-leyenda").appendChild(h("span", null, h("i", { class: "clave-punto gris" }), "The other candidates"));
    E.id("fig-valor-leyenda").appendChild(h("span", null, h("i", { class: "clave-discontinua" }), "Two thirds of the expected value"));
  }

  function graficoDeValor() {
    if (valorMontado) return;
    valorMontado = true;
    const figura = E.id("fig-valor");
    const candidatos = D.jugadores.filter((j) => ["undervalued", "depends", "cheap", "normal"].includes(j.situacion));
    const millones = (v) => (v >= 1 ? v.toFixed(0) : v.toFixed(1));
    const pintar = E.g.montar(figura.querySelector(".lienzo"), (lienzo, ancho) =>
      E.g.dispersion(lienzo, ancho, {
        etiqueta: "Value before the tournament against expected value, " + candidatos.length + " players",
        puntos: candidatos.map((j) => ({ x: j.esperado / 1e6, y: j.valores[0] / 1e6, lleno: j.situacion === "undervalued", rotulo: j.situacion === "undervalued" || j.situacion === "depends" ? j.nombre.split(" ").slice(-1)[0] : null, peso: j.situacion === "undervalued" ? 2 : 1, j: j })),
        ejeX: { titulo: "Expected value, € million", log: true, formato: millones },
        ejeY: { titulo: "Value before the tournament, € million", log: true, formato: millones },
        referencia: { fn: (x) => (2 / 3) * x },
        altoMaximo: 440,
        aviso: (p) => E.avisoDeJugador(p.j, [["Value before", f.euros(p.j.valores[0])], ["Expected", f.euros(p.j.esperado)], ["Times expected", f.n(p.j.veces, 2) + " · " + f.n(p.j.veces_agr, 2)]]),
        alClic: (p) => E.abrirFicha(p.j.id),
      })
    );
    pintar();
    E.tablaDeDatos(
      figura,
      ["Player", "Position", "Value before", "Expected", "Times expected, leagues apart", "Grouped", "Situation"],
      candidatos.sort((a, b) => a.veces - b.veces).map((j) => [j.nombre, E.grupo.get(j.grupo).corto, f.euros(j.valores[0]), f.euros(j.esperado), f.n(j.veces, 2), f.n(j.veces_agr, 2), D.situaciones[j.situacion]])
    );
  }

  // --- los que no entran ----------------------------------------------------------------------

  const fuera = { busca: "", equipo: "" };
  function pintarFuera() {
    const tabla = E.id("tabla-fuera");
    if (!tabla.tHead.rows.length) tabla.tHead.appendChild(h("tr", null, ["Player", "National team", "Position", "Min", "Min in position", "Why he is not ranked"].map((t, i) => h("th", { scope: "col", class: i === 3 || i === 4 ? "n" : "", text: t }))));
    const busca = sinAcentos(fuera.busca.trim());
    const todos = D.sin_ranking.jugadores;
    const lista = todos.filter((r) => (!fuera.equipo || r[2] === fuera.equipo) && (!busca || sinAcentos(r[1]).includes(busca)));
    const filtrando = Boolean(busca || fuera.equipo);
    const visibles = filtrando ? lista : lista.slice().sort((a, b) => b[4] - a[4]).slice(0, 30);
    const cuerpo = E.vaciar(tabla.tBodies[0]);
    visibles.forEach((r) => cuerpo.appendChild(h("tr", null, h("td", null, h("b", { style: "font-weight:650;color:var(--tiza)", text: r[1] })), h("td", null, E.equipo(r[2])), h("td", { class: "tenue", text: E.grupo.get(r[3]).nombre }), num(r[4]), num(r[5]), h("td", { class: "tenue", text: D.sin_ranking.motivos[r[6]] }))));
    E.id("fuera-cuenta").textContent = filtrando ? lista.length + " of " + todos.length + " players." : "The 30 with most minutes of " + todos.length + ". Search or choose a team to see the rest.";
  }

  // --- vistas ---------------------------------------------------------------------------------

  function cambiarVista(vista) {
    estado.vista = vista;
    document.querySelectorAll("#vistas button").forEach((b) => b.setAttribute("aria-selected", b.dataset.vista === vista ? "true" : "false"));
    document.querySelectorAll("#rankings .vista").forEach((v) => (v.hidden = v.id !== "vista-" + vista));
    if (vista === "infravalorados") graficoDeValor();
  }

  E.ranking = function () {
    const puestos = E.id("puestos");
    puestos.appendChild(h("button", { type: "button", "data-grupo": TODOS, "aria-pressed": "false", text: "All positions" }, h("span", { class: "cuenta", text: D.jugadores.length })));
    D.grupos.forEach((g) => puestos.appendChild(h("button", { type: "button", "data-grupo": g.id, "aria-pressed": "false", text: g.plural }, h("span", { class: "cuenta", text: g.jugadores }))));
    puestos.addEventListener("click", function (e) {
      const boton = e.target.closest("button");
      if (!boton) return;
      estado.grupo = boton.dataset.grupo;
      estado.orden = null;
      pintarPuestos();
    });
    const equiposDelRanking = D.equipos.filter((e) => e.jugadores).map((e) => [e.id, e.id + " (" + e.jugadores + ")"]);
    E.opciones(E.id("equipo"), [["", "All teams"]].concat(equiposDelRanking), "");
    E.opciones(E.id("equipo-fuera"), [["", "All teams"]].concat(D.equipos.map((e) => [e.id, e.id])), "");
    E.id("equipo").addEventListener("change", function (e) {
      estado.equipo = e.target.value;
      if (estado.equipo) estado.tope = 0;
      pintarPuestos();
    });
    E.id("buscar").addEventListener("input", function (e) {
      estado.busca = e.target.value;
      if (estado.busca) estado.tope = 0;
      pintarPuestos();
    });
    E.id("tope").addEventListener("click", function (e) {
      const boton = e.target.closest("button");
      if (!boton) return;
      estado.tope = Number(boton.dataset.tope);
      pintarPuestos();
    });
    E.id("vistas").addEventListener("click", function (e) {
      const boton = e.target.closest("button");
      if (boton) cambiarVista(boton.dataset.vista);
    });
    E.id("buscar-fuera").addEventListener("input", (e) => ((fuera.busca = e.target.value), pintarFuera()));
    E.id("equipo-fuera").addEventListener("change", (e) => ((fuera.equipo = e.target.value), pintarFuera()));
    pintarPuestos();
    equipos();
    infravalorados();
    pintarFuera();
  };

  /** Lleva la seccion a un puesto (lo usan los graficos). */
  E.irAPuesto = function (grupo) {
    cambiarVista("puestos");
    estado.grupo = grupo;
    estado.orden = null;
    pintarPuestos();
  };
})();
