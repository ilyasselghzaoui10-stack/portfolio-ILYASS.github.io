# Calculateur de Fiabilité Industrielle — FMD

Application web (Python / Streamlit) pour calculer la **Fiabilité, la Maintenabilité et la Disponibilité** d'un équipement ou d'un système complet, à partir de données saisies ou d'un **export GMAO** (OptiMaint, Excel ou CSV).

Développée par **Ilyass EL GHZAOUI**, élève ingénieur en génie industriel (Maintenance & Risques industriels).

![Onglet Équipement](docs/app-equipement.jpg)

## Fonctionnalités

### ⚙️ Équipement
- Saisie des TBF / TTR (listes), des cumuls (ΣTBF, ΣTTR, nombre de pannes) ou directement de la MTBF / MTTR.
- Indicateurs : MTBF, MTTR, λ, μ, disponibilité A, R(t) au temps de mission, temps pour R = 90 %.
- **Loi de Weibull** : estimation de β par régression sur rangs médians, interprétation du régime (jeunesse / vie utile / usure) et de la politique de maintenance adaptée.
- Courbes R(t), F(t), f(t), λ(t), M(t), A(t) avec points observés.
- Formules et applications numériques affichées pas à pas.

### 🧩 Système
- Construction graphique : **série, parallèle actif, k parmi n, secours passif (standby)**, groupes imbriqués.
- Schéma de fiabilité avec R(t) de chaque équipement, de chaque groupe et du système.

![Onglet Système](docs/app-systeme.jpg)

### 📂 Import GMAO
- Lecture d'un export Excel/CSV, détection automatique des colonnes (équipement, dates, durée d'arrêt, type).
- Synthèse par équipement (MTBF, MTTR, β) et analyse du système complet.

![Onglet Import GMAO](docs/app-import-gmao.jpg)

### Autres
- Export **Excel** (données, formules, graphiques) et historique des analyses.
- Mode sombre.

## Installation

```bash
python -m venv .venv
# Windows : .venv\Scripts\activate   |   Linux/macOS : source .venv/bin/activate
pip install -r requirements.txt
streamlit run app_fiabilite.py
```

Tests : `python -m pytest tests -q` (33 tests).

## Structure

```
app_fiabilite.py      Interface (3 onglets)
systeme/              Moteur de calcul : lois, série/parallèle, redondances, schéma
historique.py         Sauvegarde des analyses (Excel)
tests/                Tests du moteur
```

## Hypothèses
- Temps en heures ; composants indépendants.
- R(t) = probabilité de fonctionner sans panne de 0 à t ; disponibilité = valeur stationnaire A = MTBF / (MTBF + MTTR).
- Secours passif : composants exponentiels (chaîne de Markov avec couverture, temps de commutation, taux de panne en attente).

## Normes et références
EN 13306 (terminologie de la maintenance) · loi exponentielle et loi de Weibull · diagrammes de fiabilité.

*Les captures d'écran utilisent des données de démonstration fictives.*
