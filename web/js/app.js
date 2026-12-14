/* Arranque: construye las secciones, la navegacion (seccion activa, avance, menu en
   pantallas pequenas), los contadores y las direcciones de las fichas (#player-<id>). */
(function () {
  "use strict";

  const E = window.E24;
  if (!E || !E.D) return;

  const cabecera = document.querySelector(".cabecera");
  const navegacion = E.id("navegacion");
  const boton = document.querySelector(".menu-boton");
  const avance = document.querySelector(".avance");
  const enlaces = Array.from(navegacion.querySelectorAll("a"));
  const secciones = enlaces.map((a) => document.querySelector(a.getAttribute("href"))).filter(Boolean);

  // --- menu en pantallas pequenas -------------------------------------------------------------
  function menu(abierto) {
    navegacion.classList.toggle("abierta", abierto);
    boton.setAttribute("aria-expanded", abierto ? "true" : "false");
    boton.textContent = abierto ? "Close" : "Menu";
    document.body.style.overflow = abierto ? "hidden" : "";
  }
  boton.addEventListener("click", () => menu(!navegacion.classList.contains("abierta")));
  navegacion.addEventListener("click", (e) => e.target.closest("a") && menu(false));
  document.addEventListener("keydown", (e) => e.key === "Escape" && navegacion.classList.contains("abierta") && menu(false));

  // --- seccion activa y avance de la lectura --------------------------------------------------
  let pendiente = false;
  function alDesplazar() {
    pendiente = false;
    const total = document.documentElement.scrollHeight - window.innerHeight;
    avance.style.transform = "scaleX(" + (total > 0 ? Math.min(1, window.scrollY / total) : 0) + ")";
    const linea = window.scrollY + cabecera.offsetHeight + window.innerHeight * 0.3;
    let activa = null;
    secciones.forEach((s) => {
      if (s.offsetTop <= linea) activa = s.id;
    });
    if (activa !== E.seccionActual) {
      E.seccionActual = activa;
      enlaces.forEach((a) => (a.getAttribute("href") === "#" + activa ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current")));
    }
  }
  window.addEventListener(
    "scroll",
    function () {
      if (pendiente) return;
      pendiente = true;
      requestAnimationFrame(alDesplazar);
    },
    { passive: true }
  );

  // --- construir ------------------------------------------------------------------------------
  E.secciones();
  E.ranking();
  E.once();
  E.comparar.iniciar();
  E.analisis();
  E.revelar();
  document.querySelectorAll("[data-contar]").forEach((nodo) => E.alVer(nodo, () => E.contar(nodo)));
  alDesplazar();

  // --- direcciones de las fichas --------------------------------------------------------------
  function segunLaDireccion() {
    const ficha = /^#player-(\d+)$/.exec(location.hash);
    if (ficha) {
      if (!E.abrirFicha(ficha[1], { sinDireccion: true })) history.replaceState(null, "", location.pathname + location.search);
    } else {
      E.cerrarFicha();
    }
  }
  window.addEventListener("hashchange", segunLaDireccion);
  segunLaDireccion();
})();
