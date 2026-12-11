/* ==========================================================================
   Portfolio — Ilyass EL GHZAOUI
   JavaScript natif : menu mobile, lien actif, fondu au défilement, lightbox.
   ========================================================================== */

(function () {
  "use strict";

  // Signale au CSS que JavaScript est actif (le fondu n'est appliqué qu'avec JS,
  // pour que le contenu reste visible si le script ne se charge pas).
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

  // Ferme le menu après un clic sur un lien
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
          obs.unobserve(e.target); // une seule fois
        }
      });
    }, { threshold: 0.12 });
    blocs.forEach(function (b) { obsReveal.observe(b); });
  } else {
    blocs.forEach(function (b) { b.classList.add("is-visible"); });
  }

  /* ---------- 5. Lightbox (agrandissement des images) ---------- */
  var lightbox = document.getElementById("lightbox");
  var lbImg = lightbox.querySelector(".lightbox__img");
  var lbCaption = lightbox.querySelector(".lightbox__caption");
  var lbClose = lightbox.querySelector(".lightbox__close");
  var dernierFocus = null;

  function ouvrirLightbox(img) {
    dernierFocus = img;
    lbImg.src = img.currentSrc || img.src;
    lbImg.alt = img.alt;
    lbCaption.textContent = img.alt;
    lightbox.hidden = false;
    document.body.classList.add("no-scroll");
    lbClose.focus();
  }

  function fermerLightbox() {
    lightbox.hidden = true;
    lbImg.src = "";
    document.body.classList.remove("no-scroll");
    if (dernierFocus) dernierFocus.focus(); // rend le focus à l'image cliquée
  }

  // Rend chaque image agrandissable accessible au clavier
  document.querySelectorAll("img.zoomable").forEach(function (img) {
    img.setAttribute("tabindex", "0");
    img.setAttribute("role", "button");
    img.setAttribute("aria-label", "Agrandir l'image : " + img.alt);

    img.addEventListener("click", function () { ouvrirLightbox(img); });
    img.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        ouvrirLightbox(img);
      }
    });
  });

  lbClose.addEventListener("click", fermerLightbox);

  // Clic sur le fond sombre = fermeture
  lightbox.addEventListener("click", function (e) {
    if (e.target === lightbox) fermerLightbox();
  });

  // Échap ferme la lightbox (ou le menu mobile) ; Tab reste sur le bouton Fermer
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") {
      if (!lightbox.hidden) fermerLightbox();
      else if (menu.classList.contains("is-open")) { fermerMenu(); toggle.focus(); }
    }
    if (e.key === "Tab" && !lightbox.hidden) {
      e.preventDefault();
      lbClose.focus();
    }
  });

  /* ---------- 6. Année automatique dans le pied de page ---------- */
  var annee = document.getElementById("annee");
  if (annee) annee.textContent = new Date().getFullYear();
})();
