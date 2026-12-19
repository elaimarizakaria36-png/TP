# Guide de dépannage (FAQ & Erreurs courantes)

Ce document réunit les causes et solutions aux problèmes fréquents rencontrés sur les TP1, TP2 et TP3.

---

## 1. Problèmes d'environnement et de tests (TP1)

### `test_virtualenv_active` échoue
- **Cause :** pytest est lancé avec l'interpréteur Python global du système et non celui du venv.
- **Solution :** Activer l'environnement virtuel avant de lancer pytest, ou exécuter explicitement :
  ```bash
  .venv\Scripts\python.exe -m pytest -q    # Windows
  .venv/bin/python -m pytest -q           # Linux / macOS
  ```

### `ModuleNotFoundError: pandas` ou `scikit-learn`
- **Cause :** Les dépendances n'ont pas été installées dans l'environnement virtuel actif.
- **Solution :**
  ```bash
  pip install -r requirements.txt
  ```

### `1 auteur(s) de commits, 2 attendus`
- **Cause :** Un seul membre a commité, ou les deux membres ont utilisé le même `user.name` dans git config.
- **Solution :** Chaque membre règle son `user.name` avec `git config user.name "Prénom Nom"` puis effectue un commit distinct.

### `.venv/ a été commité au moins une fois`
- **Cause :** Le dossier d'environnement virtuel n'était pas ignoré lors d'un `git add`.
- **Solution :**
  ```bash
  git rm -r --cached .venv
  git commit -m "Nettoyage : suppression de .venv du suivi Git"
  ```

---

## 2. Problèmes liés au modèle (TP2)

### `FileNotFoundError: models/sentiment.joblib absent`
- **Cause :** Le modèle n'a pas encore été entraîné sur la machine locale.
- **Solution :**
  ```bash
  python src/make_demo.py
  python src/train.py
  ```

### `F1 macro sous le seuil 0.85`
- **Cause :** Pipeline entraîné sur un échantillon incomplet ou sans équilibrage des classes.
- **Solution :** Vérifier que `make_demo.py` a bien produit 290 avis, puis relancer `train.py`.

---

## 3. Problèmes liés à l'interface Streamlit (TP3)

### Port 8501 déjà occupé
- **Cause :** Une instance précédente de Streamlit est toujours active en arrière-plan.
- **Solution :** Lancer sur un autre port :
  ```bash
  streamlit run ui/app.py --server.port 8502
  ```

### `FileNotFoundError` dans l'interface Streamlit
- **Cause :** Le modèle binaire n'est pas présent dans `models/`.
- **Solution :** Exécuter `python src/train.py` dans un terminal à la racine du projet, puis recharger la page du navigateur.
