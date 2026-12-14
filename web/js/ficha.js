/* Ficha de un jugador (el dialogo que se abre desde cualquier parte de la pagina) y
   comparador de jugadores de un mismo puesto. */
(function () {
  "use strict";

  const E = window.E24;
  const D = E.D;
  const f = E.f;
  const h = E.h;

  E.color = { acento: "#3fae68", neutro: "#5d676c", series: ["#338ced", "#e76624", "#00a888", "#d28e05"] };

  const dialogo = E.id("ficha");
  const dentro = E.id("ficha-dentro");
  const cuerpo = E.id("ficha-cuerpo");
  const titulo = document.title;
  let actual = null;
  let vuelta = null;

  // --- piezas comunes ------------------------------------------------------------------------

  /** Percentil de una estadistica con su barra; "does not count" si no llega a los intentos. */
  /** Por que una estadistica de un jugador no tiene percentil: un porcentaje con menos intentos de los que pide, o ningun dato. */
  function motivoSinContar(medida, metrica) {
    return medida[2] !== null && metrica.minimo ? "does not count (" + medida[2] + " of " + metrica.minimo + " attempts)" : "no data";
  }

  /** El percentil que tendria un porcentaje que no cuenta por tener pocos intentos; null si cuenta o no tiene dato. Solo lo dibuja el radar. */
  const tendria = (medida) => (medida.length > 3 ? medida[3] : null);

  /** Percentil para un aviso: el suyo, o el que tendria y por que no cuenta. */
  function percentilEnAviso(medida, metrica) {
    if (medida[1] !== null) return "p" + f.n(medida[1]);
    if (tendria(medida) === null) return motivoSinContar(medida, metrica);
    return "p" + f.n(tendria(medida)) + " if it counted; " + motivoSinContar(medida, metrica);
  }

  function celdaPercentil(medida, metrica) {
    if (medida[1] === null) return h("td", { class: "n tenue", text: motivoSinContar(medida, metrica) });
    return h("td", { class: "n" }, h("span", { class: "mini" }, f.n(medida[1]), h("span", { class: "barra" }, h("i", { style: "width:" + medida[1] + "%;background:" + E.color.acento }))));
  }

  function parte(tituloParte) {
    const nodo = h("section", { class: "ficha-parte" }, h("h3", { text: tituloParte }));
    for (let i = 1; i < arguments.length; i++) E.poner(nodo, arguments[i]);
    return nodo;
  }

  function dato(nombre, valor) {
    return h("div", null, h("dt", { text: nombre }), h("dd", { text: valor }));
  }

  function hecho(nombre, valor, menor) {
    return h("div", null, h("dt", { text: nombre }), h("dd", null, valor, menor ? h("small", { text: menor }) : null));
  }

  /** Las notas de los bloques, con su peso. */
  function bloques(j, g) {
    return h(
      "div",
      { class: "bloques-lista" },
      g.dimensiones.map((d, i) =>
        h(
          "div",
          { class: "bloque-fila" },
          h("span", { class: "nombre" }, d.nombre, h("small", { text: "weight " + f.pct(d.peso) })),
          h("span", { class: "valor", text: f.n(j.dims[i]) }),
          h("span", { class: "pista" }, h("i", { style: "width:" + (j.dims[i] || 0) + "%" }))
        )
      )
    );
  }

  /** La cuenta de la nota: bloques por pesos, nota del juego, participacion y nota. */
  E.cuentaDeLaNota = function (j) {
    const g = E.grupo.get(j.grupo);
    const filas = g.dimensiones.map((d, i) => h("div", null, h("span", { text: d.nombre }), h("span", { class: "n", text: f.n(j.dims[i], 1) }), h("span", { class: "n", text: "× " + d.peso.toFixed(2) }), h("span", { class: "n", text: f.n(j.dims[i] * d.peso, 1) })));
    return h(
      "div",
      { class: "cuenta-nota" },
      h("div", { class: "cab" }, h("span", { text: "Block" }), h("span", { class: "n", text: "Rating" }), h("span", { class: "n", text: "Weight" }), h("span", { class: "n", text: "Points" })),
      filas,
      h("div", { class: "suma" }, h("b", { text: "Play rating" }), h("span"), h("span"), h("span", { class: "n", text: f.n(j.juego, 1) })),
      h("div", null, h("span", { text: "Play rating" }), h("span", { class: "n", text: f.n(j.juego, 1) }), h("span", { class: "n", text: "× 0.90" }), h("span", { class: "n", text: f.n(j.juego * 0.9, 1) })),
      h("div", null, h("span", { text: "Participation: " + f.n(j.partidos_eq, 1) + " matches' worth" }), h("span", { class: "n", text: f.n(j.participacion, 1) }), h("span", { class: "n", text: "× 0.10" }), h("span", { class: "n", text: f.n(j.participacion * 0.1, 1) })),
      h("div", { class: "total" }, h("b", { text: "Rating" }), h("span"), h("span"), h("span", { class: "n", text: f.n(j.nota, 1) }))
    );
  };

  function tablaDeEstadisticas(j, g) {
    return h(
      "div",
      { class: "tabla-caja" },
      h(
        "table",
        { class: "tabla" },
        h("thead", null, h("tr", null, h("th", { scope: "col", text: "#" }), h("th", { scope: "col", text: "Statistic" }), h("th", { scope: "col", text: "Block" }), h("th", { class: "n", scope: "col", text: "Value" }), h("th", { class: "n", scope: "col", text: "Percentile" }))),
        h(
          "tbody",
          null,
          g.metricas.map((m, i) =>
            h(
              "tr",
              null,
              h("td", { class: "n tenue", text: i + 1 }),
              h("td", null, m.nombre, m.mas ? null : h("small", { style: "color:var(--tinta-3);margin-left:6px", text: "less is better" })),
              h("td", { class: "tenue", text: m.dimension }),
              h("td", { class: "n", text: f.metrica(j.mets[i][0], m.formato) + (j.mets[i][2] !== null ? "  (" + j.mets[i][2] + ")" : "") }),
              celdaPercentil(j.mets[i], m)
            )
          )
        )
      )
    );
  }

  function radarDe(j, g, lienzo) {
    E.g.radar(lienzo, lienzo.clientWidth, {
      etiqueta: "Radar of " + j.nombre + ": percentile of each statistic of his position's template",
      ejes: g.metricas.map((m) => ({ nombre: m.corto, bloque: m.bloque })),
      bloques: g.dimensiones.map((d) => d.nombre),
      series: [{ nombre: j.nombre, color: E.color.acento, valores: j.mets.map((m) => m[1]), fuera: j.mets.map(tendria) }],
      sinContar: (i) => (j.mets[i][1] !== null ? null : tendria(j.mets[i]) !== null ? "not in the rating" : "no data"),
      aviso: (i) => [h("b", { text: g.metricas[i].nombre }), h("span", { class: "sub", text: g.metricas[i].dimension }), h("dl", null, h("dt", { text: "Value" }), h("dd", { text: f.metrica(j.mets[i][0], g.metricas[i].formato) }), h("dt", { text: "Percentile" }), h("dd", { text: percentilEnAviso(j.mets[i], g.metricas[i]) })), j.mets[i][1] === null && g.metricas[i].minimo ? h("p", { class: "sub", text: "A rate needs at least " + g.metricas[i].minimo + " attempts to count; his block is computed from the other statistics." + (tendria(j.mets[i]) !== null ? " The hollow point shows where it would sit." : "") }) : null],
    });
  }

  function creditoDeLaFoto(id) {
    const foto = D.fotos[id];
    if (!foto) return h("p", { class: "credito", text: "No photograph with a verified open licence was found for this player." });
    return h("p", { class: "credito" }, "Photo: " + foto.autor + ", ", h("a", { href: foto.url, target: "_blank", rel: "noopener", text: "Wikimedia Commons" }), foto.licencia ? ", " : null, foto.licencia ? (foto.url_licencia ? h("a", { href: foto.url_licencia, target: "_blank", rel: "noopener", text: foto.licencia }) : foto.licencia) : null, ". Shown cropped.");
  }

  // --- ficha de un jugador del ranking --------------------------------------------------------

  function delRanking(j) {
    const g = E.grupo.get(j.grupo);
    const portero = j.grupo === "Portero";
    const etiqueta = portero
      ? "Goalkeepers carry no top-third label: their order cannot be told apart from chance."
      : E.tercioEnPalabras(j, true);
    const cabecera = h(
      "header",
      { class: "ficha-cab" },
      h("div", null, E.foto(j.id, j.nombre, { clase: "color", pronto: true, alt: "Photograph of " + j.nombre }), creditoDeLaFoto(j.id)),
      h(
        "div",
        null,
        h("p", { class: "antetitulo", text: j.subrol === g.nombre ? g.nombre : g.nombre + " · " + j.subrol }),
        h("h2", { id: "ficha-nombre", text: j.nombre }),
        j.completo && j.completo !== j.nombre ? h("p", { class: "completo", text: j.completo }) : null,
        h("p", { class: "linea" }, E.equipo(j.equipo), j.edad !== null ? h("span", { text: "Aged " + f.n(j.edad, 1) }) : null, j.club ? h("span", { text: j.club }) : null),
        h("div", { class: "ficha-nota" }, h("span", { class: "nota", text: f.nota(j.nota) }), h("p", { class: "lugar" }, f.ordinal(j.puesto) + " of " + g.jugadores + " " + g.plural.toLowerCase(), h("small", { text: etiqueta + " " + E.margenEnPalabras(g) + (portero ? " A simulation recalculates the ranking with every player's matches drawn again at random." : "") })))
      )
    );
    const datos = h(
      "dl",
      { class: "ficha-datos" },
      dato("Minutes", f.n(j.minutos)),
      dato("Matches", f.n(j.partidos)),
      portero ? dato("Shots on target faced", f.n(j.portero[0])) : dato("Goals", f.n(j.goles)),
      portero ? dato("Goals prevented", (j.portero[1] > 0 ? "+" : "") + f.n(j.portero[1], 1)) : dato("Assists", f.n(j.asistencias)),
      dato("Play rating", f.n(j.juego, 1)),
      dato("Participation", f.n(j.participacion))
    );
    const lienzo = h("div", { class: "lienzo" });
    const origen = parte(
      "Where the rating comes from",
      h("div", { class: "ficha-dos" }, h("figure", { class: "figura" }, lienzo, h("p", { class: "nota-pie", text: "Percentile of each statistic among the ranked " + g.plural.toLowerCase() + "; the dashed ring is the 50th. Outer arcs group the statistics by block." + (j.mets.some((m) => tendria(m) !== null) ? " A hollow point on a dotted line is a rate on too few attempts to count: it sits at the percentile it would have and stays out of his rating." : "") })), h("div", null, bloques(j, g), h("div", { style: "margin-top:22px" }, E.cuentaDeLaNota(j))))
    );
    const estadisticas = parte("Statistic by statistic", tablaDeEstadisticas(j, g), h("p", { class: "nota-pie", style: "margin-top:10px", text: "Per 90 minutes or as rates; in brackets, the attempts a rate is computed on. A rate with fewer than five attempts does not count and the block comes from the others." + (portero ? " Chance alone moves the goals conceded on those shots by about " + f.n(j.portero[2], 1) + " either way: that is the margin of his goals prevented." : "") }));

    const partidos = j.partidos_lista.length
      ? parte(
          "Match by match",
          h(
            "ol",
            { class: "partidos-lista" },
            j.partidos_lista.map((p) => h("li", null, h("span", { class: "fecha", text: f.fecha(p[0]) }), h("span", { class: "rival" }, E.bandera(p[1]), p[1]), h("span", { class: "fase", text: p[2] }), h("span", { class: "min", text: p[3] + "′" }), h("span", { class: "pista" }, h("i", { style: "width:" + p[4] + "%" })), h("span", { class: "nota", text: f.nota(p[4]) })))
          ),
          h("p", { class: "nota-pie", style: "margin-top:10px", text: "Play rating of each performance of 45 minutes or more in his position, against the other performances in that position in the tournament. Descriptive: the ranking does not come from their average." })
        )
      : null;

    const supuestos = h(
      "dl",
      { class: "hechos" },
      hecho("On play alone", f.ordinal(j.p_juego), "Without participation"),
      hecho("Every block weighing the same", f.ordinal(j.p_dim)),
      hecho("Every statistic weighing the same", f.ordinal(j.p_met)),
      hecho("At equal possession", f.ordinal(j.p_pos), "Volume of play with the ball counted as if his team had half the possession; it had " + f.pct(j.posesion)),
      j.pct_subrol !== null ? hecho("Among those of his sub-role", "beats " + f.n(j.pct_subrol) + "%", j.subrol) : null,
      j.repartido ? hecho("Position", "Split", "He spent " + f.pct(j.cuota) + " of his time in this position") : null,
      j.otros.length ? hecho("Elsewhere", j.otros.map((o) => E.grupo.get(o[0]).nombre + ": " + o[1] + " min" + (o[3] !== null ? ", play rating " + f.nota(o[3]) : "")).join("; "), "What he did outside his main position from 90 minutes; rated from 180") : null
    );
    const onces = hecho("Teams of the tournament", j.onces.length ? "Named in " + j.onces.join(", ") : "Not named in any of the six published teams");
    supuestos.appendChild(onces);

    const mercado = portero
      ? null
      : parte(
          "Market value",
          h(
            "dl",
            { class: "hechos" },
            hecho("Before the tournament", f.euros(j.valores[0])),
            hecho("Typical for his age, position and league", f.euros(j.esperado), (j.veces !== null ? "Before the tournament he was worth " + f.n(j.veces, 2) + " times that (" + f.n(j.veces_agr, 2) + " with the five big leagues taken as one). " : "") + "It is what a player of that age, position and league was usually worth among those at the tournament. It knows nothing of how good he is or of how he played here."),
            hecho("Situation", D.situaciones[j.situacion]),
            hecho("June 2026", f.euros(j.valores[5]), j.cambio !== null ? "× " + f.n(j.cambio, 2) + " since before the tournament" : null)
          ),
          h("p", { class: "nota-pie", style: "margin-top:10px", text: "Transfermarkt market values: a community's estimates, not transfer fees." })
        );

    E.vaciar(dentro);
    E.poner(dentro, [cabecera, datos, origen, estadisticas, partidos, parte("His place under other assumptions", supuestos), mercado]);
    radarDe(j, g, lienzo);
  }

  // --- abrir y cerrar -------------------------------------------------------------------------

  E.abrirFicha = function (id, opciones) {
    const j = E.quien(Number(id));
    if (!j) return false;
    actual = j;
    if (!dialogo.open) {
      vuelta = document.activeElement;
      dialogo.showModal();
    }
    delRanking(j);
    cuerpo.scrollTop = 0;
    document.title = j.nombre + " · Euro 2024 Player Performance Analysis";
    if (!(opciones && opciones.sinDireccion)) history.replaceState(null, "", "#player-" + j.id);
    return true;
  };
  E.cerrarFicha = () => dialogo.open && dialogo.close();

  dialogo.addEventListener("close", function () {
    actual = null;
    document.title = titulo;
    if (location.hash.startsWith("#player-")) history.replaceState(null, "", location.pathname + location.search + (E.seccionActual ? "#" + E.seccionActual : ""));
    if (vuelta && document.contains(vuelta)) vuelta.focus({ preventScroll: true });
  });
  dialogo.addEventListener("click", (e) => e.target === dialogo && dialogo.close());
  E.id("ficha-cerrar").addEventListener("click", () => dialogo.close());
  E.id("ficha-comparar").addEventListener("click", function () {
    const j = actual;
    dialogo.close();
    if (j) E.comparar.anadir(j.id);
  });

  // --- comparador -----------------------------------------------------------------------------

  const estado = { grupo: "Mediapunta/Extremo", ids: [] };
  let repintarRadar = null;

  function pintarComparador() {
    const g = E.grupo.get(estado.grupo);
    const elegidos = estado.ids.map((id) => E.jugador.get(id)).filter(Boolean);
    E.opciones(E.id("comparar-puesto"), D.grupos.map((x) => [x.id, x.plural]), estado.grupo);
    [0, 1, 2].forEach(function (i) {
      const libres = g.lista.filter((j) => j.id === estado.ids[i] || !estado.ids.includes(j.id));
      E.opciones(E.id("comparar-" + i), [["", "None"]].concat(libres.map((j) => [j.id, j.puesto + ". " + j.nombre])), estado.ids[i] || "");
    });
    // leyenda y cabecera
    const leyenda = E.vaciar(E.id("radar-leyenda"));
    elegidos.forEach((j, i) => leyenda.appendChild(h("span", null, h("i", { class: "clave-linea", style: "background:" + E.color.series[i] }), j.nombre)));
    const cabecera = E.vaciar(E.id("comparar-cabecera"));
    cabecera.appendChild(
      h(
        "div",
        { class: "tres", style: "gap:14px" },
        elegidos.map((j, i) =>
          h(
            "button",
            { class: "lider", type: "button", style: "border-top:2px solid " + E.color.series[i], onclick: () => E.abrirFicha(j.id) },
            E.foto(j.id, j.nombre),
            h("div", null, h("span", { class: "puesto", text: f.lugar(j) }), h("span", { class: "nombre", text: j.nombre }), h("span", { class: "dato" }, h("span", { class: "nota", text: f.nota(j.nota) }), h("span", { class: "de", text: "rating" })))
          )
        )
      )
    );
    // tabla
    const tabla = E.id("tabla-comparar");
    // una columna por jugador, con su color encima del apellido para que quepan las tres
    E.vaciar(tabla.tHead).appendChild(h("tr", null, h("th", { scope: "col", text: "#" }), h("th", { scope: "col", text: "Statistic" }), elegidos.map((j, i) => h("th", { class: "n", scope: "col" }, h("i", { class: "clave-linea", style: "background:" + E.color.series[i] }), E.apellido(j.nombre)))));
    const cuerpoTabla = E.vaciar(tabla.tBodies[0]);
    const percentil = (medida, m) => (medida[1] === null ? h("span", { class: "pct", title: motivoSinContar(medida, m), text: "n/c" }) : h("span", { class: "pct", text: "p" + f.n(medida[1]) }));
    g.dimensiones.forEach(function (d, b) {
      cuerpoTabla.appendChild(h("tr", { class: "grupo-fila" }, h("td", { colspan: 2 }, d.nombre + " · weight " + f.pct(d.peso)), elegidos.map((j) => h("td", { class: "n", text: f.n(j.dims[b]) }))));
      g.metricas.forEach(function (m, i) {
        if (m.bloque !== b) return;
        cuerpoTabla.appendChild(h("tr", null, h("td", { class: "n tenue", text: i + 1 }), h("td", { class: "estadistica" }, m.nombre), elegidos.map((j) => h("td", { class: "n" }, f.metrica(j.mets[i][0], m.formato), percentil(j.mets[i], m)))));
      });
    });
    // la nota y sus dos partes, cada una en su fila
    cuerpoTabla.appendChild(h("tr", { class: "grupo-fila" }, h("td", { colspan: 2, text: "Rating" }), elegidos.map((j) => h("td", { class: "n", text: f.n(j.nota) }))));
    [["Play rating · weight 90%", "juego"], ["Participation · weight 10%", "participacion"]].forEach(function (fila) {
      cuerpoTabla.appendChild(h("tr", null, h("td"), h("td", { class: "estadistica", text: fila[0] }), elegidos.map((j) => h("td", { class: "n", text: f.n(j[fila[1]]) }))));
    });
    // radar
    const lienzo = E.id("fig-radar").querySelector(".lienzo");
    const dibujar = function (nodo, ancho) {
      E.g.radar(nodo, ancho, {
        etiqueta: "Radar comparing " + elegidos.map((j) => j.nombre).join(", "),
        ejes: g.metricas.map((m) => ({ nombre: m.corto, bloque: m.bloque })),
        bloques: g.dimensiones.map((d) => d.nombre),
        series: elegidos.map((j, i) => ({ nombre: j.nombre, color: E.color.series[i], valores: j.mets.map((m) => m[1]), fuera: j.mets.map(tendria) })),
        sinContar: (i) => {
          const sin = elegidos.filter((j) => j.mets[i][1] === null);
          return !sin.length ? null : sin.length === elegidos.length ? "not in the rating" : "not in the rating: " + sin.map((j) => E.apellido(j.nombre)).join(", ");
        },
        aviso: (i) => [h("b", { text: g.metricas[i].nombre }), h("span", { class: "sub", text: g.metricas[i].dimension }), h("dl", null, elegidos.map((j, k) => [h("dt", null, h("i", { class: "clave", style: "background:" + E.color.series[k] }), j.nombre), h("dd", { text: f.metrica(j.mets[i][0], g.metricas[i].formato) + " · " + percentilEnAviso(j.mets[i], g.metricas[i]) })]))],
      });
    };
    if (!repintarRadar) {
      let vigente = dibujar;
      repintarRadar = { fijar: (fn) => (vigente = fn), pintar: E.g.montar(lienzo, (nodo, ancho) => vigente(nodo, ancho)) };
    } else {
      repintarRadar.fijar(dibujar);
      repintarRadar.pintar();
    }
  }

  E.comparar = {
    iniciar: function () {
      estado.ids = E.grupo.get(estado.grupo).lista.slice(0, 3).map((j) => j.id);
      E.id("comparar-puesto").addEventListener("change", function (e) {
        estado.grupo = e.target.value;
        estado.ids = E.grupo.get(estado.grupo).lista.slice(0, 3).map((j) => j.id);
        pintarComparador();
      });
      [0, 1, 2].forEach((i) =>
        E.id("comparar-" + i).addEventListener("change", function (e) {
          estado.ids[i] = e.target.value ? Number(e.target.value) : null;
          pintarComparador();
        })
      );
      // abrir una ficha escribiendo el nombre
      const lista = E.id("lista-jugadores");
      D.jugadores.forEach((j) => lista.appendChild(h("option", { value: j.nombre })));
      const buscar = E.id("abrir-ficha");
      const abrir = function () {
        const texto = buscar.value.trim().toLowerCase();
        const j = D.jugadores.find((x) => x.nombre.toLowerCase() === texto);
        if (j) {
          buscar.value = "";
          E.abrirFicha(j.id);
        }
      };
      buscar.addEventListener("change", abrir);
      buscar.addEventListener("input", abrir);
      pintarComparador();
    },
    /** Lleva a un jugador al comparador y baja hasta el. */
    anadir: function (id) {
      const j = E.jugador.get(id);
      if (!j) return;
      if (j.grupo !== estado.grupo) {
        estado.grupo = j.grupo;
        estado.ids = [id].concat(E.grupo.get(j.grupo).lista.filter((x) => x.id !== id).slice(0, 1).map((x) => x.id));
      } else if (!estado.ids.includes(id)) {
        const libre = estado.ids.findIndex((x) => !x);
        if (libre >= 0) estado.ids[libre] = id;
        else if (estado.ids.length < 3) estado.ids.push(id);
        else estado.ids[2] = id;
      }
      pintarComparador();
      E.id("players").scrollIntoView({ behavior: E.reducir ? "auto" : "smooth", block: "start" });
    },
  };
})();
