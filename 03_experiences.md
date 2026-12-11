# Expériences professionnelles (stages)

> Une carte par stage dans la section « Expériences », du plus récent au plus ancien.
> Chaque carte : entreprise, lieu, dates, poste, contexte, démarche, résultats, outils.
> Les rapports complets ne doivent PAS être publiés : seulement ces synthèses.

---

## 1. OCP — Khouribga, Maroc · Juillet – Août 2026
**Stagiaire Ingénieur Maintenance & Fiabilité**
**Sujet** : Étude critique de la fiabilité de la roue-pelle TAIM WESER et amélioration du système d'orientation (parc El Wafi, secteur Daoui).

**Contexte**
La roue-pelle TAIM WESER (reprise du phosphate sur parc de stockage) subissait des arrêts longs. Il fallait identifier le sous-système le plus pénalisant et en traiter les causes racines.

**Démarche**
1. **Analyse quantitative** : 200 jours d'historique de pannes extraits de la GMAO, indicateurs EN 13306 (MTBF, MTTR, disponibilité) et classement **Pareto/ABC** du temps d'arrêt par organe.
2. **Analyse qualitative** : **AMDEC** moyen de production et **diagramme d'Ishikawa (5M)** sur le système d'orientation.
3. **Vérification du dimensionnement** : couronne d'orientation, motorisation (3 motoréducteurs de 7,5 kW), module des pignons, arbre (torsion + flexion).
4. **Plan d'amélioration** : commande **Maître-Esclave (Torque Follower)** validée par **simulation MATLAB**, et architecture de **maintenance conditionnelle** (vibrations ISO 10816-3, sondes Pt100, codeurs, intégration à l'API/IHM existants).

**Résultats**
- Le système d'orientation représente **~23 % du temps d'arrêt du parc**, avec un **MTTR quasi double** de la moyenne (11,25 h contre 5,85 h).
- **2 modes de défaillance critiques** : déséquilibre de charge entre motoréducteurs (C = 48) et déboîtement des billes de la couronne (C = 40).
- Cause racine : motorisation **sous-dimensionnée** (29,1 kW nécessaires contre 22,5 kW installés) et absence de répartition de charge — un groupe montait à ~194 % de sa puissance nominale. Couronne, pignons et arbre : marges confortables.
- Simulation : contrainte de torsion sur le groupe maître **réduite de 39,7 %** après asservissement.
- Gains estimés : criticités ramenées au niveau « faible », **MTBF +233 %**, **MTTR −40 %**, **temps d'arrêt lié à l'orientation −80 %**.
- *Limites signalées* : période de 200 jours, extrapolations indicatives ; seuils CBM à calibrer sur le terrain.

**Outils** : GMAO, EN 13306, Pareto/ABC, AMDEC, Ishikawa, dimensionnement mécanique, MATLAB, ISO 10816-3, Excel.

**Visuels possibles** (dossier `images/ocp_A_VERIFIER/`, à publier seulement avec l'accord de l'OCP) : Pareto, comparaison MTTR, Ishikawa, simulation MATLAB.

---

## 2. LEONI Wiring Systems — Bouznika, Maroc · Juillet 2025
**Stagiaire Qualité**
**Sujet** : Amélioration du processus d'insertion des fusibles sur la ligne EGR ICE (faisceaux électriques automobiles).

**Contexte**
Après le transfert d'une partie de la production vers Bouznika, des anomalies récurrentes apparaissaient aux postes Caméra, Bol et Retouche : les fusibles verts 30 A s'inséraient mal et les opératrices les forçaient au tournevis. Résultat : bus bar déformé, contacts électriques intermittents et réclamations client. Le poste Caméra ne voyait pas ces défauts internes.

**Démarche (méthode 8D)**
1. Cadrage du problème et de l'équipe (qualité, retouche, chef de ligne, conception) avec **QQOQCP**.
2. Recherche des causes avec un **diagramme d'Ishikawa (5M)**.
3. **Actions de confinement** : réunion **QRQC**, mise en quarantaine des produits douteux, test électrique et contrôle visuel à 100 % après retouche.
4. Cause racine avec les **5 Pourquoi** : aucun outil de guidage n'était prévu lors du transfert, d'où l'usage du tournevis et une insertion non standardisée.
5. Choix de la solution avec une **matrice impact / faisabilité**, puis plan **PDCA** (prototype testé sur un poste pilote, puis généralisation).
6. **Analyse fonctionnelle** (bête à cornes, pieuvre, SADT) et **cahier des charges** d'un **gabarit manuel d'insertion** et d'un **outil d'extraction** : insertion droite, effort opérateur < 30 N, durée de vie > 1 000 cycles, sans modification du boîtier ni du poste.
7. Mesures de pérennisation proposées : instructions de travail mises à jour, standards visuels, suppression des tournevis aux postes, formation des opératrices.

**Résultat**
Cause racine identifiée, flux sécurisé par les actions de confinement, et cahier des charges complet pour l'outil guide-fusible. Prototype prévu en impression 3D (conception CATIA V5).

**Outils** : 8D, QQOQCP, Ishikawa, 5 Pourquoi, QRQC, PDCA, analyse fonctionnelle, CATIA V5, Excel, contrôle qualité (multimètre, testeur de continuité).

---

## 3. FICOSA International — Salé, Maroc · Avril – Mai 2024
**Stagiaire Maintenance — Projet de fin d'études DUT**
**Sujet** : Conception d'une station de graissage pour le poste 20 d'une machine d'assemblage de rétroviseurs.

**Contexte**
Au poste 20 (assemblage tourillon / ressort / platine), la lubrification des pièces était manuelle ou semi-automatique : application variable, risque de contamination, graisse gaspillée et problèmes d'ergonomie.

**Démarche**
- Observation de la ligne et analyse des défaillances pour choisir le sujet.
- Cahier des charges et **analyse fonctionnelle**.
- **Conception 3D sous CATIA V5** : cadre et porte (changement du réservoir, protection opérateur), plateau presseur (vider complètement le fût de graisse), tiges de guidage, supports, capot ; actionnement par vérins pneumatiques et pompe.
- Dessins de définition et dessin d'ensemble pour le fournisseur.
- **Étude économique** : matière, composants, main-d'œuvre et usinage → **coût total ≈ 10 600 DH**.
- En parallèle : interventions de maintenance préventive et corrective sur les équipements de production.

**Objectifs visés** : moins de contamination, consommation complète du réservoir de graisse, moins de manipulations, meilleure ergonomie et sécurité.

**Outils** : CATIA V5, analyse fonctionnelle, lecture de plans, maintenance préventive et corrective, chiffrage.

**Visuels** : `images/station-graissage/` (vues CAO réalisées par Ilyass — pas de photos de l'usine).

---

## 4. ISMA TOUR — Salé, Maroc · Juillet 2023
**Stagiaire Fabrication mécanique**

**Missions**
- Fabrication et réparation de composants mécaniques à partir de plans techniques (usinage).
- Mesures dimensionnelles et contrôle qualité des pièces usinées.

**Outils** : usinage, métrologie, contrôle dimensionnel, lecture de plans.
