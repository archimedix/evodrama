/* EvoDrama — piccoli gesti: menu, comparse, filtro delle città, ricerca dei relatori. Il sito funziona anche senza. */
(function () {
  "use strict";
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  // menu a tutto schermo sui telefoni: si chiude con Esc e quando si sceglie una voce
  var check = $(".m-check");
  if (check) {
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") check.checked = false; });
    $$(".menu a").forEach(function (a) { a.addEventListener("click", function () { check.checked = false; }); });
  }

  // comparsa allo scorrimento
  var daMostrare = $$(".capo, .tessere li, .ingressi li, .locandina, .scheda, .elenco li, .notizia, .catalogo li, .giorno");
  if ("IntersectionObserver" in window && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
    var io = new IntersectionObserver(function (voci) {
      var n = 0;
      voci.forEach(function (v) {
        // quello che è già sopra la finestra (si arriva da un'àncora) compare subito
        if (!v.isIntersecting && v.boundingClientRect.bottom > 0) return;
        v.target.style.setProperty("--ritardo", v.isIntersecting ? Math.min(n++ * 0.04, 0.2) + "s" : "0s");
        v.target.classList.add("visto");
        io.unobserve(v.target);
        // finita la comparsa le classi si tolgono, così tornano a valere gli effetti al passaggio del mouse
        var el = v.target;
        var fine = function (e) {
          if (e.target !== el) return;
          el.classList.remove("appare", "visto");
          el.removeEventListener("transitionend", fine);
        };
        el.addEventListener("transitionend", fine);
      });
    }, { rootMargin: "0px 0px -6% 0px" });
    daMostrare.concat($$(".appare")).forEach(function (el) { el.classList.add("appare"); io.observe(el); });
  }

  // filtro per città nella pagina iniziale
  var filtri = $$(".filtri button");
  filtri.forEach(function (b) {
    b.addEventListener("click", function () {
      var citta = b.getAttribute("data-filtro");
      filtri.forEach(function (x) { x.classList.toggle("attivo", x === b); x.setAttribute("aria-pressed", x === b); });
      $$(".tessere li").forEach(function (li) {
        li.classList.toggle("spento", !!citta && li.getAttribute("data-citta") !== citta);
      });
    });
  });

  // giorno attivo nel programma del convegno
  var giorni = $$(".giorno, .saggio");
  var linkGiorni = $$(".giorni-nav a");
  if (giorni.length && "IntersectionObserver" in window) {
    var oss = new IntersectionObserver(function (voci) {
      voci.forEach(function (v) {
        if (!v.isIntersecting) return;
        linkGiorni.forEach(function (a) {
          var attivo = a.getAttribute("href") === "#" + v.target.id;
          a.classList.toggle("attivo", attivo);
          if (attivo && a.parentNode.scrollWidth > a.parentNode.clientWidth) {
            a.parentNode.scrollTo({ left: a.offsetLeft - 20, behavior: "smooth" });
          }
        });
      });
    }, { rootMargin: "-25% 0px -65% 0px" });
    giorni.forEach(function (g) { oss.observe(g); });
  }

  // ricerca tra i relatori
  var campo = $("#cerca");
  if (campo) {
    var persone = $$(".persona");
    var esito = $(".esito");
    var senzaAccenti = function (s) { return s.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, ""); };
    var cerca = function () {
      var q = senzaAccenti(campo.value.trim());
      var parole = q.split(/\s+/).filter(Boolean);
      var trovati = 0;
      persone.forEach(function (p) {
        var k = p.getAttribute("data-k");
        var ok = parole.every(function (w) { return k.indexOf(w) !== -1; });
        p.hidden = !ok;
        if (ok) trovati++;
      });
      $$(".lettera").forEach(function (l) { l.hidden = !$(".persona:not([hidden])", l); });
      esito.textContent = q ? (trovati === 1 ? "1 nome" : trovati + " nomi") : "";
    };
    campo.addEventListener("input", cerca);
  }
})();
