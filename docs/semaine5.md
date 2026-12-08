# Semaine 5 : l'interface, notes du binôme

## Architecture

L'application sépare trois responsabilités distinctes :
1. **Interface (`ui/app.py`)** : gère uniquement l'affichage Streamlit (onglets « Un avis » et « Un fichier d'avis », métriques, tableau, export CSV) sur le port `8501`.
2. **Client HTTP (`ui/client.py`)** : encapsule les appels réseau (`GET /health`, `POST /predict`) vers `API_URL` (`http://127.0.0.1:8000` par défaut) et traduit les codes HTTP (`422`, `503`, `TransportError`) en messages lisibles.
3. **API FastAPI (`api/main.py`, `api/model.py`)** : charge `models/sentiment.joblib` une seule fois au démarrage (`lifespan`) et expose les endpoints sans état.

## 1. Pourquoi l'interface n'importe-t-elle jamais `predict()` ni le fichier `.joblib` ?

L'interface ne doit pas dépendre de `scikit-learn`, de `joblib` ni de l'emplacement local du modèle : elle dialogue uniquement avec l'API via HTTP. Ce découplage permet de déployer l'API et l'interface dans des services ou conteneurs séparés (comme au TP6 avec `API_URL=http://api:8000`), de réentraîner ou remplacer le modèle côté API sans toucher au code Streamlit, et d'éviter de recharger le modèle en mémoire dans chaque session utilisateur.

## 2. Que montre l'interface quand le modèle hésite, et pourquoi est-ce mieux qu'un verdict forcé ?

Lorsque la confiance est inférieure au seuil d'abstention (`0.60`), l'API renvoie `INDETERMINE` et `ui/app.py` affiche **« Je ne sais pas : à faire vérifier par un humain »** avec le score (mesuré à **52 %** / `0.5162` sur `xqzvb wlkptr grombu`) et un encart d'information invitant un humain à trancher. C'est préférable à un verdict binaire forcé autour de 50 % car cela évite d'automatiser une décision arbitraire sur un texte ambigu ou hors vocabulaire et oriente les cas douteux vers un agent.

## 3. Que voit l'utilisateur quand l'API tombe ? Et le fichier `data/avis_exemple.csv` : combien d'avis partent vers un humain ?

Lorsque l'API est arrêtée (`httpx.TransportError`), l'interface n'affiche jamais de trace Python : la bannière en haut de page et la soumission affichent le message d'erreur **`API injoignable : lancez d'abord uvicorn api.main:app`**. Sur un texte composé de trois espaces (`   `), l'API répond `422` et l'interface affiche l'avertissement **`Texte refusé : vide, fait d'espaces, ou de plus de 2000 caractères.`**.
Sur les 6 avis de `data/avis_exemple.csv` : **1 avis sur 6** (`xqzvb wlkptr grombu`, confiance `0.5162`) est classé `INDETERMINE` et renvoyé vers un humain (`{'INDETERMINE': 1, 'NEGATIVE': 2, 'POSITIVE': 3}`).

## Résultats mesurés (T28 à T33)

| Contrôle | Cas testé | Résultat mesuré |
|---|---|---|
| T28 | `python -m pytest -q` | `112 passed, 2 xfailed` (dont 12 tests TP5 et 13 tests de régression `MODEL_PATH`) |
| T29 | `GET /health` et `/_stcore/health` | `200`, `API prête : tfidf-logreg (TP2, models/sentiment.joblib)` |
| T30 | `Livraison rapide, produit conforme, très satisfait` | `Avis positif` (`POSITIVE`, `0.7770` ≈ 78 %) |
| T30 | `Produit cassé et service injoignable, à fuir` | `Avis négatif` (`NEGATIVE`, `0.7465` ≈ 75 %) |
| T31 | `xqzvb wlkptr grombu` | `Je ne sais pas : à faire vérifier par un humain` (`INDETERMINE`, `0.5162` ≈ 52 %) |
| T32 | Trois espaces (`   `) / API arrêtée | `Texte refusé...` (`422`) / `API injoignable : lancez d'abord uvicorn api.main:app` |
| T33 | `data/avis_exemple.csv` (6 lignes) | `POSITIVE`: 3, `NEGATIVE`: 2, `INDETERMINE`: 1 ; bouton d'export visible, téléchargement à confirmer manuellement |

## Contrôle local T34 (avant commit)

| Commande | Résultat mesuré |
|---|---|
| `ruff check ui/app.py ui/client.py tests/test_client.py tests/test_interface.py` | `All checks passed!` |
| `python -m mypy api` | `Success: no issues found in 4 source files` |
| `python -m pytest -q --cov=api --cov-report=term-missing --cov-fail-under=95` | `112 passed, 2 xfailed` ; couverture totale `98.52%` (seuil `95%` atteint) |

Le premier passage échouait à `83.94%` parce que les nouveaux chemins `MODEL_PATH` n'étaient pas testés et que l'alias de `charger_modele` contournait le chargeur configurable. Le chargeur conserve maintenant le choix entre `MODEL_PATH` et le chargeur TP2 ; 13 tests de régression couvrent ces chemins. Résultat final : `api/model.py` à `100%` et couverture totale à `98.52%`. À la fin du contrôle TP5, aucun commit ni push n'avait encore été réalisé.

## Difficultés rencontrées

| Symptôme | Cause | Correction |
|---|---|---|
| `Could not find DevToolsActivePort for chrome ... (ENOENT)` lors du contrôle navigateur | Débogage à distance Chrome non activé sur le poste | Vérification des endpoints Streamlit/FastAPI en ligne et de `ui/client.py` + suite `tests/test_interface.py` et `tests/test_client.py` |
| `ImportError: DLL load failed while importing internal` sur `mypy api` | Stratégie de contrôle d'application Windows bloquant le binaire compilé de `mypy` | Relance avec `python -m mypy api` : `Success: no issues found in 4 source files` |
| Le navigateur intégré ne confirme pas le téléchargement CSV (`page.waitForEvent: Timeout 8000ms exceeded while waiting for event "download"`) | Cause non déterminée par l'outil ; le bouton est visible et le résumé est affiché | Vérifier le fichier téléchargé manuellement dans un navigateur local |
| Premier contrôle avec couverture échoué (`83.94%` au lieu de `95%`) | Chemins `MODEL_PATH` non couverts et alias de `charger_modele` contournant le chargeur configurable | Correction du chargeur et ajout de 13 tests ; second contrôle réussi à `98.52%` |

## Répartition du travail du binôme

- **Membre A (Mohammed Haitham Msika)** : *[À compléter par le binôme]*
- **Membre B (Zakaria Elaimari)** : *[À compléter par le binôme]*
