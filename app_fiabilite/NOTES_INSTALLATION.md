# Fiabilité · Maintenabilité · Disponibilité

Installation (Windows, VS Code) :

    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    streamlit run app_fiabilite.py

Tests : `python -m pytest tests -q`

## Apparence
- Style tableau de bord inspiré de Looker Studio : fond gris clair, cartes blanches, palette Google, police Roboto.
- **Mode sombre** : bouton en haut à droite (« 🌙 Mode sombre »). Les graphiques et le schéma du système suivent le thème.
- Les champs numériques n'ont plus de boutons + / − : on saisit la valeur au clavier.
- Les couleurs principales de l'interface se règlent dans `.streamlit/config.toml` (lancez l'application depuis ce dossier).
- Les couleurs de l'export Excel ne changent pas.

## Contenu
- `app_fiabilite.py` : l'application (3 onglets : Équipement, Système, Import GMAO).
- `systeme/` : moteur de calcul d'un système (série, parallèle actif, k parmi n, secours passif, groupes imbriqués) et constructeur graphique.
- `historique.py` : sauvegarde des résultats dans `resultats/historique_analyses.xlsx` (créé au premier enregistrement).
- `tests/` : tests du moteur de système.

## Construire un système (nouvelle interface simplifiée)
1. Onglet **① Structurer** : cochez des équipements dans la liste.
2. Cliquez **➡️ Mettre en série** ou **🔀 Mettre en parallèle** : les équipements cochés forment un groupe (nom libre ou automatique).
3. Pour imbriquer : cochez un groupe et d'autres équipements, puis regroupez à nouveau. **✂️ Dégrouper** défait un groupe ; **↩️ Annuler** revient en arrière.
4. Le schéma affiche le **nom et R(t)** de chaque équipement, de chaque groupe et du système, au temps de mission saisi (« Temps de mission t (h) », sinon la MTBF du composant le plus fragile).
5. Onglets secondaires : **Modifier** (MTBF, MTTR, Weibull, couverture…), **Ajouter** un équipement, **Avancé** (k parmi n, secours/standby).

Les équipements non regroupés sont en série dans le système. Le moteur de calcul n'a pas changé.

## Hypothèses du moteur de système
- Composants indépendants. R(t) = probabilité de marcher sans panne système de 0 à t. Disponibilité = valeur stationnaire.
- Secours passif : composants exponentiels uniquement (chaîne de Markov avec couverture, temps de commutation, redémarrage manuel, taux de panne en attente).
