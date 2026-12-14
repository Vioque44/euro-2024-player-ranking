/* Graficos de la pagina, con D3. Cada funcion recibe el lienzo (un div), su ancho y una
   descripcion de lo que pinta; no sabe nada de futbol. Reglas que siguen todas:
   - una serie, un color (el verde); lo que no se destaca, gris; varias series, la paleta
     comprobada de graficos.css, siempre con leyenda;
   - marcas finas, rejilla y ejes en gris de un tono, lineas de referencia discontinuas;
   - el puntero no tiene que acertar en la marca: se busca la mas cercana;
   - todo valor que ensena el aviso flotante esta tambien en la tabla de la figura. */
(function () {
  "use strict";

  const E = window.E24;
  const d3 = window.d3;
  const g = (E.g = {});
  const registro = [];
  let serie = 0;

  /** Pinta `dibujar(lienzo, ancho)` cuando la figura entra en pantalla y cada vez que cambia
      el ancho. Devuelve la funcion que la repinta (por ejemplo, al cambiar un filtro). */
  g.montar = function (lienzo, dibujar) {
    const entrada = { lienzo: lienzo, dibujar: dibujar, hecho: false };
    registro.push(entrada);
    const pintar = function () {
      if (lienzo.clientWidth <= 0) return;
      entrada.hecho = true;
      dibujar(lienzo, lienzo.clientWidth);
    };
    E.alVer(lienzo.closest(".figura") || lienzo, pintar);
    return pintar;
  };
  E.alCambiarAncho(() => registro.forEach((r) => r.hecho && r.lienzo.clientWidth > 0 && r.dibujar(r.lienzo, r.lienzo.clientWidth)));

  function lienzoSvg(lienzo, ancho, alto, etiqueta) {
    E.vaciar(lienzo);
    return d3
      .select(lienzo)
      .append("svg")
      .attr("viewBox", "0 0 " + ancho + " " + alto)
      .attr("width", ancho)
      .attr("height", alto)
      .attr("role", "img")
      .attr("aria-label", etiqueta || "Chart; the same data are in the table below it");
  }

  /** Barra horizontal con el extremo del dato redondeado y la base recta. */
  function barra(x0, y, largo, grosor) {
    const r = Math.min(2, Math.abs(largo), grosor / 2);
    if (largo >= 0) return "M" + x0 + "," + y + "h" + (largo - r) + "a" + r + "," + r + " 0 0 1 " + r + "," + r + "v" + (grosor - 2 * r) + "a" + r + "," + r + " 0 0 1 " + -r + "," + r + "h" + -(largo - r) + "z";
    return "M" + x0 + "," + y + "h" + (largo + r) + "a" + r + "," + r + " 0 0 0 " + -r + "," + r + "v" + (grosor - 2 * r) + "a" + r + "," + r + " 0 0 0 " + r + "," + r + "h" + -(largo + r) + "z";
  }

  /** Captura del puntero sobre un grafico de puntos: avisa del mas cercano. */
  function capturar(s, zona, puntos, opciones) {
    const o = opciones || {};
    let activo = null;
    const marca = s.append("circle").attr("class", "g-punto activo").attr("r", 7).attr("fill", "none").style("display", "none").style("pointer-events", "none");
    const cercano = function (evento) {
      const p = d3.pointer(evento);
      let mejor = null;
      let distancia = o.alcance || 34;
      puntos().forEach((q) => {
        const d = Math.hypot(q.x - p[0], q.y - p[1]);
        if (d < distancia) {
          distancia = d;
          mejor = q;
        }
      });
      return mejor;
    };
    const mover = function (evento) {
      activo = cercano(evento);
      if (!activo) {
        marca.style("display", "none");
        E.aviso.ocultar();
        return;
      }
      marca.style("display", null).attr("cx", activo.x).attr("cy", activo.y);
      E.aviso.mostrar(evento.clientX, evento.clientY, o.aviso(activo.p));
    };
    zona
      .on("pointermove", mover)
      .on("pointerdown", mover)
      .on("pointerleave", function () {
        activo = null;
        marca.style("display", "none");
        E.aviso.ocultar();
      })
      .on("click", function (evento) {
        const q = cercano(evento);
        if (q && o.alClic) {
          E.aviso.ocultar();
          o.alClic(q.p);
        }
      });
    if (o.alClic) zona.classed("mano", true);
    return marca;
  }

  // --- tiras: una fila por categoria, un punto por jugador -----------------------------------
  g.tiras = function (lienzo, ancho, c) {
    const estrecho = ancho < 620;
    const mi = estrecho ? 6 : c.anchoEtiqueta || 172;
    const md = 20;
    const ms = 8;
    const mb = 36;
    const altoFila = c.altoFila || (estrecho ? 66 : 58);
    const centro = estrecho ? altoFila - 28 : altoFila / 2 - 4;
    const alto = ms + c.filas.length * altoFila + mb;
    const x = d3.scaleLinear().domain(c.dominio).range([mi, ancho - md]);
    const s = lienzoSvg(lienzo, ancho, alto, c.etiqueta);
    const marcas = x.ticks(estrecho ? 5 : 10);
    s.append("g").attr("class", "g-rejilla").selectAll("line").data(marcas).join("line").attr("x1", (d) => x(d)).attr("x2", (d) => x(d)).attr("y1", ms).attr("y2", alto - mb);
    s.append("g").attr("class", "g-eje").selectAll("text").data(marcas).join("text").attr("x", (d) => x(d)).attr("y", alto - mb + 16).attr("text-anchor", "middle").text((d) => d);
    s.append("text").attr("class", "g-titulo-eje").attr("x", ancho - md).attr("y", alto - 4).attr("text-anchor", "end").text(c.eje);

    const R = 4.6;
    const paso = (2 * R + 1) * 0.92;
    const todos = [];
    const capa = s.append("g");
    c.filas.forEach(function (fila, i) {
      const y0 = ms + i * altoFila;
      const yc = y0 + centro;
      capa.append("line").attr("class", "g-base").attr("x1", mi).attr("x2", ancho - md).attr("y1", yc).attr("y2", yc);
      const rotulo = capa.append("g").attr("transform", "translate(" + (estrecho ? mi : 0) + "," + (estrecho ? y0 + 15 : yc + 4) + ")");
      let dx = 0;
      if (fila.bandera) {
        rotulo.append("image").attr("href", "img/banderas/" + fila.bandera + ".svg").attr("x", 0).attr("y", -11).attr("width", 18).attr("height", 13.5).attr("preserveAspectRatio", "none");
        dx = 25;
      }
      rotulo.append("text").attr("class", "g-fila").attr("x", dx).text(fila.nombre);
      if (fila.sub) rotulo.append("text").attr("class", "g-fila-sub").attr("x", estrecho ? ancho - md - mi : dx).attr("y", estrecho ? 0 : 15).attr("text-anchor", estrecho ? "end" : "start").text(fila.sub);

      // puntos, apartados en vertical cuando se pisan
      const puestos = [];
      fila.puntos
        .slice()
        .sort((a, b) => a.x - b.x)
        .forEach(function (p) {
          const px = x(p.x);
          const choca = (dy) => puestos.some((q) => Math.hypot(q.px - px, q.dy - dy) < 2 * R + 1);
          let dy = 0;
          let k = 0;
          while (choca(dy) && k < 4) {
            k++;
            dy = (k % 2 ? -1 : 1) * Math.ceil(k / 2) * paso;
          }
          puestos.push({ px: px, dy: dy, p: p });
        });
      puestos.forEach((q) => todos.push({ x: q.px, y: yc + q.dy, p: q.p }));

      // corchete: lo que se mueve una nota al volver a sortear los partidos
      if (fila.corchete) {
        const largo = x(c.dominio[0] + fila.corchete) - x(c.dominio[0]);
        const yb = y0 + altoFila - 7;
        capa.append("path").attr("class", "g-corchete").attr("d", "M" + mi + "," + (yb - 4) + "V" + yb + "H" + (mi + largo) + "V" + (yb - 4));
        capa.append("text").attr("class", "g-referencia-texto").attr("x", mi + largo + 7).attr("y", yb + 2).text(Math.round(fila.corchete) + (i === 0 ? " rating points" : " points"));
      }
    });
    capa.selectAll("circle.p").data(todos).join("circle").attr("class", (d) => "p g-punto " + (d.p.lleno ? "lleno" : "gris")).attr("cx", (d) => d.x).attr("cy", (d) => d.y).attr("r", R);
    // nombres: solo los que pide la figura
    todos
      .filter((d) => d.p.rotulo)
      .forEach(function (d) {
        const derecha = d.x < ancho - md - 96;
        capa.append("text").attr("class", "g-nombre").attr("x", d.x + (derecha ? 9 : -9)).attr("y", d.y - 9).attr("text-anchor", derecha ? "start" : "end").text(d.p.rotulo);
      });
    const zona = s.append("rect").attr("class", "g-captura").attr("x", 0).attr("y", 0).attr("width", ancho).attr("height", alto - mb + 6);
    capturar(s, zona, () => todos, { aviso: c.aviso, alClic: c.alClic, alcance: 30 });
  };

  // --- mancuerna: dos valores por fila -------------------------------------------------------
  g.mancuerna = function (lienzo, ancho, c) {
    const estrecho = ancho < 520;
    const mi = estrecho ? 6 : c.anchoEtiqueta || 196;
    const md = 62;
    const ms = 4;
    const mb = 32;
    const altoFila = estrecho ? 42 : 27;
    const altoGrupo = 32;
    let alto = ms + mb;
    c.grupos.forEach((grupo) => (alto += (grupo.nombre ? altoGrupo : 0) + grupo.filas.length * altoFila));
    const x = d3.scaleLinear().domain(c.dominio).range([mi, ancho - md]);
    const s = lienzoSvg(lienzo, ancho, alto, c.etiqueta);
    const marcas = x.ticks(c.marcas || (estrecho ? 4 : 6));
    s.append("g").attr("class", "g-rejilla").selectAll("line").data(marcas).join("line").attr("x1", (d) => x(d)).attr("x2", (d) => x(d)).attr("y1", ms).attr("y2", alto - mb);
    s.append("g").attr("class", "g-eje").selectAll("text").data(marcas).join("text").attr("x", (d) => x(d)).attr("y", alto - mb + 16).attr("text-anchor", "middle").text((d) => c.formatoEje(d));
    if (c.cero) s.append("line").attr("class", "g-base").attr("x1", x(0)).attr("x2", x(0)).attr("y1", ms).attr("y2", alto - mb);
    if (c.eje) s.append("text").attr("class", "g-titulo-eje").attr("x", ancho - md).attr("y", alto - 3).attr("text-anchor", "end").text(c.eje);
    let y = ms;
    c.grupos.forEach(function (grupo) {
      if (grupo.nombre) {
        s.append("text").attr("class", "g-grupo").attr("x", 0).attr("y", y + 21).text(grupo.nombre);
        y += altoGrupo;
      }
      grupo.filas.forEach(function (fila) {
        const ym = y + (estrecho ? 29 : 13);
        s.append("text").attr("class", "g-fila").attr("x", estrecho ? mi : 0).attr("y", estrecho ? y + 14 : ym + 4).text(fila.nombre);
        s.append("line").attr("class", "g-conector").attr("x1", x(fila.a)).attr("x2", x(fila.b)).attr("y1", ym).attr("y2", ym);
        s.append("circle").attr("class", "g-hueco").attr("cx", x(fila.a)).attr("cy", ym).attr("r", 4.5);
        s.append("circle").attr("class", "g-punto lleno").attr("cx", x(fila.b)).attr("cy", ym).attr("r", 5.2);
        s.append("text").attr("class", "g-valor").attr("x", ancho - md + 10).attr("y", ym + 4).text(c.formato(fila.b));
        const zona = s.append("rect").attr("class", "g-captura").attr("x", 0).attr("y", y).attr("width", ancho).attr("height", altoFila).attr("tabindex", 0).attr("role", "img").attr("aria-label", fila.nombre + ": " + c.nombreA + " " + c.formato(fila.a) + ", " + c.nombreB + " " + c.formato(fila.b));
        E.aviso.en(zona.node(), () => [E.h("b", { text: fila.nombre }), grupo.nombre ? E.h("span", { class: "sub", text: grupo.nombre }) : null, E.h("dl", null, E.h("dt", { text: c.nombreA }), E.h("dd", { text: c.formato(fila.a) }), E.h("dt", { text: c.nombreB }), E.h("dd", { text: c.formato(fila.b) }))]);
        y += altoFila;
      });
    });
  };

  // --- barras horizontales, una o varias por fila --------------------------------------------
  g.barras = function (lienzo, ancho, c) {
    const estrecho = ancho < 480;
    const mi = estrecho ? 6 : c.anchoEtiqueta || 176;
    const md = 58;
    const ms = 4;
    const mb = c.sinEje ? 6 : 30;
    const grosor = c.grosor || 12;
    const hueco = 3;
    const porFila = d3.max(c.filas, (fila) => fila.barras.length);
    const altoBarras = porFila * grosor + (porFila - 1) * hueco;
    const altoFila = altoBarras + (estrecho ? 38 : 16);
    const alto = ms + c.filas.length * altoFila + mb;
    const x = d3.scaleLinear().domain(c.dominio).range([mi, ancho - md]);
    const s = lienzoSvg(lienzo, ancho, alto, c.etiqueta);
    if (!c.sinEje) {
      const marcas = x.ticks(estrecho ? 4 : 5);
      s.append("g").attr("class", "g-rejilla").selectAll("line").data(marcas).join("line").attr("x1", (d) => x(d)).attr("x2", (d) => x(d)).attr("y1", ms).attr("y2", alto - mb);
      s.append("g").attr("class", "g-eje").selectAll("text").data(marcas).join("text").attr("x", (d) => x(d)).attr("y", alto - mb + 16).attr("text-anchor", "middle").text((d) => c.formatoEje(d));
    }
    s.append("line").attr("class", "g-base").attr("x1", x(c.dominio[0])).attr("x2", x(c.dominio[0])).attr("y1", ms).attr("y2", alto - mb);
    c.filas.forEach(function (fila, i) {
      const y0 = ms + i * altoFila;
      const yb = y0 + (estrecho ? 25 : 8);
      const rotulo = s.append("text").attr("class", "g-fila").attr("x", estrecho ? mi : 0).attr("y", estrecho ? y0 + 14 : yb + altoBarras / 2 + 4).text(fila.nombre);
      if (fila.sub) rotulo.append("tspan").attr("class", "g-fila-sub").attr("dx", 8).text(fila.sub);
      fila.barras.forEach(function (b, k) {
        const y = yb + k * (grosor + hueco);
        const largo = x(b.v) - x(c.dominio[0]);
        const marca = s.append("path").attr("class", "g-barra" + (b.acento ? " acento" : "")).attr("d", barra(x(c.dominio[0]), y, 0, grosor));
        if (b.color) marca.style("fill", b.color);
        if (E.reducir) marca.attr("d", barra(x(c.dominio[0]), y, largo, grosor));
        else marca.transition().duration(700).delay(i * 40).ease(d3.easeCubicOut).attrTween("d", () => (t) => barra(x(c.dominio[0]), y, largo * t, grosor));
        s.append("text").attr("class", "g-valor").attr("x", x(b.v) + 7).attr("y", y + grosor / 2 + 4).text(c.formato(b.v));
      });
      const zona = s.append("rect").attr("class", "g-captura").attr("x", 0).attr("y", y0).attr("width", ancho).attr("height", altoFila);
      if (c.aviso) E.aviso.en(zona.node(), () => c.aviso(fila));
      if (c.alClic) zona.classed("mano", true).on("click", () => (E.aviso.ocultar(), c.alClic(fila)));
    });
  };

  // --- intervalos: un valor con su margen por fila --------------------------------------------
  g.intervalos = function (lienzo, ancho, c) {
    const estrecho = ancho < 460;
    const mi = estrecho ? 132 : 184;
    const md = 18;
    const ms = 20;
    const mb = 34;
    const altoFila = 23;
    const alto = ms + c.filas.length * altoFila + mb;
    const extremos = [d3.min(c.filas, (d) => d.v - d.m), d3.max(c.filas, (d) => d.v + d.m)];
    const x = d3.scaleLinear().domain(extremos).nice().range([mi, ancho - md]);
    const s = lienzoSvg(lienzo, ancho, alto, c.etiqueta);
    const marcas = x.ticks(estrecho ? 5 : 8);
    s.append("g").attr("class", "g-rejilla").selectAll("line").data(marcas).join("line").attr("x1", (d) => x(d)).attr("x2", (d) => x(d)).attr("y1", ms).attr("y2", alto - mb);
    s.append("g").attr("class", "g-eje").selectAll("text").data(marcas).join("text").attr("x", (d) => x(d)).attr("y", alto - mb + 16).attr("text-anchor", "middle").text((d) => (d > 0 ? "+" : "") + d);
    s.append("text").attr("class", "g-titulo-eje").attr("x", ancho - md).attr("y", alto - 3).attr("text-anchor", "end").text(c.eje);
    s.append("line").attr("class", "g-referencia").attr("x1", x(0)).attr("x2", x(0)).attr("y1", ms - 6).attr("y2", alto - mb);
    s.append("text").attr("class", "g-referencia-texto").attr("x", x(0) + 6).attr("y", ms - 8).text(c.referencia);
    c.filas.forEach(function (fila, i) {
      const y = ms + i * altoFila + altoFila / 2;
      s.append("text").attr("class", "g-fila-sub").attr("x", 0).attr("y", y + 4).text(fila.orden);
      s.append("text").attr("class", "g-fila").attr("x", 24).attr("y", y + 4).text(estrecho ? fila.corto : fila.nombre);
      s.append("line").attr("class", "g-conector").attr("x1", x(fila.v - fila.m)).attr("x2", x(fila.v + fila.m)).attr("y1", y).attr("y2", y);
      s.append("circle").attr("class", "g-punto lleno").attr("cx", x(fila.v)).attr("cy", y).attr("r", 4.6);
      const zona = s.append("rect").attr("class", "g-captura mano").attr("x", 0).attr("y", y - altoFila / 2).attr("width", ancho).attr("height", altoFila);
      E.aviso.en(zona.node(), () => c.aviso(fila));
      if (c.alClic) zona.on("click", () => c.alClic(fila));
    });
  };

  // --- dispersion, con zoom ------------------------------------------------------------------
  g.dispersion = function (lienzo, ancho, c) {
    const alto = Math.round(Math.min(c.altoMaximo || 540, Math.max(320, ancho * 0.6)));
    const m = { i: 54, d: 18, s: 14, b: 46 };
    const id = "recorte-" + ++serie;
    const dominio = function (eje, clave) {
      if (eje.dominio) return eje.dominio;
      const e = d3.extent(c.puntos, (p) => p[clave]);
      if (eje.log) return [e[0] / 1.35, e[1] * 1.35];
      const holgura = (e[1] - e[0] || 1) * 0.07;
      return [e[0] - holgura, e[1] + holgura];
    };
    const escala = (eje, clave, rango) => (eje.log ? d3.scaleLog() : d3.scaleLinear()).domain(dominio(eje, clave)).range(rango);
    const x0 = escala(c.ejeX, "x", [m.i, ancho - m.d]);
    const y0 = escala(c.ejeY, "y", [alto - m.b, m.s]);
    let x = x0;
    let y = y0;
    const s = lienzoSvg(lienzo, ancho, alto, c.etiqueta);
    s.append("clipPath").attr("id", id).append("rect").attr("x", m.i).attr("y", m.s).attr("width", ancho - m.i - m.d).attr("height", alto - m.s - m.b);
    const rejilla = s.append("g").attr("class", "g-rejilla");
    const ejes = s.append("g").attr("class", "g-eje");
    s.append("line").attr("class", "g-base").attr("x1", m.i).attr("x2", ancho - m.d).attr("y1", alto - m.b).attr("y2", alto - m.b);
    s.append("line").attr("class", "g-base").attr("x1", m.i).attr("x2", m.i).attr("y1", m.s).attr("y2", alto - m.b);
    s.append("text").attr("class", "g-titulo-eje").attr("x", ancho - m.d).attr("y", alto - 6).attr("text-anchor", "end").text(c.ejeX.titulo);
    s.append("text").attr("class", "g-titulo-eje").attr("x", m.i).attr("y", m.s - 3).attr("text-anchor", "start").text(c.ejeY.titulo);
    const dentro = s.append("g").attr("clip-path", "url(#" + id + ")");
    const referencia = c.referencia ? dentro.append("path").attr("class", "g-referencia") : null;
    const R = 5;
    const puntos = dentro.selectAll("circle").data(c.puntos).join("circle").attr("class", (d) => "g-punto " + (d.lleno ? "lleno" : "gris")).attr("r", R);
    const nombres = dentro.append("g");
    const visibles = [];

    function pintar() {
      const enLog = (escala_) => [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500].filter((v) => v >= escala_.domain()[0] && v <= escala_.domain()[1]);
      const mx = c.ejeX.log ? enLog(x) : x.ticks(ancho < 520 ? 5 : 8);
      const my = c.ejeY.log ? enLog(y) : y.ticks(6);
      rejilla.selectAll("line.v").data(mx).join("line").attr("class", "v").attr("x1", (d) => x(d)).attr("x2", (d) => x(d)).attr("y1", m.s).attr("y2", alto - m.b);
      rejilla.selectAll("line.h").data(my).join("line").attr("class", "h").attr("y1", (d) => y(d)).attr("y2", (d) => y(d)).attr("x1", m.i).attr("x2", ancho - m.d);
      ejes.selectAll("text.v").data(mx).join("text").attr("class", "v").attr("x", (d) => x(d)).attr("y", alto - m.b + 16).attr("text-anchor", "middle").text((d) => c.ejeX.formato(d));
      ejes.selectAll("text.h").data(my).join("text").attr("class", "h").attr("x", m.i - 8).attr("y", (d) => y(d) + 4).attr("text-anchor", "end").text((d) => c.ejeY.formato(d));
      puntos.attr("cx", (d) => x(d.x)).attr("cy", (d) => y(d.y));
      visibles.length = 0;
      c.puntos.forEach((p) => {
        const px = x(p.x);
        const py = y(p.y);
        if (px >= m.i && px <= ancho - m.d && py >= m.s && py <= alto - m.b) visibles.push({ x: px, y: py, p: p });
      });
      if (referencia) {
        const dx = x.domain();
        referencia.attr("d", "M" + x(dx[0]) + "," + y(c.referencia.fn(dx[0])) + "L" + x(dx[1]) + "," + y(c.referencia.fn(dx[1])));
      }
      // nombres de los que mas pesan, sin pisarse
      nombres.selectAll("*").remove();
      const cajas = [];
      visibles
        .filter((v) => v.p.rotulo)
        .sort((a, b) => b.p.peso - a.p.peso)
        .slice(0, c.rotulos || 10)
        .forEach(function (v) {
          const largo = v.p.rotulo.length * 6.6 + 8;
          const derecha = v.x + largo + 10 < ancho - m.d;
          const caja = { x0: derecha ? v.x + 7 : v.x - 7 - largo, x1: derecha ? v.x + 7 + largo : v.x - 7, y0: v.y - 16, y1: v.y + 2 };
          if (cajas.some((o) => caja.x0 < o.x1 && caja.x1 > o.x0 && caja.y0 < o.y1 && caja.y1 > o.y0)) return;
          if (visibles.some((o) => o !== v && o.x > caja.x0 - R && o.x < caja.x1 + R && o.y > caja.y0 - R && o.y < caja.y1 + R)) return;
          cajas.push(caja);
          nombres.append("text").attr("class", "g-nombre").attr("x", derecha ? v.x + 8 : v.x - 8).attr("y", v.y - 5).attr("text-anchor", derecha ? "start" : "end").text(v.p.rotulo);
        });
    }

    const zona = s.append("rect").attr("class", "g-captura").attr("x", m.i).attr("y", m.s).attr("width", ancho - m.i - m.d).attr("height", alto - m.s - m.b);
    capturar(s, zona, () => visibles, { aviso: c.aviso, alClic: c.alClic, alcance: 32 });
    let k = 1;
    const zoom = d3
      .zoom()
      .scaleExtent([1, 14])
      .extent([[m.i, m.s], [ancho - m.d, alto - m.b]])
      .translateExtent([[m.i, m.s], [ancho - m.d, alto - m.b]])
      // la rueda sola desplaza la pagina: para acercar hace falta Ctrl (o pellizcar)
      .filter((e) => (e.type === "wheel" ? e.ctrlKey : e.type.startsWith("touch") ? e.touches.length > 1 || k > 1 : !e.button))
      .on("zoom", function (e) {
        k = e.transform.k;
        x = e.transform.rescaleX(x0);
        y = e.transform.rescaleY(y0);
        pintar();
      });
    zona.call(zoom).on("dblclick.zoom", null);
    pintar();
    const mover = (accion) => (E.reducir ? zona : zona.transition().duration(350)).call(accion);
    return {
      volver: () => mover((sel) => zoom.transform(sel, d3.zoomIdentity)),
      acercar: (factor) => mover((sel) => zoom.scaleBy(sel, factor)),
    };
  };

  // --- radar: percentiles de las estadisticas de una plantilla --------------------------------
  g.radar = function (lienzo, ancho, c) {
    const n = c.ejes.length;
    const estrecho = ancho < 430;
    const lado = Math.min(ancho, 620);
    const margen = estrecho ? 34 : ancho < 520 ? 84 : 92;
    const alto = lado - (estrecho ? 0 : 60);
    const cx = ancho / 2;
    const cy = alto / 2;
    const angulo = (i) => (i / n) * 2 * Math.PI - Math.PI / 2;
    const sinContar = (i) => (c.sinContar ? c.sinContar(i) : null);
    // el nombre de cada eje, partido en dos lineas si es largo, y la nota de si no cuenta
    const rotulos = c.ejes.map(function (eje, i) {
      const palabras = eje.nombre.split(" ");
      let lineas = [eje.nombre];
      if (eje.nombre.length > 12 && palabras.length > 1) {
        let corte = 1;
        let mejor = Infinity;
        for (let k = 1; k < palabras.length; k++) {
          const diferencia = Math.abs(palabras.slice(0, k).join(" ").length - eje.nombre.length / 2);
          if (diferencia < mejor) {
            mejor = diferencia;
            corte = k;
          }
        }
        lineas = [palabras.slice(0, corte).join(" "), palabras.slice(corte).join(" ")];
      }
      const nota = sinContar(i);
      return { lineas: nota ? lineas.concat([nota]) : lineas, nota: nota };
    });
    // el radio deja sitio a los nombres a los lados: 6,9 px por caracter (letra monoespaciada de 11,5 px)
    let R = lado / 2 - margen;
    if (!estrecho) {
      rotulos.forEach(function (r, i) {
        const coseno = Math.abs(Math.cos(angulo(i)));
        if (coseno < 0.05) return;
        const anchoRotulo = 6.9 * Math.max.apply(null, r.lineas.map((l) => l.length));
        const ocupa = coseno < 0.25 ? anchoRotulo / 2 : anchoRotulo;
        R = Math.min(R, (ancho / 2 - 6 - ocupa) / coseno - 18);
      });
      R = Math.max(R, 80);
    }
    const punto = (i, v) => [cx + Math.cos(angulo(i)) * R * (v / 100), cy + Math.sin(angulo(i)) * R * (v / 100)];
    const s = lienzoSvg(lienzo, ancho, alto, c.etiqueta);
    [25, 75, 100].forEach((v) => s.append("circle").attr("class", "g-anillo").attr("cx", cx).attr("cy", cy).attr("r", (R * v) / 100));
    s.append("circle").attr("class", "g-referencia").attr("cx", cx).attr("cy", cy).attr("r", R / 2);
    s.append("text").attr("class", "g-referencia-texto").attr("x", cx + 5).attr("y", cy - R / 2 + 13).text("50");
    s.append("text").attr("class", "g-referencia-texto").attr("x", cx + 5).attr("y", cy - R + 13).text("100");
    const radios = s.append("g").selectAll("line").data(c.ejes).join("line").attr("class", (d, i) => "g-radio" + (sinContar(i) ? " sin-contar" : "")).attr("x1", cx).attr("y1", cy).attr("x2", (d, i) => punto(i, 100)[0]).attr("y2", (d, i) => punto(i, 100)[1]);
    // arco de cada bloque, por fuera
    const tonos = ["#aeb6b2", "#5d676c"];
    let desde = 0;
    c.bloques.forEach(function (bloque, b) {
      const cuantos = c.ejes.filter((e) => e.bloque === b).length;
      const a0 = angulo(desde) - Math.PI / n + 0.03;
      const a1 = angulo(desde + cuantos - 1) + Math.PI / n - 0.03;
      const r = R + 7;
      const arco = d3.arc()({ innerRadius: r, outerRadius: r, startAngle: a0 + Math.PI / 2, endAngle: a1 + Math.PI / 2 });
      s.append("path").attr("class", "g-arco").attr("d", arco).attr("transform", "translate(" + cx + "," + cy + ")").attr("stroke", tonos[b % 2]);
      desde += cuantos;
    });
    // nombres de los ejes (numeros en pantallas estrechas; la tabla de al lado los repite)
    c.ejes.forEach(function (eje, i) {
      const a = angulo(i);
      const r = R + (estrecho ? 17 : 18);
      const px = cx + Math.cos(a) * r;
      const py = cy + Math.sin(a) * r;
      const ancla = Math.abs(Math.cos(a)) < 0.25 ? "middle" : Math.cos(a) > 0 ? "start" : "end";
      const texto = s.append("text").attr("class", "g-texto").attr("text-anchor", ancla).attr("fill", null).style("fill", "var(--tinta-2)");
      if (estrecho) {
        texto.attr("x", px).attr("y", py + 4).text(i + 1 + (sinContar(i) ? "*" : ""));
        return;
      }
      const rotulo = rotulos[i];
      const arriba = Math.sin(a) < -0.3;
      const yBase = py + 4 - (arriba ? 13 * (rotulo.lineas.length - 1) : 0);
      rotulo.lineas.forEach(function (linea, k) {
        const tspan = texto.append("tspan").attr("x", px).attr("y", yBase + 13 * k).text(linea);
        if (rotulo.nota && k === rotulo.lineas.length - 1) tspan.attr("class", "g-texto-nota");
      });
    });
    // series: las estadisticas que cuentan se unen con linea continua y relleno. Una que no
    // cuenta pero tiene valor (`fuera`: el percentil que tendria) va con punto hueco y linea
    // discontinua, sin relleno; sin valor, deja un hueco
    const hay = (v) => v !== null && v !== undefined;
    c.series.forEach(function (serie_) {
      const capa = s.append("g");
      const fuera = serie_.fuera || [];
      const valor = (i) => (hay(serie_.valores[i]) ? serie_.valores[i] : hay(fuera[i]) ? fuera[i] : null);
      for (let i = 0; i < n; i++) {
        const j = (i + 1) % n;
        const a = valor(i);
        const b = valor(j);
        if (a === null || b === null) continue;
        const pa = punto(i, a);
        const pb = punto(j, b);
        const cuentan = hay(serie_.valores[i]) && hay(serie_.valores[j]);
        if (cuentan) capa.append("path").attr("d", "M" + cx + "," + cy + "L" + pa + "L" + pb + "Z").attr("fill", serie_.color).attr("fill-opacity", 0.1);
        const linea = capa.append("line").attr("x1", pa[0]).attr("y1", pa[1]).attr("x2", pb[0]).attr("y2", pb[1]).attr("stroke", serie_.color).attr("stroke-width", 2).attr("stroke-linecap", "round");
        if (!cuentan) linea.attr("stroke-dasharray", "2 5").attr("stroke-opacity", 0.85);
      }
      for (let i = 0; i < n; i++) {
        const v = valor(i);
        if (v === null) continue;
        const p = punto(i, v);
        const circulo = capa.append("circle").attr("class", "g-punto").attr("cx", p[0]).attr("cy", p[1]).attr("r", 4);
        if (hay(serie_.valores[i])) circulo.attr("fill", serie_.color);
        else circulo.attr("class", "g-punto g-punto-fuera").attr("r", 4.5).style("fill", "var(--fondo)").style("stroke", serie_.color);
      }
    });
    // el puntero elige el eje mas cercano en angulo
    const zona = s.append("circle").attr("class", "g-captura").attr("cx", cx).attr("cy", cy).attr("r", R + 40);
    const elegir = function (evento) {
      const p = d3.pointer(evento);
      let a = Math.atan2(p[1] - cy, p[0] - cx) + Math.PI / 2;
      if (a < 0) a += 2 * Math.PI;
      const i = Math.round((a / (2 * Math.PI)) * n) % n;
      radios.classed("activo", (d, k) => k === i);
      E.aviso.mostrar(evento.clientX, evento.clientY, c.aviso(i));
    };
    zona.on("pointermove", elegir).on("pointerdown", elegir).on("pointerleave", function () {
      radios.classed("activo", false);
      E.aviso.ocultar();
    });
  };

  // --- distribuciones: un panel por categoria -------------------------------------------------
  g.paneles = function (lienzo, ancho, c) {
    E.vaciar(lienzo);
    const caja = E.h("div", { class: "paneles" });
    lienzo.appendChild(caja);
    const tramos = d3.range(0, 100, 10);
    const cuentas = c.paneles.map((panel) => tramos.map((t) => panel.valores.filter((v) => v.v >= t && (v.v < t + 10 || (t === 90 && v.v <= 100)))));
    const maximo = d3.max(cuentas, (lista) => d3.max(lista, (tramo) => tramo.length));
    c.paneles.forEach(function (panel, i) {
      const nodo = E.h("div", { class: "panel" }, E.h("h4", { text: panel.nombre }), E.h("p", { text: panel.sub }), E.h("div", { class: "lienzo" }));
      caja.appendChild(nodo);
      const w = nodo.clientWidth || 260;
      const h = 132;
      const m = { i: 22, d: 6, s: 14, b: 22 };
      const x = d3.scaleLinear().domain([0, 100]).range([m.i, w - m.d]);
      const y = d3.scaleLinear().domain([0, maximo]).range([h - m.b, m.s]);
      const s = lienzoSvg(nodo.querySelector(".lienzo"), w, h, "Distribution of ratings: " + panel.nombre);
      const my = y.ticks(3);
      s.append("g").attr("class", "g-rejilla").selectAll("line").data(my).join("line").attr("x1", m.i).attr("x2", w - m.d).attr("y1", (d) => y(d)).attr("y2", (d) => y(d));
      s.append("g").attr("class", "g-eje").selectAll("text.h").data(my).join("text").attr("class", "h").attr("x", m.i - 6).attr("y", (d) => y(d) + 4).attr("text-anchor", "end").text((d) => d);
      s.append("g").attr("class", "g-eje").selectAll("text.v").data([0, 50, 100]).join("text").attr("class", "v").attr("x", (d) => x(d)).attr("y", h - m.b + 15).attr("text-anchor", "middle").text((d) => d);
      s.append("line").attr("class", "g-base").attr("x1", m.i).attr("x2", w - m.d).attr("y1", y(0)).attr("y2", y(0));
      const anchoBarra = Math.min(24, x(10) - x(0) - 2);
      cuentas[i].forEach(function (tramo, k) {
        if (!tramo.length) return;
        const bx = x(tramos[k] + 5) - anchoBarra / 2;
        const tope = y(tramo.length);
        const r = Math.min(2, (y(0) - tope) / 2);
        s.append("path").attr("class", "g-barra acento").attr("d", "M" + bx + "," + y(0) + "V" + (tope + r) + "a" + r + "," + r + " 0 0 1 " + r + "," + -r + "h" + (anchoBarra - 2 * r) + "a" + r + "," + r + " 0 0 1 " + r + "," + r + "V" + y(0) + "z");
        const zona = s.append("rect").attr("class", "g-captura").attr("x", x(tramos[k])).attr("y", m.s).attr("width", x(10) - x(0)).attr("height", h - m.s - m.b).attr("tabindex", 0).attr("role", "img").attr("aria-label", tramos[k] + " to " + (tramos[k] + 10) + ": " + tramo.length + " players");
        E.aviso.en(zona.node(), () => c.aviso(panel, tramos[k], tramo));
      });
      s.append("line").attr("class", "g-referencia").attr("x1", x(panel.mediana)).attr("x2", x(panel.mediana)).attr("y1", m.s - 4).attr("y2", y(0));
    });
  };
})();
