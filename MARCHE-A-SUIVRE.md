# Marche à suivre globale : TP1, TP2 et TP3

Ce guide récapitule les étapes d'exécution et de validation du projet `sentiment-app`.

---

## 1. TP1 — Cadrage, environnement et Git

1. **Environnement virtuel :**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # ou .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. **Diagnostic de conformité :**
   ```bash
   python scripts/check_setup.py
   ```
   *Attendu : 0 erreur.*
3. **Fiches de cadrage :**
   Remplir `docs/cadrage/cas1-pharmacie.md`, `cas2-reglement.md`, `cas3-avis-negatifs.md`.
4. **Validation TP1 :**
   ```bash
   pytest tests/test_cadrage.py tests/test_environment.py tests/test_git_history.py -q
   ```
   *Attendu : 38 passed.*

---

## 2. TP2 — Modèle de classification de sentiment

1. **Génération du jeu de données synthétique :**
   ```bash
   python src/make_demo.py
   ```
   *Attendu : 290 avis (145 positifs, 145 négatifs) dans `data/demo_reviews.csv`.*
2. **Entraînement du modèle :**
   ```bash
   python src/train.py              # sur données demo
   python src/train.py --allocine   # sur le jeu Allociné (20 000 avis)
   ```
   *Produit : `models/sentiment.joblib` (non versionné) et `models/metrics.json` (versionné).*
3. **Évaluation et matrice de confusion :**
   ```bash
   python src/evaluate.py
   ```
4. **Validation TP2 :**
   ```bash
   pytest tests/test_model.py -q
   pytest -q
   ```
   *Attendu : 42 passed.*

---

## 3. TP3 — Interface Streamlit et seuil d'incertitude

1. **Lancement de l'application web :**
   ```bash
   streamlit run ui/app.py
   ```
   *Disponible sur http://localhost:8501.*
2. **Vérification du seuil d'incertitude :**
   - Un avis à moins de 60 % de confiance affiche « à vérifier ».
3. **Validation TP3 :**
   ```bash
   pytest tests/test_ui.py -q
   pytest -q
   ```
   *Attendu : 45 passed.*
4. **Compte rendu :**
   Consulter et finaliser `docs/compte-rendu.md`.
