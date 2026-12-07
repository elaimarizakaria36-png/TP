# Semaine 4 : tests approfondis et qualité, notes du binôme

> Résultats réellement obtenus sur le poste du membre B (Windows).

## 1. Couverture

- Avant (étape A) : non mesurée. `pytest --cov=api --cov-report=term-missing` s'est
  arrêté à la collecte avec une erreur dans `tests/test_ui.py` : Windows a bloqué
  le chargement de `numpy.random._pcg64`, importé par pandas. Aucun rapport de
  couverture ni lignes manquantes n'a été produit.
- Après (étape D) : non mesurée pour la même raison. Le seuil de 95 % est configuré
  dans la CI, mais n'a pas été vérifié localement.

## 2. Défauts trouvés

| Symptôme | Test qui l'a révélé | Correction |
| --- | --- | --- |
| Un texte composé d'espaces pouvait franchir `min_length`, puis être rejeté avec une forme d'erreur différente. | Défaut relevé à l'inspection ; test `test_frontieres_du_contrat` ajouté, exécution modèle bloquée. Vérifié aussi par smoke test avec classifieur simulé. | Validateur Pydantic `field_validator` utilisant `str.strip()` ; toutes les erreurs de validation conservent le détail standard FastAPI. |
| Une `ValueError` levée par le modèle était renvoyée comme 422, comme si l'entrée était invalide. | Défaut relevé à l'inspection ; le test simulé `test_pannes_du_modele_repondent_500_sans_detail_interne` passe après correction. | Le schéma valide les entrées ; toute exception du prédicteur est journalisée et répond 500 avec un détail générique. |
| Les classes du modèle chargé n'étaient pas contrôlées, et `.upper()` ne garantissait pas le contrat d'étiquettes. | `test_classes_de_modele_inattendues_refusent_le_chargement` passe avec un faux modèle. | Correspondance explicite des classes et validation au démarrage ; contrat `Literal` partagé avec le modèle Pydantic. |

## 3. Seuil d'abstention

- Seuil retenu dans `api/model.py` : 0,60, cohérent avec le seuil d'incertitude de
  l'interface. La courbe n'a pas pu être calculée : `python src/courbe_seuil.py`
  est bloqué à l'import de NumPy. Part envoyée à un humain et erreurs évitées :
  non mesurées.
- Pour un texte hors vocabulaire, TF-IDF produit un vecteur nul ; le classifieur
  ne dispose alors que de son biais appris. Le comportement effectif du modèle
  n'a pas pu être mesuré sur ce poste.

## 4. Jeu d'or

- `data/jeu_or.csv` contient 20 avis distincts, dont 13 difficiles ; aucune erreur
  n'a été déclarée connue. Les prédictions, abstentions et erreurs franches ne sont
  pas mesurées : `python src/bilan_jeu_or.py` ne peut pas charger NumPy/le modèle.

## 5. Outils statiques

- Au départ : Ruff a signalé 15 erreurs ; Mypy a répondu `Success: no issues found
  in 4 source files`. Après correction : `ruff check .` affiche `All checks passed!`
  et `mypy api` affiche `Success: no issues found in 4 source files`.
- Ruff avait signalé notamment un défaut de gestion d'exception (`B904`) ; Mypy
  n'avait pas détecté le contrat imprécis des dictionnaires. Le contrôle statique
  ne remplace pas les tests comportementaux.

## 6. Contrôles du membre B

- Branche `membre-b-tp4`, créée depuis `origin/main` (`b04282c`). `git fetch origin`
  a confirmé que la branche partagée ne contenait ni l'API TP3 ni les livrables TP4.
  Les kits TP3 et TP4 ont été appliqués sans écraser les fichiers déjà présents.
- `python -m pip install -r requirements-dev.txt` a installé les versions épinglées.
  Les conflits transitifs initiaux ont été résolus dans le venv ; `pip check` répond
  `No broken requirements found`.
- `python src/train.py` échoue avant l'entraînement : Windows bloque le chargement
  de l'extension native NumPy `_pcg64`. Le poste utilise Python 3.12.10, alors que
  le prérequis du kit TP3 est Python 3.11 ; `py -0p` ne liste que 3.12 et 3.15.
  `models/metrics.json` est resté inchangé (source `allocine`) ; aucun modèle de
  démonstration n'a été généré.
- `pre-commit install` a installé le crochet. `pre-commit run --all-files` : Ruff et
  Mypy passent. Un essai de commit avec `import os` inutilisé a été refusé par Ruff
  (F401) ; aucun commit n'a été créé.
- Tests ciblés : `1 failed, 5 passed, 17 errors, 1 warning` en 5,98 s. Les tests
  d'intégration simulés passent ; ceux qui chargent le modèle échouent sur le
  blocage NumPy. Le smoke test avec classifieur simulé a confirmé les réponses 200,
  422 au format FastAPI et 500 sans détail interne.
- Les contrôles isolés de démarrage/pannes/classes/seuil ont donné `5 passed,
  1 deselected, 1 warning` ; `test_jeu_or_complet` a donné `1 passed`. Avec les
  tests de cadrage et d'environnement : `34 passed, 2 failed`, les échecs étant
  les imports pandas et scikit-learn bloqués par la même DLL.
- La suite complète et la commande de couverture s'arrêtent à la collecte sur
  `tests/test_ui.py` avec la même erreur DLL. Aucun pourcentage de couverture n'est
  donc revendiqué. Le journal TP1-TP5 fourni était absent du dépôt ; sa copie a été
  ajoutée et seule la section « Membre B, après le TP4 » a été complétée.

**À faire pour valider complètement** : utiliser un environnement Python 3.11 où
les extensions NumPy/SciPy autorisées se chargent, relancer `python src/train.py`,
les tests et la couverture à 95 %, puis vérifier les résultats réels du jeu d'or
et de la courbe d'abstention. Aucun push, PR ou commit final n'a été effectué.
