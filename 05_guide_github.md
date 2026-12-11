# Guide GitHub — mettre en ligne le portfolio et l'application

## A. Le portfolio (GitHub Pages)
1. Crée un compte sur github.com (si ce n'est pas fait).
2. Crée un dépôt **public** nommé exactement `ilyasselghzaoui10-stack.github.io`.
3. Mets dedans les fichiers donnés par Claude Pro (`index.html`, `css/`, `js/`) + le dossier `images/` de ce kit + `assets/CV_Ilyass_Elghzaoui.pdf`.
   - Le plus simple : bouton **Add file → Upload files**, glisse tout, puis **Commit changes**.
4. Va dans **Settings → Pages** : Source = « Deploy from a branch », Branch = `main`, dossier `/ (root)` → Save.
5. Après 1–2 minutes, le site est en ligne sur `https://ilyasselghzaoui10-stack.github.io`.
6. Remplace partout `ilyasselghzaoui10-stack` par ton vrai nom d'utilisateur GitHub.

## B. L'application de fiabilité (dépôt séparé)
1. Crée un dépôt public `app-fiabilite`.
2. Envoie tout le contenu du dossier `app_fiabilite/` de ce kit (README, code, tests, `docs/` avec les captures, `.gitignore`).
3. Ajoute en haut du dépôt une description : « Application Python/Streamlit de calcul de fiabilité, maintenabilité et disponibilité (Weibull, systèmes, import GMAO) » et des topics : `reliability`, `maintenance`, `streamlit`, `python`, `weibull`.
4. Le lien de ce dépôt va dans la carte projet du portfolio.

### Démo en ligne (optionnel, gratuit)
GitHub Pages ne peut pas exécuter Python. Pour une démo cliquable : **Streamlit Community Cloud** (share.streamlit.io) → connexion avec GitHub → New app → choisir `app-fiabilite`, fichier `app_fiabilite.py` → Deploy. Mets le lien obtenu sur la carte projet (« Essayer l'application »).

## C. Profil GitHub (bonus, 5 minutes)
Crée un dépôt nommé exactement `ilyasselghzaoui10-stack` avec un `README.md` court : titre, recherche de PFE, lien vers le portfolio et vers `app-fiabilite`. Il s'affiche sur ta page de profil.

## D. Confidentialité — à respecter
- Ne publie **jamais** les rapports de stage complets (PDF) : seulement les synthèses de ce kit.
- Les images de `images/ocp_A_VERIFIER/` contiennent des données réelles de l'OCP (Pareto, MTTR) et une photo de la machine : publie-les **seulement si ton encadrant (M. El Fatri) est d'accord** — dans ce cas renomme le dossier en `images/ocp/`. Sinon, supprime ce dossier — les cartes restent compréhensibles sans.
- Aucune photo d'usine (FICOSA, LEONI) n'est incluse ; seulement tes vues CAO.
- Téléphone : à afficher sur le site seulement si tu le veux (le site est public).
