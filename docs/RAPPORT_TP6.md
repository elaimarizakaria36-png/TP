# Rapport TP6 — Docker et Docker Compose

## Environnement et adaptations

Mesures effectuées sous Windows/PowerShell avec Docker 29.9.1, Docker Compose 5.6.0 et Python 3.12.10. Le démon Docker et `hello-world` fonctionnent.

Le kit Docker attendu (`appliquer_tp6.py`) n'était pas présent. Le kit `appliquer_tp6.py` retrouvé ailleurs concernait un autre TP6 et n'a donc pas été utilisé. Après validation, les fichiers Docker attendus ont été créés à partir de l'énoncé et de la marche à suivre TP6. Le dépôt réel entraîne `models/sentiment.joblib` et renvoie `status: OK` ainsi que des étiquettes majuscules ; les Dockerfiles et contrôles utilisent ce contrat réel plutôt que le nom de modèle et les exemples d'API génériques du sujet.

Le TP6 annonce cinq tests API, alors que le dépôt actuel en possède sept. De même, les 25 tests annoncés correspondent à un autre état du fil rouge : la suite complète ici compte désormais 132 tests réussis et 2 tests attendus en échec.

## Contrôles T1 à T14

| Contrôle | Commande(s) exécutée(s) | Sortie clé / résultat mesuré | Verdict |
|---|---|---|---|
| T1 | `python appliquer_tp6.py --check` puis `python appliquer_tp6.py` | Kit Docker absent : ces commandes n'ont pas pu être lancées. Les fichiers ont été créés manuellement depuis les sources TP6, avec accord. `pytest -q tests\test_api.py` : **7 passed**. Contrôle de conformité initial : **8 failed, 12 passed**, car la configuration Docker/Compose était incomplète ; après création et corrections, les 20 contrôles passent. | ✅ Adapté |
| T2 | Chargement local et Docker avec `MODEL_PATH` ; tests ciblés | Le modèle est lu depuis `MODEL_PATH` (défaut `models/sentiment.joblib` localement, `/models/sentiment.joblib` dans le conteneur). Tests spécifiques modèle : 13 cas. | ✅ |
| T3 | Mesure puis build de `etapes\Dockerfile.v1`, d'abord sans `.dockerignore`, puis avec | Sans exclusion : contexte **1,89 Go**, transfert **82 s**, build complet **256,35 s** ; l'image contenait `.env` (valeur factice temporaire) et `.venv`. Avec `.dockerignore` : fichier d'exclusion transféré **495 B**, contexte de build mesuré **3,09 kB**, build **85,63 s** ; `.env` et `.venv` absents. | ✅ |
| T4 | Build v1 réutilisant le cache, `docker history`, puis rebuild après changement temporaire de commentaire dans `api/main.py` | Image v1 : **1,5 Go** (contenu affiché : 439 MB). Build sans changement : **1,81 s**. Après changement du code : **77,52 s** ; la couche `pip install` repart, car `COPY . .` la précède. Le fichier source a été restauré après la mesure. | ✅ |
| T5 | `docker build --no-cache -f etapes\Dockerfile.v2 -t sentiment-api:v2 .`, puis builds après modifications temporaires du code et de `requirements.txt` | Build froid : **75,59 s** ; image v2 : **1,12 Go** (contenu affiché : 257 MB). Après changement du code : **1,75 s** (dépendances `CACHED`, objectif < 5 s atteint). Après changement de `requirements.txt` : **72,81 s**. Sources restaurées après chaque mesure. | ✅ |
| T6 | `docker run -d --name api-tp6 -p 8000:8000 -v "${PWD}/models:/models:ro" sentiment-api:v2` | `/health` : HTTP 200, modèle TP2 chargé ; `/predict` : `POSITIVE`, score `0.6703` ; `docker exec ... id` : `uid=10001(appuser)`. État Docker : `healthy`. | ✅ |
| T6 — pannes | Démarrage sans volume ; puis démarrage avec `--host 127.0.0.1` et publication hôte sur 8002 | Sans volume : `FileNotFoundError: /models/sentiment.joblib absent : lancez python src/train.py ou montez /models`, puis échec du démarrage. Avec écoute sur `127.0.0.1`, l'hôte reçoit `La connexion sous-jacente a été fermée : La connexion a été interrompue de manière inattendue.` Le conteneur tourne, mais son port publié ne joint pas l'interface loopback du conteneur. | ✅ Pannes reproduites |
| T7 | `docker build --no-cache -f Dockerfile -t sentiment-api:v3 .` | Build froid : **81,21 s**. Taille v3 : **1 137 511 735 octets**, affichée **1,14 Go** (contenu affiché : 261 MB). `/health` est ensuite vérifié par Compose et le smoke test. | ✅ |
| T8 | `docker compose config --quiet`, `docker compose up -d --build --wait --wait-timeout 180` | Configuration valide ; API et Streamlit démarrent, puis passent tous deux à l'état `healthy`. API publiée sur 8000, interface sur 8501. | ✅ |
| T9 | Démarrage Compose et vérification de dépendance `service_healthy` | L'interface ne démarre qu'après l'état sain de l'API ; `API_URL=http://api:8000` utilise le DNS du réseau Compose. | ✅ |
| T10 | Modification temporaire de `.env`, puis `docker compose up -d --wait --wait-timeout 180` sans `--build` | Ports de test 18000/18501 accessibles (API `/health` et UI HTTP 200), `UVICORN_LOG_LEVEL=warning`, `MODEL_PATH=/models/sentiment-tp6-validation.joblib`. L'API charge bien la copie temporaire du modèle. ID d'image inchangé ; les paramètres s'appliquent sans rebuild. `.env` et copie de modèle restaurés/supprimés après le test. | ✅ |
| T11 | `docker compose --profile tracking up -d --wait --wait-timeout 240` | MLflow répond HTTP 200 sur le port 5000. Volume `sentiment-app_mlflow-data` monté en `/mlflow`. API et UI restent saines. | ✅ |
| T12 | `python scripts\smoke_test.py --no-build --keep`, `python -m pytest -q`, Ruff, mypy et couverture CI | Smoke test : **9/9** ; tests : **132 passed, 2 xfailed** ; Ruff et mypy verts ; couverture API **98,53 %** (seuil 95 %). Sorties ci-dessous. | ✅ |
| T13 | `git status --short`, `git ls-files .env`, `git check-ignore -v .env models\sentiment.joblib .venv\Scripts\python.exe` | Aucun `.env` suivi par Git ; `.env`, le modèle et `.venv` sont ignorés. Les images et volumes Docker ne sont pas ajoutés au dépôt. Aucun tag n'est créé sans accord explicite. | ✅ Contrôle des secrets |
| T14 | Rédaction de ce rapport | Mesures, résultats, difficultés et réponses Q1 à Q5 consignés. La répartition du binôme reste à compléter. | ✅ Rapport prêt, répartition à valider |

### Sortie complète du smoke test (T12)

```text
== Test de réception TP6 ==
1) docker compose up --wait (services healthy)
  [OK    ] docker compose up --wait (services healthy)
2) GET /health répond 200
  [OK    ] GET /health répond 200
3) le modèle est chargé
  [OK    ] le modèle est chargé
4) POST /predict avis positif
  [OK    ] POST /predict avis positif
5) POST /predict avis négatif
  [OK    ] POST /predict avis négatif
6) POST /predict texte vide refusé (422)
  [OK    ] POST /predict texte vide refusé (422)
7) Streamlit répond sur /_stcore/health
  [OK    ] Streamlit répond sur /_stcore/health
8) l'API ne tourne pas en root (uid 10001)
  [OK    ] l'API ne tourne pas en root (uid 10001)
9) aucun .env dans l'image
  [OK    ] aucun .env dans l'image

Résultat : 9/9 vérifications réussies
```

### Sortie complète de `pytest -q` (T12)

```text
........................................................................ [ 53%]
.x.........x..................................................           [100%]

============================== warnings summary ==============================
tests/test_api.py::test_root
  DeprecationWarning: The anyio.abc.BlockingPortal alias is deprecated,
  use anyio.from_thread.BlockingPortal instead.

tests/test_api.py::test_root
tests/test_api.py::test_root
tests/test_api.py::test_root
tests/test_api.py::test_root
tests/test_interface.py::test_page_annonce_api_prete
tests/test_interface.py::test_page_annonce_api_prete
tests/test_interface.py::test_page_annonce_api_prete
tests/test_interface.py::test_page_annonce_api_prete
  DeprecationWarning: Setting the shape on a NumPy array has been deprecated
  in NumPy 2.5. As an alternative, create a new view using np.reshape.

=========================== short test summary info ===========================
XFAIL tests/test_jeu_or.py::test_pas_d_erreur_franche[ligne-11]
      négation complexe non captée par le modèle TF-IDF
XFAIL tests/test_jeu_or.py::test_pas_d_erreur_franche[ligne-21]
      ironie avec accumulation de termes positifs
132 passed, 2 xfailed, 9 warnings in 24.52s
```

Autres validations T12 : `ruff check .` → `All checks passed!` ; `mypy api` → `Success: no issues found in 4 source files`. La commande CI `pytest -q --cov=api --cov-report=term-missing --cov-fail-under=95` termine avec **132 passed, 2 xfailed**, **98,53 %** de couverture totale, seuil de 95 % atteint.

## Réponses aux questions

### Q1 — Cache Docker

Dans v1, `COPY . .` précède `RUN pip install -r requirements.txt` : un changement de `api/main.py` modifie la couche copiée, invalide toutes les couches suivantes et relance donc l'installation. Mesure : **77,52 s** après modification, contre **1,81 s** sans changement. En v2, `requirements.txt` est copié et installé avant `COPY api ./api` ; modifier le code laisse la couche des dépendances réutilisable (**1,75 s** mesuré). Modifier `requirements.txt` invalide au contraire la couche d'installation et relance pip (**72,81 s**).

### Q2 — Réseau Docker

(a) `127.0.0.1` dans un conteneur désigne sa boucle locale, pas l'interface joignable via le réseau Docker ou la publication de port. L'écoute sur `0.0.0.0` accepte les connexions sur les interfaces du conteneur ; la panne avec `127.0.0.1` a été reproduite sur le port publié 8002. (b) Dans le réseau Compose, `api` est le nom DNS du service API. `localhost` dans le conteneur UI désignerait le conteneur UI lui-même, et non le conteneur API.

### Q3 — Image multi-étapes

La v3 n'est pas plus petite : v2 fait **1 120 137 050 octets** (affichage Docker : 1,12 Go) et v3 **1 137 511 735 octets** (1,14 Go), soit environ **17,4 Mo** de plus. L'environnement Python et les dépendances d'exécution (notamment les bibliothèques de calcul et ML) constituent l'essentiel de l'image. Le multi-étapes réduit nettement la taille lorsque l'étape de construction contient de gros compilateurs, en-têtes ou caches qui ne sont pas nécessaires à l'exécution et que seule une petite sortie est copiée vers l'image runtime. Ici, les dépendances installées dans l'environnement virtuel sont toutes requises au runtime.

### Q4 — Modèle monté en volume

Avantages : le modèle peut être remplacé/versionné sans reconstruire ni redistribuer l'image de l'API ; la même image applicative peut servir avec plusieurs modèles et le modèle n'est pas dupliqué dans chaque image. Inconvénients : le déploiement dépend d'un volume correctement monté et du chemin `MODEL_PATH` ; l'image seule n'est pas autonome, et le modèle doit être distribué, protégé et synchronisé séparément. J'embarquerais le modèle dans l'image de production si je veux un artefact immuable et reproductible où version du code et version du modèle sont publiées et déployées ensemble.

### Q5 — Hygiène et secrets

Sans `.dockerignore`, le contexte mesuré atteint **1,89 Go** et l'image contenait `.venv` et `.env` : cela gonfle le transfert et l'image, et peut divulguer des secrets si le `.env` réel est inclus. Pour un appel à un service externe, je fournirais la clé à l'exécution via un gestionnaire de secrets de la plateforme (par exemple Docker secrets ou le coffre du système d'orchestration), avec accès limité au service ; je ne la mettrais ni dans le contexte, ni dans l'image, ni dans Git.

## Difficultés rencontrées

| Symptôme constaté | Cause | Correction / résultat |
|---|---|---|
| `appliquer_tp6.py` absent | Le kit Docker TP6 n'était pas dans le dépôt ; le kit retrouvé était celui d'un autre TP6. | Utilisation des sources TP6 officielles et création manuelle des fichiers attendus, après accord. |
| `FileNotFoundError: /models/sentiment.joblib absent ...` | Démarrage de l'image sans monter le volume du modèle. | Montage `models:/models:ro` et paramètre `MODEL_PATH`. |
| Connexion hôte interrompue avec écoute `127.0.0.1` | Le serveur n'écoutait que sur loopback à l'intérieur du conteneur. | Écoute sur `0.0.0.0` ; le port publié répond alors normalement. |
| Le premier build v1 était très lent et exposait `.env`/`.venv` à l'image. | Contexte de 1,89 Go sans `.dockerignore`. | `.dockerignore` ; contexte réduit à 3,09 kB lors du build mesuré, fichiers locaux absents de l'image. |
| Le premier contrôle de conformité ne passait que partiellement (8/20). | Les Dockerfiles final/UI, Compose et smoke test étaient absents ou incomplets. | Ajout des fichiers attendus ; les 20 contrôles de conformité passent ensuite. |
| Valeurs `UVICORN_LOG_LEVEL` sans effet sur la commande du serveur. | Le niveau était fixé par défaut et n'était pas transmis explicitement à Uvicorn. | Lecture du niveau dans l'API et transmission via `--log-level` à partir de la configuration Compose. |

## Répartition du travail du binôme — brouillon à compléter

- **Membre A :** *[À compléter par le binôme]*
- **Membre B :** *[À compléter par le binôme]*
