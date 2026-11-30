# sentiment-app : dépôt du binôme

Application fil rouge du cours *Développement et déploiement d'applications intelligentes*.

Ce dépôt couvre les trois séances du projet : cadrage, modèle de sentiment, et interface Streamlit.

## Installation (3 commandes)

```bash
python -m venv .venv
source .venv/bin/activate
# Windows PowerShell : .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Vérifier son installation

```bash
python scripts/check_setup.py
pytest -q
```

La démarche complète de test, étape par étape, est dans `TESTS.md`.

## Structure

```text
sentiment-app/
├── README.md
├── requirements.txt
├── .gitignore
├── data/           # Jeux de données (sample_reviews.csv, demo_reviews.csv)
├── models/         # Modèles entraînés (jamais dans Git) + metrics.json
├── app/            # API FastAPI (TP3)
├── ui/             # Interface Streamlit (TP3)
├── src/            # Scripts : train.py, evaluate.py, predict.py, make_demo.py
├── tests/          # Tests pytest (cadrage, environnement, git, modèle, ui)
├── scripts/        # Scripts utilitaires (check_setup.py, setup.ps1)
├── notebooks/      # Notebooks Colab (TP2, TP3)
└── docs/
    ├── cadrage/    # Fiches de cadrage (TP1)
    └── compte-rendu.md  # Compte rendu global (TP1 à TP3)
```

## Membres du binôme

| Rôle | Nom | Identifiant GitHub |
|---|---|---|
| Membre A | Mohammed Haitham Msika | [@haithammsika05](https://github.com/haithammsika05) |
| Membre B | Zakaria Elaimari | [@zakaria-elaimari](https://github.com/zakaria-elaimari) |

---

## Ce que Mohammed Haitham Msika (Membre A) a fait

### TP1 — Cadrage et environnement
- Création du dépôt GitHub privé et configuration des accès
- Initialisation Git (`git init`, premier commit, push sur `main`)
- Mise en place de l'environnement Python : création du venv `.venv`, installation des dépendances
- Génération du fichier `requirements.lock`
- Rédaction de la fiche de cadrage **cas1-pharmacie.md** (approche : règles métier)

### TP2 — Modèle de classification de sentiment
- Écriture du script `src/train.py` : pipeline TF-IDF + Régression Logistique (scikit-learn)
- Découpage train/test stratifié avant vectorisation pour éviter la fuite de données
- Entraînement du modèle sur le jeu de démonstration et le jeu public Allociné (20 000 avis)
- Génération de `models/metrics.json` (F1-macro, accuracy, recall négatif)
- Écriture du script `src/evaluate.py` : matrice de confusion et affichage des erreurs

### TP3 — Interface et déploiement
- Développement de l'interface Streamlit (`ui/app.py`) : onglet avis unitaire, onglet lot CSV, onglet aide
- Implémentation du **seuil d'incertitude à 60 %** : avis "à vérifier" par un agent si la confiance est insuffisante
- Écriture des fonctions helpers (`ui/helpers.py`) : chargement du modèle, classification, prédiction par lot
- Rédaction du compte rendu global (`docs/compte-rendu.md`)

---

## Ce que Zakaria Elaimari (Membre B) a fait

### TP1 — Cadrage et environnement
- Rédaction de la fiche de cadrage **cas2-reglement.md** (approche : RAG)
- Rédaction de la fiche de cadrage **cas3-avis-negatifs.md** (approche : machine learning)
- Vérification des tests pytest (`pytest tests/test_cadrage.py`)
- Revue de la structure du dépôt et du `.gitignore`

### TP2 — Modèle de classification de sentiment
- Lecture et analyse de la matrice de confusion
- Identification des cas d'erreurs : avis mitigés, sarcasme, manque de contexte
- Participation au choix des hyperparamètres du pipeline (ngram_range, min_df)
- Test du script `src/evaluate.py` et vérification des métriques

### TP3 — Interface et déploiement
- Tests manuels de l'interface Streamlit (avis unitaires et fichier CSV)
- Validation du seuil d'incertitude et de son effet sur le nombre d'avis renvoyés à l'agent
- Vérification de la CI GitHub Actions (onglet Actions, statut vert)

---

## Objectifs accomplis

### TP1 — Cadrage et environnement
- [x] Création du dépôt Git et premier commit
- [x] Publication du projet sur GitHub
- [x] Préparation de l'environnement Python (venv `.venv`)
- [x] Trois fiches de cadrage remplies et validées par `pytest`
- [x] `pytest -q` : 38 passed
- [x] Un commit par membre du binôme

### TP2 — Modèle de classification
- [x] Pipeline TF-IDF + Régression Logistique entraîné
- [x] Découpage train/test avant vectorisation
- [x] `models/metrics.json` généré et versionné
- [x] Matrice de confusion analysée

### TP3 — Interface et déploiement
- [x] Interface Streamlit fonctionnelle (`ui/app.py`)
- [x] Seuil d'incertitude à 60 % implémenté
- [x] Compte rendu global rédigé (`docs/compte-rendu.md`)