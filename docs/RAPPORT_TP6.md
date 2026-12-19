# Rapport de TP6 : conteneuriser l'API et la déployer avec Docker Compose

Binôme : ............................................   Date : 19/12/2026

Environnement de mesure : Linux, Docker Engine 29.9.3, Docker Compose v5.7.1, image de base `python:3.12-slim`.
Le dépôt utilise le modèle `models/sentiment.joblib` (nom hérité des TP précédents) : `MODEL_PATH` vaut donc
`/models/sentiment.joblib` dans le conteneur, comme l'attendent les tests du kit.

## 1. Mesures

| Mesure | Valeur | Contrôle |
|---|---|---|
| Contexte envoyé à Docker, build v1 sans .dockerignore | 431,57 Mo (`.venv` local de 442 Mo inclus) | T3 |
| Contexte envoyé à Docker, build v1 avec .dockerignore | 2,58 ko | T3 |
| Fichier .env visible dans l'image v1 construite sans .dockerignore (oui/non) | oui (`.env` et `.venv` dans `/app`, 443 Mo) | T3 |
| Taille de l'image v1 | 761 Mo (dont couche `pip install` : 407 Mo) | T4 |
| Temps de build v1 à froid (s) | 43,8 s (0,44 s relancé sans changement) | T4 |
| Temps de build v1 après modification de api/main.py (s) | 42,8 s | T4 |
| Taille de l'image v2 | 590 Mo (couche `pip install` : 318 Mo) | T5 |
| Temps de build v2 à froid (s) | 39,5 s | T5 |
| Temps de build v2 après modification de api/main.py (s) | 0,77 s (`RUN pip install ... CACHED`) | T5 |
| Temps de build v2 après modification de requirements-api.txt (s) | 38,8 s | T5 |
| Taille de l'image v3 (multi-étapes) | 608 Mo | T7 |

Autres relevés :

- Image de base `python:3.12-slim` : 180 Mo. Environnement virtuel `/opt/venv` de la v3 : 316 Mo, dont scipy 109 Mo,
  scikit-learn 56 Mo, numpy 66 Mo (code et bibliothèques natives).
- T6 : `GET /health` donne `{"status":"OK","model":"tfidf-logreg (TP2, models/sentiment.joblib)"}`,
  `POST /predict` donne `{"label":"POSITIVE","score":0.694}` pour « Excellent produit je recommande vivement »,
  `docker exec api-tp6 id` donne `uid=10001(appuser) gid=10001(appuser)`, état `healthy`.
  Les logs contiennent `Modèle chargé depuis /models/sentiment.joblib` puis `Application startup complete`.
- Panne 1 (sans volume) : `FileNotFoundError: /models/sentiment.joblib non trouvé`, le conteneur s'arrête aussitôt.
- Panne 2 (uvicorn sur 127.0.0.1) : `curl: (56) Recv failure: Connection reset by peer` alors que le conteneur tourne.
- T9, expérience (prédiction : `ui` ne démarrera pas car l'API ne deviendra jamais `healthy`) : confirmé.
  `Container sentiment-app-ui-1 not started: condition "service_healthy" of service "api" not met`,
  `dependency failed to start: container sentiment-app-api-1 is unhealthy` ; `api` en `Restarting (1)`, `ui` en `Created`.
- T10 : en passant `UVICORN_LOG_LEVEL=warning` dans `.env`, Compose recrée l'API (`Container sentiment-app-api-1 Recreate`),
  les journaux d'accès `GET /health ... 200 OK` disparaissent, et `env` dans le conteneur montre
  `MODEL_PATH=/models/sentiment.joblib` et `UVICORN_LOG_LEVEL=warning`. Aucune reconstruction d'image.
- T11 : `docker compose config --services` liste `api` et `ui` seulement ; avec `--profile tracking`, `mlflow` s'ajoute.

## 2. Test de réception

```
== Test de réception TP6 ==
1) Démarrage : docker compose up -d --wait --wait-timeout 180 --build
  [OK    ] docker compose up --wait (services healthy)
2) API
  [OK    ] GET /health répond 200 (code 200)
  [OK    ] l'API annonce son modèle ({"status":"OK","model":"tfidf-logreg (TP2, models/sentiment.joblib)"})
  [OK    ] POST /predict avis positif (pas NEGATIVE) ({"text":"Livraison rapide, produit conforme, très satisfait","label":"POSITIVE",)
  [OK    ] POST /predict avis négatif (pas POSITIVE) ({"text":"Produit cassé et service injoignable, à fuir","label":"NEGATIVE","score)
  [OK    ] POST /predict texte vide refusé (422) (code 422)
3) Interface
  [OK    ] Streamlit répond (/_stcore/health) (code 200)
4) Hygiène de l'image
  [OK    ] l'API ne tourne pas en root (uid 10001)
  [OK    ] aucun .env dans l'image

5) Arrêt : docker compose down

Résultat : 9/9 vérifications réussies
```

Tests : `pytest -q tests/test_api.py tests/test_tp6_conformite.py` donne **32 passed** (12 tests de l'API de ce dépôt
et 20 tests de conformité). La suite complète `pytest -q` donne 80 passed, 5 skipped, 1 failed : l'échec
`tests/test_jeu_or.py::test_jeu_or_complet` existait avant le TP6 (fichier `data/jeu_or.csv` absent du dépôt) et
ne concerne pas Docker.

## 3. Réponses aux questions

1. **Cache.** Docker réutilise une couche tant que l'instruction et ses entrées sont identiques ; pour `COPY`, l'entrée
   est la somme de contrôle des fichiers copiés. Dès qu'une couche change, toutes les suivantes sont reconstruites.
   En v1, `COPY . .` précède `pip install` : un commentaire dans `api/main.py` change la somme de contrôle de
   `COPY . .`, donc `pip install` est rejoué (42,8 s contre 43,8 s à froid). En v2, on copie seulement
   `requirements-api.txt` avant `pip install`, et le code après : modifier `api/main.py` n'invalide que la couche
   `COPY api ./api` (0,77 s, `pip install` marqué `CACHED`). Si l'on modifie `requirements-api.txt` en v2, la couche
   `COPY requirements-api.txt` change, donc `pip install` et tout ce qui suit sont refaits (38,8 s mesurés).
2. **Réseau.** (a) Chaque conteneur a sa propre interface réseau. `127.0.0.1` dans le conteneur, c'est le conteneur
   lui-même : la redirection de port de Docker arrive par l'interface du réseau du conteneur, pas par sa boucle
   locale, donc un serveur lié à `127.0.0.1` est injoignable de l'hôte (panne 2 : `Connection reset by peer`).
   `0.0.0.0` écoute sur toutes les interfaces. Sur le poste, `127.0.0.1` suffit car client et serveur partagent la
   même machine. (b) Dans le conteneur `ui`, `localhost` désigne le conteneur `ui`, où rien n'écoute sur 8000. Sur le
   réseau `backend` créé par Compose, le DNS interne de Docker résout le nom du service `api` vers l'adresse du
   conteneur de l'API, d'où `http://api:8000`.
3. **Multi-étapes.** Non : la v3 fait 608 Mo contre 590 Mo pour la v2 (18 Mo de plus). L'essentiel de l'image, ce sont
   les dépendances Python (316 Mo dans `/opt/venv`, surtout scipy, scikit-learn et numpy) et l'image de base (180 Mo).
   Toutes les dépendances s'installent depuis des roues précompilées : l'étape `builder` n'installe aucun compilateur
   à jeter, et l'environnement virtuel ajoute sa propre copie de pip, d'où le léger surcoût. Les deux étapes réduisent
   fortement la taille quand la construction a besoin d'outils lourds absents à l'exécution : compilateur (`gcc`,
   `build-essential`), en-têtes de développement pour compiler une dépendance depuis les sources, ou chaîne de
   build (Node pour un front-end, Rust, etc.). On les installe dans `builder` et seul le résultat passe dans `runtime`.
4. **Modèle en volume.** Avantages : on change de modèle sans reconstruire ni republier l'image (un nouveau
   `sentiment.joblib` suffit, un redémarrage le recharge) ; l'image reste petite, générique et ne contient pas un
   artefact versionné par DVC ; plusieurs conteneurs partagent le même fichier, en lecture seule (`:ro`).
   Inconvénients : l'image ne démarre pas seule (panne 1 si le volume manque, ou dossier créé vide par Docker) ; le
   couple code et modèle n'est plus figé, on peut faire tourner un code avec un modèle incompatible, et la
   reproductibilité dépend du contenu de l'hôte. En production, je l'embarquerais dans l'image quand on déploie sur
   un orchestrateur sans stockage partagé (Kubernetes, Cloud Run) et qu'on veut une image immuable et traçable :
   une étiquette d'image = une version de code + une version de modèle, retour arrière par simple changement
   d'étiquette (voir l'extension).
5. **Hygiène et secrets.** Observé en T3 sans `.dockerignore` : (1) le fichier `.env` (avec `API_KEY`) est copié dans
   `/app` : quiconque récupère l'image (registre, `docker save`) lit les secrets, et ils restent dans la couche même si
   on les supprime plus tard ; (2) le contexte fait 431,57 Mo au lieu de 2,58 ko, à cause de `.venv` (et de `.git`,
   des données, des tests) : build plus lent, image de 443 Mo dans `/app`, et un `.venv` compilé pour l'hôte qui
   peut masquer ou casser les dépendances de l'image ; l'historique `.git` part aussi dans l'image. Pour une clé
   secrète : jamais dans `ENV` ou `ARG` (visibles dans `docker history`), ni dans Git. On la fournit à l'exécution :
   `.env` local ignoré par Git et chargé par `env_file`, ou mieux un secret Compose (`secrets:` monté en fichier dans
   `/run/secrets/`), ou le gestionnaire de secrets de la plateforme (secrets GitHub Actions, Vault, secret
   Kubernetes). Si la clé est nécessaire au build, `RUN --mount=type=secret`, qui ne laisse rien dans les couches.

## 4. Difficultés rencontrées

| Symptôme (message exact) | Cause | Correction |
|---|---|---|
| `failed to connect to the docker API at unix:///var/run/docker.sock; ... no such file or directory` | Le démon Docker n'était pas démarré sur la machine de travail | Démarrage de `dockerd`, puis `docker info` vérifié |
| `ERROR: Could not find a version that satisfies the requirement fastapi==0.115.* (from versions: none)` pendant `RUN pip install` | Le réseau de la machine passe par un proxy HTTPS d'entreprise qui réécrit les certificats : le conteneur de build n'avait ni l'accès au proxy ni son certificat | Build avec `--network=host --build-arg HTTPS_PROXY=...` et image de base locale complétée par le certificat du proxy. Rien de cela n'est dans le dépôt : sur un poste sans proxy, le `Dockerfile` marche tel quel |
| Premier relevé du contexte v1 : `transferring context: 1.21MB` alors que `.venv` pèse 442 Mo | BuildKit n'envoie que les différences par rapport au build précédent (le premier build, échoué, avait déjà transféré `.venv`) | `docker builder prune -af` puis nouveau build : 431,57 Mo |
| `docker pull ghcr.io/mlflow/mlflow:v3.4.0` : `Forbidden (agent proxy: no rule or network setting allows this host)` | Le proxy de la machine de travail bloque le domaine de téléchargement de ghcr.io | Service `mlflow` validé par `docker compose --profile tracking config` et par les tests de conformité ; démarrage réel à refaire sur un poste avec accès à ghcr.io (`docker compose --profile tracking up -d mlflow`, puis `http://localhost:5000` doit répondre 200) |
| Extension, premier build : `failed to calculate checksum ... "/models/sentiment.joblib": not found` | `.dockerignore` exclut `models/`, le fichier n'est donc pas dans le contexte | Fichier `Dockerfile.autonome.dockerignore` propre à ce Dockerfile, voir section 5 |
| `FAILED tests/test_jeu_or.py::test_jeu_or_complet` | Antérieur au TP6 : `data/jeu_or.csv` absent | Hors du périmètre du TP6, laissé tel quel |

## 5. Extension (facultative)

`Dockerfile.autonome` part de `sentiment-api:tp6` et ajoute
`COPY --chown=appuser:appuser models/sentiment.joblib /models/sentiment.joblib`.

La première tentative échoue (`"/models/sentiment.joblib": not found`) : `.dockerignore` exclut `models/`, donc le
modèle n'est jamais envoyé dans le contexte de build. Plutôt que de retirer `models/` de `.dockerignore` (ce qui
ferait entrer le modèle dans le contexte de toutes les images), j'ai ajouté `Dockerfile.autonome.dockerignore` :
BuildKit utilise en priorité le fichier `<nom du Dockerfile>.dockerignore` placé à côté du Dockerfile. C'est une
copie de `.dockerignore` avec une seule exception, `!models/sentiment.joblib`. Le `.dockerignore` principal est inchangé.

Vérification :

```
docker build -f Dockerfile.autonome -t sentiment-api:autonome .
docker run -d --name auto -p 8002:8000 sentiment-api:autonome      # aucun -v
curl -s http://localhost:8002/health
{"status":"OK","model":"tfidf-logreg (TP2, models/sentiment.joblib)"}
docker exec auto ls -l /models
-rw-r--r-- 1 appuser appuser 11761 Dec 19 15:47 sentiment.joblib
```

## 6. Répartition du travail

| Membre | Contributions |
|---|---|
| | |
| | |
