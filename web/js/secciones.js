/* Portada, resumen, metodo, conclusiones y creditos: lo que no es ranking, once ni graficos
   de analisis. */
(function () {
  "use strict";

  const E = window.E24;
  const D = E.D;
  const f = E.f;
  const h = E.h;
  const d3 = window.d3;

  /** Una pieza con el primero de un puesto: foto, puesto, nombre y nota. */
  function lider(j, rotulo) {
    return h(
      "button",
      { class: "lider", type: "button", onclick: () => E.abrirFicha(j.id), "aria-label": j.nombre + ", " + rotulo + ", rating " + f.nota(j.nota) },
      E.foto(j.id, j.nombre, { pronto: true }),
      h("div", null, h("span", { class: "puesto", text: rotulo }), h("span", { class: "nombre", text: j.nombre }), h("span", { class: "dato" }, h("span", { class: "nota", text: f.nota(j.nota) }), h("span", { class: "de" }, E.bandera(j.equipo))))
    );
  }

  function lideres() {
    const caja = E.id("lideres");
    D.grupos.forEach((g) => caja.appendChild(lider(g.lista[0], g.nombre)));
    const otra = E.id("conclusiones-primeros");
    otra.appendChild(h("h3", { class: "titulillo", style: "margin-bottom:14px", text: "The first three of each position" }));
    otra.appendChild(
      h(
        "div",
        { class: "tabla-caja" },
        h(
          "table",
          { class: "tabla" },
          h("thead", null, h("tr", null, ["Position", "1", "2", "3", "Margin of a rating, points either way", "The first stays first"].map((t, i) => h("th", { class: i > 3 ? "n" : "", scope: "col", text: t })))),
          h(
            "tbody",
            null,
            D.grupos.map((g) =>
              h(
                "tr",
                null,
                h("td", null, h("b", { style: "font-weight:650;color:var(--tiza)", text: g.nombre }), h("small", { style: "display:block;color:var(--tinta-3)", text: g.jugadores + " ranked" })),
                g.lista.slice(0, 3).map((j) => h("td", null, h("div", { class: "jugador-celda", style: "min-width:170px" }, E.foto(j.id, j.nombre), h("div", null, h("button", { type: "button", onclick: () => E.abrirFicha(j.id) }, h("b", { text: j.nombre })), h("small", null, E.bandera(j.equipo), "rating " + f.nota(j.nota)))))),
                h("td", { class: "n", text: Math.round(g.margen_nota) }),
                h("td", { class: "n", text: f.pct(g.primero) })
              )
            )
          )
        )
      )
    );
  }

  // --- flujo del programa ---------------------------------------------------------------------

  function flujo() {
    const pasos = Array.from(document.querySelectorAll("#flujo-pasos li")).map((li) => ({
      id: li.dataset.id,
      nombre: li.dataset.nombre,
      x: Number(li.dataset.x),
      y: Number(li.dataset.y),
      de: li.dataset.de ? li.dataset.de.split(",") : [],
      texto: li,
    }));
    const porId = new Map(pasos.map((p) => [p.id, p]));
    const W = 172;
    const H = 58;
    const svg = d3.select("#flujo-svg");
    const caja = E.id("flujo");
    const detalle = E.id("flujo-detalle");
    const aristas = [];
    pasos.forEach((p) => p.de.forEach((origen) => aristas.push({ de: porId.get(origen), a: p })));
    const lineas = svg
      .append("g")
      .selectAll("path")
      .data(aristas)
      .join("path")
      .attr("class", "flujo-arista")
      .attr("d", function (d) {
        const x1 = d.de.x + W / 2;
        const x2 = d.a.x - W / 2;
        if (x2 > x1) {
          const xm = (x1 + x2) / 2;
          return "M" + x1 + "," + d.de.y + "C" + xm + "," + d.de.y + " " + xm + "," + d.a.y + " " + x2 + "," + d.a.y;
        }
        // misma columna: de abajo arriba
        const haciaArriba = d.a.y < d.de.y;
        return "M" + d.de.x + "," + (d.de.y + (haciaArriba ? -H / 2 : H / 2)) + "V" + (d.a.y + (haciaArriba ? H / 2 : -H / 2));
      });
    const nodos = svg
      .append("g")
      .selectAll("g")
      .data(pasos)
      .join("g")
      .attr("class", "flujo-nodo")
      .attr("tabindex", 0)
      .attr("role", "button")
      .attr("aria-label", (d) => "Step " + d.id + ": " + d.nombre)
      .attr("transform", (d) => "translate(" + (d.x - W / 2) + "," + (d.y - H / 2) + ")");
    nodos.append("rect").attr("width", W).attr("height", H);
    nodos.append("text").attr("class", "clave").attr("x", 13).attr("y", 23).text((d, i) => String(i + 1).padStart(2, "0") + "  " + d.id);
    nodos.append("text").attr("class", "nombre").attr("x", 13).attr("y", 44).text((d) => d.nombre);

    function elegir(paso) {
      const antes = new Set(paso.de);
      const despues = new Set(pasos.filter((p) => p.de.includes(paso.id)).map((p) => p.id));
      caja.classList.add("con-eleccion");
      nodos.classed("elegido", (d) => d.id === paso.id).classed("vecino", (d) => antes.has(d.id) || despues.has(d.id)).attr("aria-pressed", (d) => (d.id === paso.id ? "true" : "false"));
      lineas.classed("activa", (d) => d.a.id === paso.id || d.de.id === paso.id);
      E.vaciar(detalle);
      const texto = h("p");
      paso.texto.childNodes.forEach((n) => texto.appendChild(n.cloneNode(true)));
      E.poner(detalle, [
        h("h4", null, paso.nombre, h("code", { text: "python main.py --paso " + paso.id })),
        texto,
        h("p", { class: "depende", text: (paso.de.length ? "Needs: " + paso.de.join(", ") : "Needs nothing before it") + (despues.size ? "  ·  Feeds: " + Array.from(despues).join(", ") : "") }),
      ]);
    }
    nodos.on("click", (e, d) => elegir(d)).on("keydown", function (e, d) {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        elegir(d);
      }
    });
    elegir(porId.get("indice"));
  }

  // --- ejemplo de la cuenta de una nota y plantillas ------------------------------------------

  function ejemplo() {
    const select = E.id("ejemplo-jugador");
    const primeros = D.grupos.map((g) => g.lista[0]);
    const inicial = E.grupo.get("Mediapunta/Extremo").lista[0];
    E.opciones(select, primeros.map((j) => [j.id, j.nombre + " · " + E.grupo.get(j.grupo).nombre]), inicial.id);
    const pintar = function () {
      const j = E.jugador.get(Number(select.value));
      const caja = E.vaciar(E.id("ejemplo"));
      caja.appendChild(E.cuentaDeLaNota(j));
    };
    select.addEventListener("change", pintar);
    pintar();
  }

  function plantillas() {
    const pestanas = E.id("plantilla-pestanas");
    const caja = E.id("plantilla");
    let elegido = "Mediapunta/Extremo";
    const pintar = function () {
      const g = E.grupo.get(elegido);
      pestanas.querySelectorAll("button").forEach((b) => b.setAttribute("aria-selected", b.dataset.grupo === elegido ? "true" : "false"));
      E.vaciar(caja);
      g.dimensiones.forEach(function (d) {
        const real = Math.max(0, d.efectiva);
        caja.appendChild(
          h(
            "div",
            { class: "plantilla-bloque" },
            h("div", null, h("h4", { text: d.nombre }), h("ul", null, d.metricas.map((m) => h("li", null, m.nombre, m.mas ? null : h("small", { text: "less is better" }), m.minimo ? h("small", { text: "min. " + m.minimo + " attempts" }) : null)))),
            h(
              "div",
              { class: "plantilla-pesos" },
              h("div", null, h("span", { text: "Declared" }), h("b", { text: f.pct(d.peso) }), h("span", { class: "pista" }, h("i", { style: "width:" + d.peso * 100 + "%" }))),
              h("div", { class: "real" }, h("span", { text: "Explains" }), h("b", { text: d.efectiva < 0.005 ? "nothing" : f.pct(d.efectiva) }), h("span", { class: "pista" }, h("i", { style: "width:" + Math.min(100, real * 100) + "%" })))
            )
          )
        );
      });
      caja.appendChild(h("p", { class: "nota-pie", style: "margin-top:12px", text: "\"Declared\" is the weight of the block. \"Explains\" is the share of the differences in play rating between the " + g.jugadores + " ranked " + g.plural.toLowerCase() + " that the block accounts for; it also depends on how the blocks relate to each other." }));
    };
    D.grupos.forEach((g) =>
      pestanas.appendChild(
        h("button", { type: "button", role: "tab", "data-grupo": g.id, "aria-selected": "false", text: g.plural, onclick: () => ((elegido = g.id), pintar()) })
      )
    );
    pintar();
  }

  // --- las dos herramientas de medida ---------------------------------------------------------

  function herramientas() {
    const con = function (n, d) {
      const texto = Math.abs(n).toFixed(d);
      return (Number(texto) === 0 ? "" : n > 0 ? "+" : "−") + texto;
    };
    const posesion = E.id("fig-posesion");
    const filas = D.ajuste.filter((a) => a.grupo === "Todos" && !a.propia);
    E.g.montar(posesion.querySelector(".lienzo"), (lienzo, ancho) =>
      E.g.mancuerna(lienzo, ancho, {
        etiqueta: "Correlation of each defensive action with the team's possession, before and after the adjustment",
        grupos: [{ nombre: "", filas: filas.map((a) => ({ nombre: a.accion + (a.exponente ? "" : " (not adjusted)"), a: a.antes, b: a.despues })) }],
        dominio: [Math.min(-0.3, d3.min(filas, (a) => a.antes) - 0.03), 0.12],
        cero: true,
        eje: "Correlation with his team's possession",
        nombreA: "Before",
        nombreB: "After",
        formato: (v) => con(v, 2),
        formatoEje: (v) => con(v, 1),
        marcas: 4,
      })
    );
    posesion.insertBefore(h("div", { class: "leyenda" }, h("span", null, h("i", { class: "clave-punto hueco" }), "Before the adjustment"), h("span", null, h("i", { class: "clave-punto" }), "After")), posesion.querySelector(".lienzo"));
    E.tablaDeDatos(
      posesion,
      ["Action", "Exponent used", "Exponent the data show", "Before", "After"],
      filas.map((a) => [a.accion, a.exponente.toFixed(1), a.estimado.toFixed(2), con(a.antes, 3), con(a.despues, 3)])
    );

    const modelo = E.id("fig-modelo");
    const toda = D.modelo[0];
    E.g.montar(modelo.querySelector(".lienzo"), (lienzo, ancho) =>
      E.g.barras(lienzo, ancho, {
        etiqueta: "Log loss of three ways of valuing a shot on target",
        filas: [
          { nombre: "Post-shot model", sub: "this project", barras: [{ v: toda.modelo, acento: true }] },
          { nombre: "Pre-shot xG", sub: "recalibrated", barras: [{ v: toda.recalibrado }] },
          { nombre: "Pre-shot xG", sub: "as it comes", barras: [{ v: toda.previo }] },
        ],
        dominio: [0, 0.7],
        grosor: 14,
        anchoEtiqueta: 200,
        formato: (v) => v.toFixed(3),
        formatoEje: (v) => v.toFixed(1),
      })
    );
    E.tablaDeDatos(
      modelo,
      ["Competition", "Shots on target", "Goals", "Expected by the model", "Model", "xG recalibrated", "xG as it comes"],
      D.modelo.map((m) => [m.competicion, f.n(m.tiros), f.n(m.goles), f.n(m.esperados, 1), m.modelo.toFixed(3), m.recalibrado.toFixed(3), m.previo.toFixed(3)])
    );
  }

  // --- creditos y enlaces al repositorio ------------------------------------------------------

  function creditos() {
    const tabla = E.id("tabla-creditos");
    tabla.tHead.appendChild(h("tr", null, ["Player", "Author", "Licence", "Source"].map((t) => h("th", { scope: "col", text: t }))));
    const cuerpo = tabla.tBodies[0];
    Object.keys(D.fotos)
      .map((id) => ({ j: E.quien(Number(id)), foto: D.fotos[id] }))
      .filter((x) => x.j)
      .sort((a, b) => a.j.nombre.localeCompare(b.j.nombre))
      .forEach((x) =>
        cuerpo.appendChild(
          h("tr", null, h("td", { text: x.j.nombre }), h("td", { class: "tenue", text: x.foto.autor }), h("td", null, x.foto.url_licencia ? h("a", { href: x.foto.url_licencia, target: "_blank", rel: "noopener", text: x.foto.licencia }) : x.foto.licencia), h("td", null, h("a", { href: x.foto.url, target: "_blank", rel: "noopener", text: "Commons" })))
        )
      );
    E.id("creditos-abrir").addEventListener("click", function (e) {
      e.preventDefault();
      const detalle = E.id("creditos");
      detalle.open = true;
      detalle.scrollIntoView({ behavior: E.reducir ? "auto" : "smooth", block: "start" });
    });

    const enlaces = E.id("repositorio-enlaces");
    const pie = E.id("pie-repositorio");
    if (D.repositorio) {
      const base = D.repositorio.replace(/\/$/, "");
      E.poner(enlaces, [
        h("a", { class: "boton", href: base, target: "_blank", rel: "noopener" }, "Open the repository on GitHub ", h("span", { class: "flecha" })),
        " ",
        h("a", { class: "boton boton-linea", href: base + "/blob/main/docs/decisiones.md", target: "_blank", rel: "noopener", text: "Decision log" }),
        " ",
        h("a", { class: "boton boton-linea", href: base + "/tree/main/outputs", target: "_blank", rel: "noopener", text: "Published tables" }),
      ]);
      E.poner(pie, ["Code: ", h("a", { href: base, target: "_blank", rel: "noopener", text: "GitHub repository" })]);
    } else {
      enlaces.remove();
      pie.remove();
      document.querySelectorAll("[data-repositorio]").forEach((a) => a.remove());
    }
  }

  E.secciones = function () {
    lideres();
    flujo();
    ejemplo();
    plantillas();
    herramientas();
    creditos();
  };
})();
