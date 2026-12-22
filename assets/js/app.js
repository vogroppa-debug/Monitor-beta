/* app.js — navegación, menú responsive y cambio de tema (claro/oscuro). */
(function () {
  "use strict";

  /* ---- Tema claro/oscuro ---- */
  var root = document.documentElement;
  function currentTheme() {
    var t = root.getAttribute("data-theme");
    if (t) return t;
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  var toggle = document.querySelector(".theme-toggle");
  if (toggle) {
    toggle.addEventListener("click", function () {
      var next = currentTheme() === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("cess-theme", next); } catch (e) {}
      window.dispatchEvent(new CustomEvent("cess-theme-change", { detail: { theme: next } }));
    });
  }
  // Si el usuario está en modo automático y cambia el SO, avisar a los gráficos.
  if (window.matchMedia) {
    window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function () {
      if (!root.getAttribute("data-theme")) {
        window.dispatchEvent(new CustomEvent("cess-theme-change", { detail: { theme: currentTheme() } }));
      }
    });
  }

  /* ---- Menú móvil ---- */
  var navToggle = document.querySelector(".nav-toggle");
  var mainnav = document.getElementById("mainnav");
  if (navToggle && mainnav) {
    navToggle.addEventListener("click", function () {
      var open = mainnav.classList.toggle("open");
      navToggle.setAttribute("aria-expanded", String(open));
    });
  }

  /* ---- Dropdown de "Temas" ---- */
  document.querySelectorAll(".navgroup").forEach(function (g) {
    var btn = g.querySelector(".navgroup-btn");
    if (!btn) return;
    btn.addEventListener("click", function (e) {
      e.stopPropagation();
      var open = g.classList.toggle("open");
      btn.setAttribute("aria-expanded", String(open));
    });
  });
  document.addEventListener("click", function (e) {
    document.querySelectorAll(".navgroup.open").forEach(function (g) {
      if (!g.contains(e.target)) {
        g.classList.remove("open");
        var b = g.querySelector(".navgroup-btn");
        if (b) b.setAttribute("aria-expanded", "false");
      }
    });
  });

  /* ---- Tabla de indicadores: subejes desplegables (portada) ---- */
  var tbodies = Array.prototype.filter.call(document.querySelectorAll(".tabla-ind tbody"),
    function (tb) { return tb.querySelector(".subeje-toggle"); });
  if (tbodies.length) {
    // Los anchos se fijan con la tabla ENTERA, antes de cerrar nada. Si no, el navegador los
    // calcula con las filas visibles y cada subeje que se abre corre todas las columnas.
    document.querySelectorAll(".tabla-ind").forEach(function (t) {
      var total = t.getBoundingClientRect().width;
      if (!total) return;
      t.querySelectorAll("thead th").forEach(function (th) {
        th.style.width = (th.getBoundingClientRect().width / total * 100).toFixed(3) + "%";
      });
      t.style.minWidth = Math.round(total) + "px";
      t.style.tableLayout = "fixed";
    });
    var poner = function (tb, abierto) {
      tb.classList.toggle("sub-cerrado", !abierto);
      tb.querySelector(".subeje-toggle").setAttribute("aria-expanded", String(abierto));
    };
    tbodies.forEach(function (tb) {
      poner(tb, false);
      tb.querySelector(".subeje-toggle").addEventListener("click", function () {
        poner(tb, tb.classList.contains("sub-cerrado"));
      });
    });
    var acciones = document.querySelector(".tabla-ind-acciones");
    if (acciones) acciones.hidden = false;
    document.querySelectorAll("[data-tabla-accion]").forEach(function (b) {
      b.addEventListener("click", function () {
        var abrir = b.getAttribute("data-tabla-accion") === "abrir";
        tbodies.forEach(function (tb) { poner(tb, abrir); });
      });
    });
  }

  /* ---- Filtro de la Tabla de indicadores (portada): tres botones excluyentes ----
     «Indicadores estratégicos» (filas `data-estr`), «Base diagnóstica» (los priorizados,
     `data-prior`) y «Total indicadores». Va DESPUÉS del bloque de subejes: los anchos de
     columna ya quedaron fijados con la tabla entera. Por defecto, estratégicos; `?vista=base`
     o `?vista=total` en la dirección eligen otra (y `?priorizados=0`, el enlace viejo, el total). */
  var priorSec = document.getElementById("priorizados");
  var tablaSec = document.getElementById("tabla-indicadores");
  if (priorSec && tablaSec) {
    var vistaBtns = priorSec.querySelectorAll("[data-vista]");
    var priorFaltan = document.getElementById("priorizados-faltan");
    var ATTR = { estrategicos: "data-estr", base: "data-prior" };
    var CLASE = { estrategicos: "solo-estr", base: "solo-prior" };
    var disponibles = Array.prototype.map.call(vistaBtns, function (b) { return b.getAttribute("data-vista"); });
    var defecto = disponibles[0];
    var aplicarVista = function (vista, url) {
      if (disponibles.indexOf(vista) < 0) vista = defecto;
      var attr = ATTR[vista];                      // undefined = total
      tablaSec.classList.toggle("solo-estr", vista === "estrategicos");
      tablaSec.classList.toggle("solo-prior", vista === "base");
      vistaBtns.forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-vista") === vista)); });
      priorSec.querySelectorAll("[data-vista-descr]").forEach(function (d) { d.hidden = d.getAttribute("data-vista-descr") !== vista; });
      if (priorFaltan) priorFaltan.hidden = vista !== "base";
      tablaSec.querySelectorAll(".tabla-ind tbody").forEach(function (tb) {
        tb.classList.toggle("vista-sin", !!attr && !tb.querySelector("tr[" + attr + "]"));
        tb.querySelectorAll(".tipo-row").forEach(function (tr) {
          var n = tr.nextElementSibling, alguna = false;
          while (n && !n.classList.contains("tipo-row")) {
            if (attr && n.hasAttribute(attr)) { alguna = true; break; }
            n = n.nextElementSibling;
          }
          tr.classList.toggle("vista-sin", !!attr && !alguna);
        });
      });
      tablaSec.querySelectorAll(".tabla-ind-block").forEach(function (bl) {
        var c = bl.querySelector(".eje-count[data-total]");
        if (!c) return;
        var n = c.getAttribute(attr || "data-total");
        c.textContent = n;
        bl.hidden = !!attr && n === "0";
      });
      if (url && window.history && history.replaceState) {
        var u = new URL(location.href);
        u.searchParams.delete("priorizados");
        if (vista === defecto) u.searchParams.delete("vista"); else u.searchParams.set("vista", vista);
        history.replaceState(history.state, "", u.toString());
      }
    };
    priorSec.hidden = false;
    vistaBtns.forEach(function (b) {
      b.addEventListener("click", function () { aplicarVista(b.getAttribute("data-vista"), true); });
    });
    var q = new URLSearchParams(location.search);
    aplicarVista(q.get("vista") || (q.get("priorizados") === "0" ? "total" : defecto), false);
  }

  /* ---- Enlaces a un <details> (p. ej. el listado de indicadores del índice): lo abren ---- */
  function abrirDetalle(id) {
    var t = id && document.getElementById(id);
    if (t && t.tagName === "DETAILS") t.open = true;
  }
  document.addEventListener("click", function (ev) {
    var a = ev.target.closest && ev.target.closest('a[href^="#"]');
    if (a) abrirDetalle(a.getAttribute("href").slice(1));
  });
  // Entrando con el ancla en la dirección: el navegador salta antes de que se dibujen los
  // gráficos de arriba, que después empujan la página; se vuelve a llevar a la vista ya abierto.
  if (location.hash) {
    var idHash = decodeURIComponent(location.hash.slice(1));
    abrirDetalle(idHash);
    var dHash = document.getElementById(idHash);
    if (dHash && dHash.tagName === "DETAILS") {
      window.addEventListener("load", function () { dHash.scrollIntoView(); });
    }
  }

  /* ---- Filtro por eje del PDES (portada) ---- */
  var pills = document.querySelectorAll(".eje-pill");
  if (pills.length) {
    var blocks = document.querySelectorAll(".eje-block");
    pills.forEach(function (p) {
      p.addEventListener("click", function () {
        var sel = p.getAttribute("data-eje");
        pills.forEach(function (q) {
          var on = q === p;
          q.classList.toggle("is-active", on);
          q.setAttribute("aria-selected", String(on));
        });
        blocks.forEach(function (b) {
          b.hidden = !(sel === "all" || b.getAttribute("data-eje") === sel);
        });
      });
    });
  }

  /* ---- Menú lateral de la portada: resalta la sección visible ---- */
  var sideLinks = Array.prototype.slice.call(document.querySelectorAll(".side-menu a[href^='#']"));
  if (sideLinks.length) {
    var sideSecs = sideLinks.map(function (a) { return document.getElementById(a.getAttribute("href").slice(1)); });
    var ticking = false;
    var updateSide = function () {
      ticking = false;
      var active = -1, limit = window.innerHeight * 0.35;
      sideSecs.forEach(function (sec, i) {
        if (sec && !sec.hidden && sec.getBoundingClientRect().top <= limit) active = i;
      });
      sideLinks.forEach(function (a, i) {
        var on = i === active;
        a.classList.toggle("is-active", on);
        if (on) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current");
      });
    };
    window.addEventListener("scroll", function () {
      if (!ticking) { ticking = true; window.requestAnimationFrame(updateSide); }
    }, { passive: true });
    window.addEventListener("resize", updateSide);
    updateSide();
  }
})();
