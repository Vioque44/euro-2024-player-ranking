/* Base de la pagina: los datos, utilidades para construir el DOM, formatos, fotos y
   banderas, el aviso flotante, la aparicion al desplazarse y los contadores.
   Todo cuelga de window.E24. Los datos llegan en window.EURO2024 (datos/datos.js), que
   escribe `python main.py --paso web` con las tablas de outputs/. */
(function () {
  "use strict";

  const D = window.EURO2024;
  const E = (window.E24 = { D: D });
  document.documentElement.classList.remove("sin-js");

  E.reducir = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // --- indices de los datos ----------------------------------------------------------------
  E.jugador = new Map(D.jugadores.map((j) => [j.id, j]));
  E.grupo = new Map(D.grupos.map((g) => [g.id, g]));
  E.banderaDe = new Map(D.equipos.map((e) => [e.id, e.bandera]));
  // las estadisticas de cada puesto, en una sola lista y con el bloque al que pertenecen
  D.grupos.forEach((g) => {
    g.metricas = [];
    g.dimensiones.forEach((d, i) => d.metricas.forEach((m) => g.metricas.push(Object.assign({ bloque: i, dimension: d.nombre }, m))));
    g.lista = D.jugadores.filter((j) => j.grupo === g.id).sort((a, b) => a.puesto - b.puesto);
  });

  /** El jugador del ranking con ese identificador. */
  E.quien = function (id) {
    return E.jugador.get(id) || null;
  };

  // --- DOM -----------------------------------------------------------------------------------
  /** Crea un elemento. Los hijos de texto entran como texto, nunca como HTML. */
  E.h = function (etiqueta, atributos) {
    const nodo = document.createElement(etiqueta);
    for (const clave in atributos || {}) {
      const valor = atributos[clave];
      if (valor === null || valor === undefined || valor === false) continue;
      if (clave === "class") nodo.className = valor;
      else if (clave === "text") nodo.textContent = valor;
      else if (clave === "style") nodo.style.cssText = valor;
      else if (clave.startsWith("on")) nodo.addEventListener(clave.slice(2), valor);
      else nodo.setAttribute(clave, valor === true ? "" : valor);
    }
    for (let i = 2; i < arguments.length; i++) E.poner(nodo, arguments[i]);
    return nodo;
  };
  E.poner = function (nodo, hijo) {
    if (hijo === null || hijo === undefined || hijo === false) return;
    if (Array.isArray(hijo)) hijo.forEach((otro) => E.poner(nodo, otro));
    else nodo.appendChild(hijo instanceof Node ? hijo : document.createTextNode(String(hijo)));
  };
  E.vaciar = function (nodo) {
    while (nodo.firstChild) nodo.removeChild(nodo.firstChild);
    return nodo;
  };
  E.id = (id) => document.getElementById(id);

  // --- formatos ------------------------------------------------------------------------------
  const f = (E.f = {});
  f.vacio = "–";
  f.n = (v, d) => (v === null || v === undefined ? f.vacio : Number(v).toLocaleString("en-GB", { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 }));
  f.nota = (v) => (v === null || v === undefined ? f.vacio : String(Math.round(v)));
  f.nota1 = (v) => f.n(v, 1);
  f.pct = (p) => (p === null || p === undefined ? f.vacio : Math.round(p * 100) + "%");
  f.ordinal = function (n) {
    const r = n % 100;
    if (r >= 10 && r <= 20) return n + "th";
    return n + ({ 1: "st", 2: "nd", 3: "rd" }[n % 10] || "th");
  };
  f.euros = function (v) {
    if (v === null || v === undefined) return f.vacio;
    if (v >= 1e6) return "€" + (v / 1e6).toLocaleString("en-GB", { maximumFractionDigits: v < 1e7 ? 1 : 0 }) + "m";
    return "€" + Math.round(v / 1e3) + "k";
  };
  /** Valor de una estadistica con el formato de su plantilla. */
  f.metrica = function (v, formato) {
    if (v === null || v === undefined) return f.vacio;
    if (formato === "p") return (v * 100).toFixed(0) + "%";
    if (formato === "pp") return (v >= 0 ? "+" : "−") + Math.abs(v * 100).toFixed(1) + " pp";
    return v.toFixed(Number(formato.slice(1)));
  };
  f.lugar = (j) => f.ordinal(j.puesto) + " of " + E.grupo.get(j.grupo).jugadores;
  /** Que es una simulacion, en una frase: lo que hace cada replica del remuestreo. */
  E.simulacion = "Each simulation recalculates the ranking with every player's matches drawn again at random from the ones he played: as many as he played, so some count twice and others drop out.";

  /** En que parte de las simulaciones esta un jugador en el tercio superior de su puesto. */
  E.tercioEnPalabras = function (j, conDefinicion) {
    return (j.tercio ? "In the top third of his position; still in it in " : "Outside the top third of his position; inside it in ") + f.pct(j.prob) + " of the " + D.cifras.web_replicas + " simulations" + (conDefinicion ? ", which recalculate the ranking with every player's matches drawn again at random." : ".");
  };

  /** El margen de un puesto dicho con palabras, sin el signo de mas menos. */
  E.margenEnPalabras = function (g) {
    return "In nine of every ten simulations, a typical rating in this position stays inside a band " + Math.round(2 * g.margen_nota) + " points wide (" + Math.round(g.margen_nota) + " to either side), and a place inside one " + Math.round(2 * g.margen_puesto) + " places wide.";
  };
  f.fecha = function (texto) {
    const d = new Date(texto + "T12:00:00Z");
    return d.toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });
  };

  // --- fotos y banderas ----------------------------------------------------------------------
  /** Tres letras del apellido, como en un marcador: para quien no tiene foto. */
  function iniciales(nombre) {
    const partes = nombre.normalize("NFD").replace(/[^A-Za-z\s]/g, "").split(/\s+/).filter(Boolean);
    const apellido = partes.length > 1 ? partes.slice(1).join("") : partes[0] || "";
    return apellido.slice(0, 3).toUpperCase();
  }
  /** La foto de un jugador, o tres letras de su apellido si no tiene una con licencia comprobada. */
  E.foto = function (id, nombre, opciones) {
    const o = opciones || {};
    const foto = D.fotos[id];
    if (!foto) return E.h("span", { class: "foto sin " + (o.clase || ""), "aria-hidden": "true" }, E.h("span", { text: iniciales(nombre) }));
    return E.h(
      "span",
      { class: "foto " + (o.clase || "") },
      E.h("img", {
        src: "img/jugadores/" + foto.fichero,
        alt: o.alt || "",
        loading: o.pronto ? "eager" : "lazy",
        decoding: "async",
        style: "object-position:" + (foto.encuadre || "50% 22%"),
      })
    );
  };
  E.bandera = function (equipo) {
    return E.h("img", { class: "bandera", src: "img/banderas/" + E.banderaDe.get(equipo) + ".svg", alt: "", loading: "lazy", width: 20, height: 15 });
  };
  E.equipo = function (equipo) {
    return E.h("span", { class: "equipo" }, E.bandera(equipo), equipo);
  };
  /** La etiqueta de tercio superior, con la parte de las simulaciones en que el jugador esta en el. */
  E.tercio = function (j, corto) {
    if (j.tercio === null || j.tercio === undefined) return null;
    const texto = j.tercio ? "Top third" : "Outside";
    const nodo = E.h("span", { class: "tercio" + (j.tercio ? "" : " no") }, corto ? f.pct(j.prob) : texto);
    nodo.title = E.tercioEnPalabras(j) + " " + E.simulacion;
    return nodo;
  };

  // --- aviso flotante ------------------------------------------------------------------------
  const caja = E.id("flotante");
  E.aviso = {
    mostrar: function (x, y, contenido) {
      E.vaciar(caja);
      E.poner(caja, contenido);
      caja.classList.add("visible");
      const ancho = caja.offsetWidth;
      const alto = caja.offsetHeight;
      let izquierda = x + 16;
      let arriba = y + 16;
      if (izquierda + ancho > window.innerWidth - 8) izquierda = Math.max(8, x - ancho - 16);
      if (arriba + alto > window.innerHeight - 8) arriba = Math.max(8, y - alto - 16);
      caja.style.left = izquierda + "px";
      caja.style.top = arriba + "px";
    },
    ocultar: function () {
      caja.classList.remove("visible");
    },
    /** Ensena `contenido()` al pasar el puntero por `nodo` o al darle el foco. */
    en: function (nodo, contenido) {
      nodo.addEventListener("pointerenter", (e) => E.aviso.mostrar(e.clientX, e.clientY, contenido()));
      nodo.addEventListener("pointermove", (e) => {
        if (e.pointerType === "mouse") E.aviso.mostrar(e.clientX, e.clientY, contenido());
      });
      nodo.addEventListener("pointerleave", E.aviso.ocultar);
      nodo.addEventListener("focus", () => {
        const r = nodo.getBoundingClientRect();
        E.aviso.mostrar(r.left + r.width / 2, r.bottom - 8, contenido());
      });
      nodo.addEventListener("blur", E.aviso.ocultar);
    },
  };
  window.addEventListener("scroll", E.aviso.ocultar, { passive: true });

  /** Contenido del aviso de un jugador: nombre, seleccion y una lista de datos. */
  E.avisoDeJugador = function (j, filas) {
    const g = E.grupo.get(j.grupo);
    const todas = (filas || []).concat([["Rating", f.nota1(j.nota)], ["Place", f.lugar(j)]]);
    return [
      E.h("b", { text: j.nombre }),
      E.h("span", { class: "sub" }, E.bandera(j.equipo), j.equipo + " · " + g.nombre),
      E.h("dl", null, todas.map((par) => [E.h("dt", { text: par[0] }), E.h("dd", { text: par[1] })])),
    ];
  };

  // --- aparicion al desplazarse y trabajo aplazado -------------------------------------------
  const pendientes = new Map();
  const observador =
    "IntersectionObserver" in window
      ? new IntersectionObserver(
          (entradas) => {
            entradas.forEach((entrada) => {
              if (!entrada.isIntersecting) return;
              const nodo = entrada.target;
              nodo.classList.add("visto");
              const tarea = pendientes.get(nodo);
              if (tarea) {
                pendientes.delete(nodo);
                tarea();
              }
              observador.unobserve(nodo);
            });
          },
          { rootMargin: "0px 0px -8% 0px", threshold: 0.02 }
        )
      : null;
  /** Ejecuta `tarea` la primera vez que `nodo` entra en pantalla. */
  E.alVer = function (nodo, tarea) {
    if (!observador) return tarea();
    pendientes.set(nodo, tarea);
    observador.observe(nodo);
  };
  E.revelar = function (raiz) {
    (raiz || document).querySelectorAll(".aparece:not(.visto)").forEach((nodo) => {
      if (!observador) nodo.classList.add("visto");
      else if (!pendientes.has(nodo)) observador.observe(nodo);
    });
  };

  // --- contadores ----------------------------------------------------------------------------
  E.contar = function (nodo) {
    const texto = nodo.textContent.trim();
    const final = Number(texto.replace(/,/g, ""));
    if (E.reducir || !isFinite(final)) return;
    const inicio = performance.now();
    const dura = 1100;
    nodo.textContent = "0";
    (function paso(ahora) {
      const t = Math.min(1, (ahora - inicio) / dura);
      const suave = 1 - Math.pow(1 - t, 3);
      nodo.textContent = Math.round(final * suave).toLocaleString("en-GB");
      if (t < 1) requestAnimationFrame(paso);
      else nodo.textContent = texto;
    })(inicio);
  };

  // --- tabla de datos de un grafico ----------------------------------------------------------
  /** Anade a una figura su tabla: lo mismo que ensena el grafico, sin pasar el puntero. */
  E.tablaDeDatos = function (figura, cabeceras, filas) {
    let detalle = figura.querySelector("details.datos");
    if (!detalle) {
      detalle = E.h("details", { class: "datos" }, E.h("summary", { text: "Show the data as a table" }), E.h("div", { class: "tabla-caja" }));
      figura.appendChild(detalle);
    }
    const tabla = E.h(
      "table",
      { class: "tabla" },
      E.h("thead", null, E.h("tr", null, cabeceras.map((c, i) => E.h("th", { class: i ? "n" : "", scope: "col", text: c })))),
      E.h("tbody", null, filas.map((fila) => E.h("tr", null, fila.map((celda, i) => E.h("td", { class: i ? "n" : "", text: celda === null || celda === undefined ? f.vacio : celda })))))
    );
    E.vaciar(detalle.querySelector(".tabla-caja")).appendChild(tabla);
  };

  /** Rellena un <select> con opciones [valor, texto]. */
  E.opciones = function (select, lista, elegido) {
    E.vaciar(select);
    lista.forEach((par) => select.appendChild(E.h("option", { value: par[0], text: par[1], selected: String(par[0]) === String(elegido) })));
  };

  /** Llama a `fn` cuando cambia el ancho de la ventana, sin repetir de mas. */
  E.alCambiarAncho = function (fn) {
    let ancho = window.innerWidth;
    let espera = null;
    window.addEventListener("resize", () => {
      if (window.innerWidth === ancho) return;
      ancho = window.innerWidth;
      clearTimeout(espera);
      espera = setTimeout(fn, 160);
    });
  };
})();
