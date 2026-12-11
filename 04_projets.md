# Projets

> Section « Projets » : une carte par projet (image, titre, résumé de 2 lignes, tags, liens).
> Au clic (ou en dessous), le détail ci-dessous.
> Ordre conseillé : 1. Application fiabilité (projet phare) · 2. Fontaine lumineuse · 3. Presse hydraulique.
> La station de graissage FICOSA apparaît déjà dans les expériences ; on peut aussi la montrer en 4e carte.

---

## 1. ⭐ Calculateur de Fiabilité Industrielle (application Python)
**Tags** : Python · Streamlit · Fiabilité · Weibull · GMAO · EN 13306
**Liens** : [Code sur GitHub](https://github.com/ilyasselghzaoui10-stack/app-fiabilite) · Démo en ligne : *(optionnel, voir 05_guide)*
**Image principale** : `images/app/app-equipement.jpg` — autres : `app-systeme.jpg`, `app-import-gmao.jpg`

**Résumé (carte)**
Application web qui calcule la fiabilité, la maintenabilité et la disponibilité d'un équipement ou d'un système complet, directement à partir d'un export GMAO.

**Problème**
Les calculs FMD (MTBF, MTTR, Weibull, systèmes série/parallèle) se font souvent à la main dans Excel : long, peu fiable et difficile à refaire pour tout un parc.

**Ce que fait l'application**
- **Onglet Équipement** : à partir des TBF/TTR (ou des cumuls, ou de la MTBF/MTTR), calcule MTBF, MTTR, λ, μ, disponibilité A, R(t), F(t), f(t), λ(t), M(t), A(t) ; **estime le paramètre β de Weibull** (régression sur rangs médians) et interprète le régime (jeunesse / vie utile / usure) avec la politique de maintenance adaptée. Les formules et applications numériques sont affichées (LaTeX).
- **Onglet Système** : construction graphique d'un système en **série, parallèle actif, k parmi n, secours passif (standby)** et groupes imbriqués ; schéma de fiabilité avec R(t) de chaque bloc au temps de mission.
- **Onglet Import GMAO** : lecture d'un export **OptiMaint** (Excel/CSV), détection automatique des colonnes, synthèse par équipement et analyse du système complet.
- **Export Excel** avec formules et graphiques, historique des analyses, mode sombre.

**Qualité** : moteur de calcul séparé de l'interface (`systeme/`), **33 tests automatisés (pytest)**, hypothèses documentées (composants indépendants, chaîne de Markov pour le secours passif).

**Lien avec l'expérience** : même démarche que lors du stage OCP (historique GMAO → indicateurs EN 13306 → décision de maintenance), désormais outillée et réutilisable.

**Stack** : Python, Streamlit, pandas, NumPy, SciPy, Matplotlib, openpyxl/xlsxwriter, pytest.

---

## 2. Fontaine lumineuse miniature avec jumeau numérique — Projet Agile (Scrum)
**Tags** : CATIA V5 · ESP32 · IoT · Jumeau numérique · Scrum
**Image** : *(à fournir par Ilyass : rendu CATIA, photo du prototype ou capture du dashboard)* — sinon une carte avec icône.

**Résumé (carte)**
Conception d'une fontaine lumineuse miniature pilotée par ESP32, avec un jumeau numérique pour surveiller et simuler son fonctionnement, gérée en Scrum.

**Contenu technique**
- Modélisation 3D sous **CATIA V5**.
- Dimensionnement hydraulique : pompe 3–5 W, débit 150–300 L/h.
- Synchronisation **LED RGB / capteur à ultrasons** (hauteur du jet) sur **ESP32**.
- **Tableau de bord temps réel** (débit, hauteur, température), alerte de maintenance si la température de la pompe dépasse un seuil, suivi énergétique.

**Gestion de projet Scrum**
- 4 epics, **8 user stories** avec critères d'acceptation (Definition of Done) et estimation en story points (40 SP au total).
- Product backlog priorisé, **3 sprints de 2 semaines** (prototype physique → jumeau numérique → maintenance intelligente et mode spectacle).
- Suivi par **burndown chart** ; rôles Product Owner, Scrum Master, équipe technique.

**Visuel recommandé** : un burndown chart redessiné (40 → 24 → 11 → 0 SP) + tableau des sprints.

> ⚠️ À confirmer par Ilyass : ce qui a été réellement réalisé (prototype construit ? dashboard fonctionnel ?) et son rôle dans l'équipe. Le document Scrum fourni est une planification, et il mentionne un jet de 2 m alors que le CV parle d'une fontaine miniature (pompe 3–5 W) : garder la version miniature du CV.

---

## 3. Système de sécurité pour presse hydraulique 50 t — PFE DUT (EST Casablanca, 2024)
**Tags** : Conception mécanique · CATIA · SolidWorks · Analyse fonctionnelle · Usinage
**Image principale** : `images/presse/presse-3d.jpg` — autres : `systeme-securite-3d.jpg`, `tige-filetee-3d.jpg`, `dessin-definition.jpg`

**Résumé (carte)**
Conception et réalisation, en équipe de trois, d'un carter de protection pour une presse hydraulique de 50 t afin de protéger l'opérateur.

**Démarche**
- **Analyse fonctionnelle** : bête à cornes, diagramme pieuvre, SADT, FAST.
- **Dimensionnement** : vis de pression, vis de serrage des paumelles, vis de fixation (cisaillement), axe de paumelle.
- **Conception 3D** sous CATIA et SolidWorks, dessins de définition.
- **Étude de fabrication** : gammes d'usinage (tournage, fraisage, perçage, taraudage), calcul des temps de coupe, réalisation avec les moyens de l'atelier de l'école.
- **Étude de coût** : ≈ 12 000 DH (étude, matière, réalisation).

**Compétences mises en avant** : du besoin à la pièce usinée — cahier des charges, calcul, CAO, fabrication et chiffrage.

---

## 4. (Optionnel) Station de graissage — FICOSA
Reprendre la fiche du stage FICOSA (`03_experiences.md`) avec les images `images/station-graissage/`.
