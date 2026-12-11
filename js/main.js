/* ==========================================================================
   Portfolio — Ilyass EL GHZAOUI
   JavaScript natif : menu mobile, lien actif, fondu au défilement,
   fiches détaillées (modales <dialog>), lightbox et graphiques SVG.
   ========================================================================== */

(function () {
  "use strict";

  document.documentElement.classList.add("js");

  /* ---------- 1. Menu hamburger (mobile) ---------- */
  var header = document.querySelector(".site-header");
  var toggle = document.querySelector(".nav__toggle");
  var menu = document.getElementById("menu");

  function fermerMenu() {
    menu.classList.remove("is-open");
    toggle.setAttribute("aria-expanded", "false");
    toggle.setAttribute("aria-label", "Ouvrir le menu");
  }

  toggle.addEventListener("click", function () {
    var ouvert = menu.classList.toggle("is-open");
    toggle.setAttribute("aria-expanded", String(ouvert));
    toggle.setAttribute("aria-label", ouvert ? "Fermer le menu" : "Ouvrir le menu");
  });
  menu.querySelectorAll("a").forEach(function (lien) {
    lien.addEventListener("click", fermerMenu);
  });

  /* ---------- 2. Ombre de l'en-tête au défilement ---------- */
  function majEntete() {
    header.classList.toggle("is-scrolled", window.scrollY > 10);
  }
  window.addEventListener("scroll", majEntete, { passive: true });
  majEntete();

  /* ---------- 3. Lien du menu actif selon la section visible ---------- */
  var liensMenu = Array.prototype.slice.call(menu.querySelectorAll('a[href^="#"]'));
  var sections = liensMenu
    .map(function (l) { return document.querySelector(l.getAttribute("href")); })
    .filter(Boolean);

  if ("IntersectionObserver" in window) {
    var obsSections = new IntersectionObserver(function (entrees) {
      entrees.forEach(function (e) {
        if (e.isIntersecting) {
          liensMenu.forEach(function (l) {
            l.classList.toggle("is-active", l.getAttribute("href") === "#" + e.target.id);
          });
        }
      });
    }, { rootMargin: "-45% 0px -50% 0px" });
    sections.forEach(function (s) { obsSections.observe(s); });
  }

  /* ---------- 4. Fondu léger à l'apparition des blocs ---------- */
  var blocs = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window) {
    var obsReveal = new IntersectionObserver(function (entrees, obs) {
      entrees.forEach(function (e) {
        if (e.isIntersecting) {
          e.target.classList.add("is-visible");
          obs.unobserve(e.target);
        }
      });
    }, { threshold: 0.12 });
    blocs.forEach(function (b) { obsReveal.observe(b); });
  } else {
    blocs.forEach(function (b) { b.classList.add("is-visible"); });
  }

  /* ---------- 5. Fenêtres <dialog> : fiches détaillées + lightbox ---------- */
  function ouvrirDialog(d) {
    if (typeof d.showModal === "function") d.showModal();
    else d.setAttribute("open", "");
    document.body.classList.add("no-scroll");
  }
  function fermerDialog(d) {
    if (typeof d.close === "function") d.close();
    else { d.removeAttribute("open"); d.dispatchEvent(new Event("close")); }
  }
  function aucunDialogOuvert() {
    return !document.querySelector("dialog[open]");
  }

  var modales = document.querySelectorAll("dialog.modal");
  modales.forEach(function (m) {
    m.querySelector(".modal__close").addEventListener("click", function () { fermerDialog(m); });
    // Clic sur le fond (en dehors du contenu) = fermeture
    m.addEventListener("click", function (e) { if (e.target === m) fermerDialog(m); });
    m.addEventListener("close", function () {
      if (aucunDialogOuvert()) document.body.classList.remove("no-scroll");
      if (location.hash === "#" + m.id) history.replaceState(null, "", location.pathname + location.search);
    });
  });

  document.querySelectorAll("[data-modal]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var cible = document.getElementById(btn.getAttribute("data-modal"));
      if (!cible) return;
      // Si on ouvre une fiche depuis une autre fiche, on ferme la première
      var parent = btn.closest("dialog.modal");
      if (parent) fermerDialog(parent);
      ouvrirDialog(cible);
    });
  });

  // Lien direct vers une fiche : index.html#fiche-ocp
  if (location.hash.indexOf("#fiche-") === 0) {
    var ficheHash = document.querySelector(location.hash);
    if (ficheHash && ficheHash.tagName === "DIALOG") ouvrirDialog(ficheHash);
  }

  // Lightbox
  var lightbox = document.getElementById("lightbox");
  var lbImg = lightbox.querySelector(".lightbox__img");
  var lbCaption = lightbox.querySelector(".lightbox__caption");
  var lbClose = lightbox.querySelector(".lightbox__close");

  function ouvrirLightbox(img) {
    lbImg.src = img.currentSrc || img.src;
    lbImg.alt = img.alt;
    lbCaption.textContent = img.alt;
    ouvrirDialog(lightbox);
    lbClose.focus();
  }

  document.querySelectorAll("img.zoomable").forEach(function (img) {
    img.setAttribute("tabindex", "0");
    img.setAttribute("role", "button");
    img.setAttribute("aria-label", "Agrandir l'image : " + img.alt);
    img.addEventListener("click", function () { ouvrirLightbox(img); });
    img.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); ouvrirLightbox(img); }
    });
  });

  lbClose.addEventListener("click", function () { fermerDialog(lightbox); });
  lightbox.addEventListener("click", function (e) {
    if (e.target === lightbox || e.target.classList.contains("lightbox__figure")) fermerDialog(lightbox);
  });
  lightbox.addEventListener("close", function () {
    lbImg.removeAttribute("src");
    if (aucunDialogOuvert()) document.body.classList.remove("no-scroll");
  });

  // Échap : les <dialog> se ferment nativement ; sinon on ferme le menu mobile
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && aucunDialogOuvert() && menu.classList.contains("is-open")) {
      fermerMenu();
      toggle.focus();
    }
  });

  /* ---------- 6. Graphiques SVG (sans bibliothèque) ----------
     Données reprises uniquement des fiches de synthèse (03_experiences.md
     et 04_projets.md). Aucune donnée brute OCP n'est publiée. */

  var C = {
    accent: "#1f4e79",   // série principale
    estime: "#8fb0cf",   // valeur estimée (non mesurée)
    neutre: "#b9c3cd",   // référence / reste du parc
    texte: "#1d2733"
  };

  function fmt(n) {
    return String(n).replace(".", ",");
  }
  function esc(s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;");
  }
  function svg(w, h, contenu) {
    return '<svg viewBox="0 0 ' + w + " " + h + '" preserveAspectRatio="xMidYMid meet" aria-hidden="true" focusable="false">' + contenu + "</svg>";
  }
  function texte(x, y, s, attrs) {
    return '<text x="' + x + '" y="' + y + '" ' + (attrs || "") + ">" + esc(s) + "</text>";
  }

  // Barres horizontales : libellé au-dessus, valeur au bout de la barre
  function barresH(el, lignes, opts) {
    var W = 320, pasY = 44, barH = 14, haut = 6;
    var max = opts.max;
    var plotW = W - 80;
    var H = haut + lignes.length * pasY;
    var out = "";
    lignes.forEach(function (l, i) {
      var y = haut + i * pasY;
      var bw = Math.max(2, (l.valeur / max) * plotW);
      var tip = l.label + " : " + fmt(l.valeur) + " " + opts.unite + (l.estime ? " (estimation)" : "");
      out += '<g class="datum"><title>' + esc(tip) + "</title>";
      out += texte(0, y + 11, l.label, 'class="t-strong"');
      out += '<rect class="mark" x="0" y="' + (y + 17) + '" width="' + bw.toFixed(1) + '" height="' + barH + '" rx="3" fill="' + l.couleur + '"' +
        (l.estime ? ' stroke="' + C.accent + '" stroke-width="1" stroke-dasharray="3 2"' : "") + "/>";
      out += texte(bw + 6, y + 28, fmt(l.valeur) + " " + opts.unite, 'class="t-strong"');
      out += '<rect class="hit" x="0" y="' + y + '" width="' + W + '" height="' + pasY + '"/>';
      out += "</g>";
    });
    el.innerHTML = svg(W, H, out);
  }

  // Pareto : part du temps d'arrêt (barre 100 % empilée)
  function pareto(el) {
    var W = 320, H = 92, part = 23;
    var x1 = (part / 100) * W;
    var out = "";
    out += '<g class="datum"><title>Système d\'orientation : ~23 % du temps d\'arrêt du parc</title>' +
      '<rect class="mark" x="0" y="8" width="' + (x1 - 1).toFixed(1) + '" height="26" rx="3" fill="' + C.accent + '"/></g>';
    out += '<g class="datum"><title>Autres organes : ~77 % du temps d\'arrêt</title>' +
      '<rect class="mark" x="' + (x1 + 1).toFixed(1) + '" y="8" width="' + (W - x1 - 1).toFixed(1) + '" height="26" rx="3" fill="' + C.neutre + '"/></g>';
    out += '<line class="axis" x1="0" y1="40" x2="0" y2="48"/>';
    out += '<line class="axis" x1="' + x1.toFixed(1) + '" y1="40" x2="' + x1.toFixed(1) + '" y2="48"/>';
    out += texte(0, 64, "Système d'orientation", 'class="t-strong"');
    out += texte(0, 80, "≈ 23 % · sous-système prioritaire");
    out += texte(W, 64, "Autres organes du parc", 'class="t-strong" text-anchor="end"');
    out += texte(W, 80, "≈ 77 %", 'text-anchor="end"');
    el.innerHTML = svg(W, H, out);
  }

  // Barres divergentes autour de 0 (variation en %)
  function gains(el) {
    var lignes = [
      { label: "MTBF", valeur: 233 },
      { label: "MTTR", valeur: -40 },
      { label: "Arrêts orientation", valeur: -80 }
    ];
    var W = 320, labelW = 112, pasY = 34, haut = 4, barH = 16;
    var min = -100, max = 330;
    var plotW = W - labelW - 8;
    function x(v) { return labelW + ((v - min) / (max - min)) * plotW; }
    var x0 = x(0);
    var H = haut + lignes.length * pasY + 18;
    var out = '<line class="axis" x1="' + x0.toFixed(1) + '" y1="0" x2="' + x0.toFixed(1) + '" y2="' + (H - 16) + '"/>';
    lignes.forEach(function (l, i) {
      var y = haut + i * pasY + 6;
      var xa = Math.min(x0, x(l.valeur)), xb = Math.max(x0, x(l.valeur));
      var signe = l.valeur > 0 ? "+" : "−";
      var val = signe + Math.abs(l.valeur) + " %";
      out += '<g class="datum"><title>' + esc(l.label + " : " + val + " (estimation)") + "</title>";
      out += texte(0, y + 12, l.label, 'class="t-strong"');
      out += '<rect class="mark" x="' + xa.toFixed(1) + '" y="' + y + '" width="' + (xb - xa).toFixed(1) + '" height="' + barH + '" rx="3" fill="' + C.accent + '"/>';
      if (l.valeur > 0) out += texte(xb + 5, y + 12, val, 'class="t-strong"');
      else out += texte(x0 + 5, y + 12, val, 'class="t-strong"');
      out += '<rect class="hit" x="0" y="' + (y - 6) + '" width="' + W + '" height="' + pasY + '"/>';
      out += "</g>";
    });
    out += texte(x0, H - 2, "0", 'text-anchor="middle"');
    el.innerHTML = svg(W, H, out);
  }

  // Burndown chart : 40 → 24 → 11 → 0 story points sur 3 sprints
  function burndown(el) {
    var compact = el.getAttribute("data-compact") === "1";
    var reel = [40, 24, 11, 0];
    var etiquettes = compact ? ["Début", "S1", "S2", "S3"] : ["Début", "Sprint 1", "Sprint 2", "Sprint 3"];
    var W = 360, H = compact ? 200 : 220;
    var g = { l: 34, r: 14, t: 40, b: 38 };
    var pw = W - g.l - g.r, ph = H - g.t - g.b;
    function x(i) { return g.l + (i / 3) * pw; }
    function y(v) { return g.t + (1 - v / 40) * ph; }
    var out = "";

    // Grille et axe Y
    [0, 10, 20, 30, 40].forEach(function (v) {
      out += '<line class="' + (v === 0 ? "axis" : "grid") + '" x1="' + g.l + '" y1="' + y(v) + '" x2="' + (W - g.r) + '" y2="' + y(v) + '"/>';
      out += texte(g.l - 6, y(v) + 4, v, 'text-anchor="end"');
    });
    etiquettes.forEach(function (e, i) {
      out += texte(x(i), H - 8, e, 'text-anchor="middle"');
    });
    out += texte(0, 12, "Story points restants");

    // Légende (2 séries)
    var lx = W - g.r - 150;
    out += '<line x1="' + lx + '" y1="9" x2="' + (lx + 18) + '" y2="9" stroke="' + C.accent + '" stroke-width="2.5"/>';
    out += texte(lx + 23, 13, "Réel");
    out += '<line x1="' + (lx + 62) + '" y1="9" x2="' + (lx + 80) + '" y2="9" stroke="' + C.neutre + '" stroke-width="2" stroke-dasharray="5 4"/>';
    out += texte(lx + 85, 13, "Idéal");

    // Ligne idéale
    out += '<line x1="' + x(0) + '" y1="' + y(40) + '" x2="' + x(3) + '" y2="' + y(0) + '" stroke="' + C.neutre + '" stroke-width="2" stroke-dasharray="5 4"/>';

    // Ligne réelle
    var pts = reel.map(function (v, i) { return x(i).toFixed(1) + "," + y(v).toFixed(1); }).join(" ");
    out += '<polyline points="' + pts + '" fill="none" stroke="' + C.accent + '" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>';

    // Points + valeurs + infobulles
    reel.forEach(function (v, i) {
      var tip = etiquettes[i] + " : " + v + " SP restants" + (i > 0 ? " (" + (reel[i - 1] - v) + " SP traités)" : "");
      out += '<g class="datum"><title>' + esc(tip) + "</title>";
      out += '<circle class="mark" cx="' + x(i) + '" cy="' + y(v) + '" r="4.5" fill="' + C.accent + '" stroke="#fff" stroke-width="2"/>';
      // 1er point : à droite au-dessus ; suivants : sous la ligne réelle, à gauche du point
      var ty = i === 0 ? y(v) - 8 : y(v) + 15;
      var anchor = i === 0 ? "start" : "end";
      var tx = i === 0 ? x(i) + 9 : x(i) - 9;
      out += texte(tx, ty, v + " SP", 'class="t-strong" text-anchor="' + anchor + '"');
      out += '<circle class="hit" cx="' + x(i) + '" cy="' + y(v) + '" r="14"/>';
      out += "</g>";
    });
    el.innerHTML = svg(W, H, out);
  }

  var graphiques = {
    "ocp-pareto": pareto,
    "ocp-mttr": function (el) {
      barresH(el, [
        { label: "Moyenne du parc", valeur: 5.85, couleur: C.neutre },
        { label: "Système d'orientation (constaté)", valeur: 11.25, couleur: C.accent },
        { label: "Orientation après amélioration (estimé)", valeur: 6.75, couleur: C.estime, estime: true }
      ], { max: 12, unite: "h" });
    },
    "ocp-puissance": function (el) {
      barresH(el, [
        { label: "Puissance installée (3 × 7,5 kW)", valeur: 22.5, couleur: C.neutre },
        { label: "Puissance nécessaire (calcul)", valeur: 29.1, couleur: C.accent }
      ], { max: 30, unite: "kW" });
    },
    "ocp-gains": gains,
    "burndown": burndown
  };

  document.querySelectorAll("[data-chart]").forEach(function (el) {
    var f = graphiques[el.getAttribute("data-chart")];
    if (f) f(el);
  });

  /* ---------- 7. Année automatique dans le pied de page ---------- */
  var annee = document.getElementById("annee");
  if (annee) annee.textContent = new Date().getFullYear();
})();
