/* El once del ranking sobre el campo, con cambio de formacion, y el contraste con los seis
   onces publicados del torneo. Quien ocupa cada hueco viene calculado en los datos
   (`euro2024/web.py`, `once_del_ranking`); aqui solo se pinta. */
(function () {
  "use strict";

  const E = window.E24;
  const D = E.D;
  const f = E.f;
  const h = E.h;

  let formacion = D.once[0].id;
  const piezas = new Map(); // jugador -> su pieza sobre el campo

  /** Nombre corto para el campo: sin el nombre de pila. */
  E.apellido = function (nombre) {
    const palabras = nombre.split(" ");
    return palabras.length > 1 ? palabras.slice(1).join(" ") : nombre;
  };

  function avisoDelHueco(hueco, j) {
    const siguientes = hueco.jugadores.slice(1).map((id) => E.jugador.get(id));
    return E.avisoDeJugador(j, [
      ["Slot", hueco.nombre],
      hueco.a_mano ? ["Set by hand", hueco.a_mano.charAt(0).toUpperCase() + hueco.a_mano.slice(1)] : null,
      ["His role in the tournament", j.subrol],
      ["Minutes", f.n(j.minutos)],
      j.tercio === null ? ["Top third", "no label"] : ["Simulations in top third", f.pct(j.prob)],
      ["Published teams", j.onces.length + " of " + D.onces.listas.length],
      ["Next in line", siguientes.map((s) => E.apellido(s.nombre) + " " + f.n(s.nota, 1)).join(", ") || f.vacio],
    ].filter(Boolean));
  }

  function pintar() {
    const F = D.once.find((x) => x.id === formacion);
    document.querySelectorAll("#formaciones button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.formacion === formacion ? "true" : "false"));
    const caja = E.id("piezas");
    const presentes = new Set();
    F.huecos.forEach(function (hueco) {
      const j = E.jugador.get(hueco.jugadores[0]);
      presentes.add(j.id);
      let pieza = piezas.get(j.id);
      if (!pieza) {
        pieza = h("button", { class: "pieza entra", type: "button", onclick: () => E.abrirFicha(j.id) }, E.bandera(j.equipo), h("span", { class: "nota", text: f.nota(j.nota) }), E.foto(j.id, j.nombre, { pronto: true }), h("span", { class: "nombre", text: E.apellido(j.nombre) }));
        E.aviso.en(pieza, () => avisoDelHueco(pieza.hueco, j));
        piezas.set(j.id, pieza);
        caja.appendChild(pieza);
      }
      pieza.hueco = hueco;
      pieza.setAttribute("aria-label", hueco.nombre + ": " + j.nombre + ", " + j.equipo + ", rating " + f.nota(j.nota));
      pieza.style.left = hueco.x + "%";
      pieza.style.top = 3 + (100 - hueco.y) * 0.94 + "%";
    });
    piezas.forEach(function (pieza, id) {
      if (presentes.has(id)) return;
      pieza.remove();
      piezas.delete(id);
    });

    // hueco a hueco, con los siguientes
    const lista = E.vaciar(E.id("once-lista"));
    F.huecos.forEach(function (hueco) {
      const j = E.jugador.get(hueco.jugadores[0]);
      const siguientes = hueco.jugadores.slice(1).map((id) => E.jugador.get(id));
      lista.appendChild(
        h(
          "li",
          null,
          h("span", { class: "hueco", title: hueco.nombre, text: hueco.id }),
          h("span", null, h("button", { type: "button", onclick: () => E.abrirFicha(j.id), text: j.nombre }), h("span", { class: "sigue", style: "display:block", text: hueco.nombre + (hueco.a_mano ? " · set by hand" : "") + " · played as " + j.subrol.toLowerCase() + " · " + hueco.candidatos + " candidates" })),
          h("span", { class: "sigue", text: siguientes.length ? "then " + siguientes.map((s) => E.apellido(s.nombre) + " " + f.n(s.nota, 1)).join(", ") : "" }),
          h("span", { class: "nota", text: f.n(j.nota, 1) })
        )
      );
    });

    // quien se queda fuera con mejor nota que uno que entra, por haber jugado en otro hueco
    const dentro = F.huecos.map((x) => E.jugador.get(x.jugadores[0]));
    const fuera = [];
    D.grupos.forEach(function (g) {
      const suyos = dentro.filter((j) => j.grupo === g.id);
      if (!suyos.length) return;
      const corte = Math.min.apply(null, suyos.map((j) => j.nota));
      g.lista.forEach((j) => j.nota > corte && !suyos.includes(j) && fuera.push(j));
    });
    const nota = E.vaciar(E.id("once-fuera"));
    if (fuera.length) {
      const nombrados = fuera.slice(0, 5).map((j) => j.nombre + " (" + f.ordinal(j.puesto) + " " + E.grupo.get(j.grupo).nombre.toLowerCase() + ")");
      E.poner(nota, [h("strong", { text: "Left out by the rule. " }), "They rate above a player of their position who is in this XI, but played on the same side as a better one: " + nombrados.join(", ") + (fuera.length > 5 ? " and " + (fuera.length - 5) + " more" : "") + "."]);
    } else {
      E.poner(nota, [h("strong", { text: "Nobody is left out by the rule " }), "in this formation: every slot goes to the best of its position group."]);
    }
    pintarMatriz(new Set(dentro.map((j) => j.id)));
  }

  function pintarMatriz(delOnce) {
    const tabla = E.id("tabla-onces");
    const listas = D.onces.listas;
    E.vaciar(tabla.tHead).appendChild(
      h("tr", null, h("th", { scope: "col", text: "Player" }), h("th", { scope: "col", text: "Place" }), listas.map((l) => h("th", { class: "c", scope: "col" }, h("a", { href: l.fuente, target: "_blank", rel: "noopener", title: "Source of the " + l.id + " team", text: l.id }))), h("th", { class: "c", scope: "col" }, h("span", { text: "This XI" })))
    );
    const cuerpo = E.vaciar(tabla.tBodies[0]);
    D.onces.jugadores.forEach(function (o) {
      const j = E.jugador.get(o.id);
      if (!j) return;
      cuerpo.appendChild(
        h(
          "tr",
          { class: "pulsable" + (j.tercio ? " arriba" : ""), onclick: () => E.abrirFicha(j.id) },
          h("td", null, h("button", { type: "button", style: "all:unset;cursor:pointer;font-weight:650;color:var(--tiza)", onclick: (e) => (e.stopPropagation(), E.abrirFicha(j.id)), text: j.nombre })),
          h("td", null, h("span", { class: "tercio" + (j.tercio ? "" : " no"), style: j.tercio === null ? "color:var(--tinta-3)" : "", text: f.lugar(j) + " · " + E.grupo.get(j.grupo).corto })),
          listas.map((l) => h("td", { class: "c" }, h("span", { class: o.listas.includes(l.id) ? "punto" : "vacio", title: o.listas.includes(l.id) ? "Named by " + l.id : "" }), o.listas.includes(l.id) ? h("span", { class: "oculto", text: "yes" }) : null)),
          h("td", { class: "c" }, delOnce.has(j.id) ? [h("span", { class: "punto", style: "background:var(--cesped)" }), h("span", { class: "oculto", text: "yes" })] : h("span", { class: "vacio" }))
        )
      );
    });
  }

  function graficoDeLosOnces() {
    const figura = E.id("fig-onces");
    const todos = D.onces.resumen[D.onces.resumen.length - 1];
    E.g.montar(figura.querySelector(".lienzo"), (lienzo, ancho) =>
      E.g.barras(lienzo, ancho, {
        etiqueta: "How many of the outfield players of the published teams are in a top third under each ordering",
        filas: [
          { nombre: "This rating", barras: [{ v: todos.tercio, acento: true }] },
          { nombre: "Minutes played alone", barras: [{ v: todos.por_minutos }] },
          { nombre: "Matches played alone", barras: [{ v: todos.por_partidos }] },
          { nombre: "Play rating alone", barras: [{ v: todos.por_juego }] },
          { nombre: "Picking at random", barras: [{ v: todos.al_azar }] },
        ],
        dominio: [0, todos.de_campo],
        grosor: 14,
        anchoEtiqueta: 178,
        formato: (v) => (Number.isInteger(v) ? String(v) : v.toFixed(1)) + " of " + todos.de_campo,
        formatoEje: (v) => v,
      })
    );
    E.tablaDeDatos(
      figura,
      ["Team", "Outfield players", "Top third, this rating", "By minutes", "By matches", "By play", "At random", "In the first three"],
      D.onces.resumen.map((r) => [r.once, r.de_campo, r.tercio, r.por_minutos, r.por_partidos, r.por_juego, r.al_azar.toFixed(1), r.tres_primeros])
    );
  }

  E.once = function () {
    // solo hay pestanas si los datos traen mas de una formacion (hoy, una: web.CANDIDATOS_MINIMOS)
    const pestanas = E.id("formaciones");
    if (D.once.length > 1) {
      pestanas.className = "pestanas";
      pestanas.setAttribute("aria-label", "Formation");
      D.once.forEach((F) => pestanas.appendChild(h("button", { type: "button", "data-formacion": F.id, "aria-pressed": "false", text: F.id, onclick: () => ((formacion = F.id), pintar()) })));
    } else {
      pestanas.appendChild(h("p", { class: "antetitulo", text: "Formation " + D.once[0].id }));
    }
    pintar();
    graficoDeLosOnces();
  };
})();
