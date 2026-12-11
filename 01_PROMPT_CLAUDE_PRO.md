# Prompt à coller dans Claude Pro

> Mode d'emploi : ouvre une nouvelle conversation dans Claude Pro, joins les fichiers
> `02_profil.md`, `03_experiences.md`, `04_projets.md` (et quelques images si tu veux qu'il les voie),
> puis colle tout le texte ci-dessous.

---

Tu es un développeur front-end expérimenté. Crée mon **portfolio professionnel** en français, destiné à être hébergé gratuitement sur **GitHub Pages**.

## Qui je suis
Ilyass EL GHZAOUI, élève ingénieur en génie industriel (option Maintenance et risques industriels). Je cherche un **stage PFE de 4 à 6 mois à partir de février 2027**. Le site sera lu par des recruteurs et des responsables maintenance / production : ils doivent comprendre en 30 secondes mon profil, mes résultats chiffrés et mes projets.

## Contenu
Utilise **uniquement** le contenu des fichiers joints :
- `02_profil.md` : identité, à propos, chiffres clés, formation, compétences, certifications, langues, contact
- `03_experiences.md` : 4 stages (OCP, LEONI, FICOSA, ISMA TOUR)
- `04_projets.md` : projets (application de fiabilité, fontaine lumineuse Scrum, presse hydraulique, station de graissage)

N'invente aucun chiffre, aucune entreprise, aucune compétence. Tu peux reformuler pour raccourcir. Ignore les lignes marquées ⚠️ (ce sont des notes pour moi).

## Structure du site (une seule page avec menu d'ancres)
1. **Hero** : nom, titre, accroche, mention « Recherche stage PFE – février 2027 », boutons « Voir mes projets » et « Télécharger mon CV » (`assets/CV_Ilyass_Elghzaoui.pdf`), liens LinkedIn / GitHub / email.
2. **Chiffres clés** : 4 indicateurs en bandeau.
3. **À propos**
4. **Expériences** : timeline verticale, une carte par stage (dates, poste, contexte, démarche, résultats en gras, outils en badges). Détail repliable (« Voir le détail ») pour garder la page courte.
5. **Projets** : grille de cartes (image, titre, résumé, badges). L'application de fiabilité est le projet phare : carte plus grande, 3 captures en galerie, bouton « Voir le code sur GitHub ».
6. **Compétences** : 4 groupes en badges.
7. **Formation & Certifications**
8. **Contact** + pied de page.

## Design
- **Simple et professionnel** : fond blanc / gris très clair, une couleur d'accent sobre (bleu acier ou bleu industriel), une police lisible (Inter ou Roboto via Google Fonts).
- Beaucoup d'espace, pas d'animations lourdes (juste un léger fondu au défilement), pas de couleurs criardes.
- **Responsive** (téléphone, tablette, ordinateur), menu hamburger sur mobile.
- Accessible : contrastes suffisants, attributs `alt` sur toutes les images, navigation clavier.
- Images en `loading="lazy"`, clic sur une image = agrandissement (lightbox simple en JavaScript natif).

## Contraintes techniques
- **HTML + CSS + JavaScript natif uniquement** (pas de framework, pas de build) pour fonctionner directement sur GitHub Pages.
- Fichiers : `index.html`, `css/style.css`, `js/main.js`, dossier `images/` (même arborescence que mes fichiers : `images/app/`, `images/presse/`, `images/station-graissage/`, `images/ocp/`), dossier `assets/` pour le CV.
- Balises meta SEO (title, description, Open Graph) et un favicon simple (initiales « IE » en SVG).
- Code propre et commenté en français.
- Ajoute un `README.md` pour le dépôt du portfolio.

## Livrable
Donne-moi chaque fichier complet, l'un après l'autre, avec son chemin. Puis explique en 5 étapes comment le mettre en ligne sur GitHub Pages.
