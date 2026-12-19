# Compte rendu global des TP1 à TP3

**Binôme :** Mohammed Haitham Msika ([@haithammsika05](https://github.com/haithammsika05)) et Zakaria Elaimari ([@zakaria-elaimari](https://github.com/zakaria-elaimari))  
**Dépôt :** [https://github.com/haithammsika05/sentiment-app-Copier](https://github.com/haithammsika05/sentiment-app-Copier)  
**Date :** 19/10/2026  

---

## 1. Le besoin et son cadrage

Dans le cadre d'une plateforme de commerce en ligne ou d'avis clients, le volume quotidien des retours textuels dépasse la capacité de lecture immédiate d'une équipe de service après-vente. Les avis très négatifs ou signalant des anomalies graves (colis non reçus, articles défectueux, mécontentement sévère) risquent d'être noyés au milieu d'avis neutres ou élogieux, dégradant l'expérience client et la réactivité de l'entreprise. L'objectif métier est donc de classifier automatiquement et en continu les avis entrants en deux catégories (`positive` et `negative`) afin d'isoler et de traiter en priorité les insatisfactions critiques.

Pour formaliser ce besoin au TP1 (fiche `cas3-avis-negatifs.md`), nous avons confronté les quatre approches de l'ingénierie logicielle intelligente : les règles métier, le machine learning supervisé classique, le RAG (Retrieval-Augmented Generation) et le modèle de fondation génératif seul. L'approche retenue est le **Machine Learning supervisé**. Cette décision s'appuie sur la grille d'arbitrage à quatre critères :
- **(a) Données étiquetées :** Nous disposons d'historiques d'avis clients déjà qualifiés (notes associées, classifications antérieures, jeux ouverts type Allociné), ce qui permet l'apprentissage statistique d'un vocabulaire discriminatoire sans nécessiter de base documentaire structurée.
- **(c) Coût par requête :** Face à des milliers d'avis quotidiens, un pipeline statistique scikit-learn (TF-IDF et régression logistique) s'exécute en quelques millisecondes sur CPU pour un coût marginal nul, évitant les coûts élevés en tokens et en infrastructure d'un LLM génératif externe.
- **(d) Conséquence d'une erreur :** Une erreur de classification (un avis négatif classé positif) retarde la prise en charge mais ne met pas en danger la vie humaine comme dans le cas médical (cas 1). Ce risque est parfaitement amorti par un contrôle humain périodique et l'introduction d'un seuil d'incertitude orientant les cas douteux vers un agent.
- **(b) Vérifiabilité :** Même si le modèle est probabiliste, les poids des n-grammes de la régression logistique permettent d'expliquer les termes qui ont fait basculer le verdict, contrairement à une génération libre opaque.

---

## 2. L'architecture du dépôt

La structure du projet a été pensée pour répondre aux standards du génie logiciel et du MLOps en séparant les responsabilités et en distinguant strictement ce qui relève du code versionné de ce qui relève des artefacts éphémères :

```text
sentiment-app/
├── README.md                 # Documentation du projet, tableau du binôme et répartition
├── requirements.txt          # Dépendances figées (versions exactes avec ==)
├── requirements.lock         # Figeage strict de l'environnement local
├── .gitignore                # Règles d'exclusion Git strictes
├── .env.example              # Gabarit des variables d'environnement sans secrets
├── pytest.ini                # Configuration du framework de test
├── .editorconfig             # Standardisation de l'indentation et des fins de ligne
├── data/
│   ├── .gitkeep              # Maintient le dossier dans Git
│   ├── sample_reviews.csv    # Échantillon de 10 avis de démonstration
│   └── demo_reviews.csv      # 290 avis générés (exclus de Git par .gitignore)
├── models/
│   ├── .gitkeep              # Maintient le dossier dans Git
│   ├── metrics.json          # Métriques chiffrées officielles (versionné dans Git)
│   └── sentiment.joblib      # Artefact binaire du modèle (exclu de Git par .gitignore)
├── src/                      # Logique métier et scripts d'entraînement
│   ├── make_demo.py          # Génération du jeu synthétique de 290 avis
│   ├── train.py              # Pipeline TF-IDF + Régression logistique reproductible
│   ├── evaluate.py           # Matrice de confusion et analyse d'erreurs
│   └── predict.py            # Fonction unitaire predict() avec cache lru_cache
├── ui/                       # Interface utilisateur Streamlit
│   ├── app.py                # Affichage Streamlit pur (aucun calcul statistique)
│   └── helpers.py            # Fonctions pures : chargement, seuil d'incertitude, lot
├── tests/                    # 45 tests automatisés (environnement, cadrage, git, modèle, ui)
├── scripts/                  # Scripts d'initialisation et de diagnostic (check_setup.py)
└── docs/                     # Documentation et fiches de cadrage
    ├── cadrage/              # Les fiches cas1, cas2, cas3
    ├── semaine2.md           # Analyse des erreurs du TP2
    ├── semaine3.md           # Analyse du seuil d'incertitude du TP3
    └── compte-rendu.md       # Synthèse générale
```

### Pourquoi `models/metrics.json` est-il dans Git alors que `models/sentiment.joblib` ne l'est pas ?
C'est un principe fondamental du MLOps :
1. **`models/sentiment.joblib` est un artefact binaire lourd, recompilable à tout moment.** Le versionner alourdirait inutilement l'historique Git (plusieurs mégaoctets à chaque exécution), créerait des conflits impossibles à fusionner par diff textuel, et poserait des problèmes de sécurité et de dépendance d'architecture. Comme le code d'entraînement (`src/train.py`) et la graine aléatoire (`random_state=42`) sont figés, le modèle est parfaitement reproductible.
2. **`models/metrics.json` est un fichier texte léger contenant l'évaluation objective du modèle.** Il permet à l'intégration continue (GitHub Actions) de vérifier les performances (F1-score $\ge 0{,}85$) sur une machine virtuelle vierge sans devoir réentraîner le modèle ni télécharger de gros jeux de données. De plus, il permet de tracer l'évolution des performances dans l'historique Git via un simple `git diff`.

---

## 3. Le modèle

### Pipeline et démarche méthodologique
Le modèle implémenté dans `src/train.py` repose sur un pipeline Scikit-Learn sérialisé :
- **Extraction textuelle :** `TfidfVectorizer` avec un découpage en unigrammes et bigrammes (`ngram_range=(1, 2)`), un seuil de fréquence minimale (`min_df=2`) et une pondération logarithmique des fréquences (`sublinear_tf=True`).
- **Classifieur :** `LogisticRegression` avec un paramètre de régularisation par défaut, un rééquilibrage automatique des classes (`class_weight="balanced"`), 1 000 itérations maximales et une graine fixée (`random_state=42`).

> **Règle méthodologique vitale :** Le découpage train/test stratifié (`train_test_split(..., test_size=0.2, random_state=42, stratify=y)`) est réalisé **strictement avant** la vectorisation TF-IDF. Vectoriser l'ensemble du corpus avant le split introduirait une fuite de données (*data leakage*) : le vectoriseur apprendrait le vocabulaire et les fréquences de documents du jeu de test, gonflant artificiellement les métriques d'évaluation.

### Résultats chiffrés obtenus

| Jeu de données | Avis totaux | Vocabulaire | F1 macro | Exactitude (Accuracy) | Rappel négatif | Rappel positif |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Démonstration (`demo`)** | 290 | 316 termes | **0.879** | 87.9 % | 0.931 (27/29) | 0.828 (24/29) |
| **Allociné (vrai jeu)** | 20 000 | 149 529 termes | **0.920** | 92.0 % | 0.911 (1860/2041) | 0.930 (1822/1959) |

### Analyse des matrices de confusion

#### 1. Jeu de démonstration (58 avis de test)
```text
                  Prédit négatif    Prédit positif
Vérité négatif          27                 2
Vérité positif           5                24
```
- **Ligne 1 (Vérité négative, 29 avis) :** 27 avis négatifs sont correctement détectés (vrais négatifs). 2 avis négatifs sont classés à tort positifs (faux positifs). Le rappel sur la classe critique négative atteint **93,1 %**, satisfaisant l'objectif d'interception des clients insatisfaits.
- **Ligne 2 (Vérité positive, 29 avis) :** 24 avis positifs sont fidèlement reconnus. 5 avis positifs sont classés négatifs (faux négatifs).

#### 2. Jeu Allociné (4 000 avis de test)
```text
                  Prédit négatif    Prédit positif
Vérité négatif         1 860              181
Vérité positif           137            1 822
```
- **Ligne 1 (Vérité négative, 2 041 avis) :** 1 860 vrais négatifs et 181 faux positifs, soit un rappel négatif de **91,1 %**.
- **Ligne 2 (Vérité positive, 1 959 avis) :** 1 822 vrais positifs et 137 faux négatifs, soit un rappel positif de **93,0 %**.
Le passage au jeu réel multiplie la taille du vocabulaire par 470 et fait grimper le F1-macro de **0,879 à 0,920**, démontrant l'excellente capacité de généralisation de la régression logistique sur corpus dense.

---

## 4. L'analyse des erreurs

Sur le jeu de démonstration, le modèle commet **7 erreurs sur 58 avis** de test. Sur le jeu Allociné, il en commet **318 sur 4 000**. L'inspection minutieuse des exemples erronés met en lumière les limites intrinsèques de la représentation en sac de mots (*bag-of-words*) :

### Exemple concret issu de nos données
Considérons l'avis suivant, tiré de notre jeu d'évaluation :
> *« Taille trop petite et retour payant au déballage, sauf que ensuite produit conforme à la description, très satisfait »*  
> **Vérité :** `positive` | **Prédiction du modèle :** `negative`

### Le mécanisme qui produit l'erreur
Un modèle TF-IDF avec régression logistique projette le texte sous la forme d'un vecteur d'occurrences pondérées de n-grammes indépendants. Dans la phrase ci-dessus :
- Les termes péjoratifs sont abondants : *« trop petite »*, *« retour payant »*, *« déballage »*.
- Les termes élogieux sont également présents : *« produit conforme »*, *« très satisfait »*.

Le modèle fait la somme des coefficients associés à ces n-grammes. Or, le modèle **ignore l'ordre séquentiel et la hiérarchie syntaxique de la phrase**. Il ne perçoit pas que le connecteur d'opposition *« sauf que ensuite »* inverse le sentiment initial et donne à la conclusion sa valeur définitive. La masse de mots négatifs au début l'emporte statistiquement dans la somme pondérée, conduisant à une mauvaise prédiction.

Le phénomène inverse se produit sur les avis ironiques ou ceux commençant poliment avant de dénoncer un défaut majeur (*« Service impeccable et livraison en avance sur le papier, sauf que ensuite produit cassé à l'arrivée »* classé `positive` alors qu'il est `negative`).

### Ce qu'il faudrait pour corriger
Pour résoudre ces ambiguïtés, il est nécessaire de passer à des **représentations contextuelles denses (Transformers)**, telles que **CamemBERT** ou **FlauBERT** (prévues en semaine 9). Ces architectures encodent l'attention réciproque entre chaque mot et son contexte gauche/droite, capturant le pivot sémantique introduit par les conjonctions adversatives. Dans le cadre de ce TP, l'objectif était de maîtriser un modèle de référence (*baseline*) rapide, robuste et explicable avant d'aborder des architectures neuronales plus lourdes.

---

## 5. L'interface et le seuil d'incertitude

L'interface Streamlit développée dans `ui/app.py` intègre un mécanisme essentiel : le **seuil d'incertitude**, configuré par défaut à **0,60 (60 %)** dans `ui/helpers.py`.

### Le problème de la décision binaire aveugle
Une fonction de décision classique `argmax(P(positive), P(negative))` force le modèle à choisir une classe même lorsqu'il hésite avec une probabilité de 51 % contre 49 %. Pour un agent du service client, présenter un avis litigieux avec un badge vert catégorique « Avis positif » induit en erreur et décrédibilise l'outil.

### L'arbitrage métier et son effet chiffré
Lorsque la probabilité de la classe dominante est strictement inférieure à 60 %, le verdict renvoyé n'est ni `positive` ni `negative`, mais **`à vérifier`**, accompagné de la tendance :
- **À 50 % de seuil :** Aucun avis n'est étiqueté « à vérifier ». L'agent gagne du temps mais subit 100 % des erreurs du modèle.
- **À 60 % de seuil :** Environ 10 à 15 % des avis les plus mitigés basculent en « à vérifier ». Les erreurs résiduelles sur les prédictions fermes diminuent drastiquement, permettant au service client de traiter en priorité les avis dont la criticité est certaine, tout en soumettant les cas litigieux à une relecture humaine rapide.
- **À 75 % de seuil :** Plus de 35 % des avis sont rejetés vers l'humain, ce qui engorgerait le service client et annulerait le bénéfice de l'automatisation.

Le seuil de 60 % représente donc l'équilibre optimal entre automatisation et sécurité opérationnelle.

---

## 6. Ce qui a échoué et les solutions apportées

Tout au long des trois TP, plusieurs blocages techniques réels ont été surmontés :

1. **Désynchronisation lors de l'initialisation du dépôt distant :**  
   *Problème :* Le dépôt GitHub distant avait été initialisé avec un historique propre, provoquant un rejet lors du premier `git push` (`fatal: refusing to merge unrelated histories`).  
   *Solution :* Exécution d'un `git pull origin main --allow-unrelated-histories`, résolution méthodique des conflits dans le `README.md` et `requirements.lock` en privilégiant la version du binôme, puis commit de fusion et push propre.

2. **Absence initiale de la bibliothèque Streamlit dans l'environnement local :**  
   *Problème :* Au lancement de `ui/app.py`, l'exécutable `streamlit` n'était pas installé dans l'environnement virtuel `.venv`.  
   *Solution :* Installation via `pip install streamlit`, mise à jour de `requirements.lock`, et vérification de la modularité : les tests `tests/test_ui.py` ont pu être exécutés sans dépendance directe à l'affichage Streamlit grâce à l'isolation des fonctions pures dans `ui/helpers.py`.

3. **Génération préalable des données et du modèle :**  
   *Problème :* Lors de l'exécution initiale des tests de démonstration, le modèle `models/sentiment.joblib` était absent car non versionné dans Git.  
   *Solution :* Enchaînement séquentiel rigoureux documenté dans le README : exécution de `python src/make_demo.py` puis `python src/train.py`, restaurant immédiatement le modèle local et validant les 45 tests.

---

## 7. Ce que nous ferions autrement

Avec le recul d'un projet industriel complet :
1. **Suivi des expérimentations (MLflow / DVC) :** Plutôt que de stocker les métriques dans un simple fichier JSON, nous déploierions une instance MLflow pour enregistrer chaque entraînement avec ses hyperparamètres, sa matrice de confusion sous forme d'image et la signature de ses artefacts.
2. **Gestion de corpus évolutifs et réentraînement automatisé :** Nous mettrions en place un pipeline de détection de dérive conceptuelle (*data drift*) pour alerter lorsque le vocabulaire des clients change (nouveaux produits, argot).
3. **Conteneurisation Docker :** Nous encapsulerions l'application Streamlit et l'API dans des conteneurs Docker légers pour garantir une portabilité stricte entre Linux, Windows et les environnements de production cloud.

---

## 8. Répartition du travail

La collaboration s'est déroulée en binôme avec une séparation claire des responsabilités :

| Membre | Ce qu'il a pris en charge |
| :--- | :--- |
| **Mohammed Haitham Msika (Membre A)** | Création et configuration du dépôt Git, mise en place du venv et de `requirements.lock`, fiche de cadrage `cas1-pharmacie.md`, implémentation de `src/train.py` et `src/predict.py`, développement de l'interface Streamlit `ui/app.py`, rédaction du compte rendu global. |
| **Zakaria Elaimari (Membre B)** | Fiches de cadrage `cas2-reglement.md` et `cas3-avis-negatifs.md`, écriture et exécution de `src/evaluate.py`, analyse détaillée de la matrice de confusion et des erreurs sur avis mitigés, conception des helpers et tests `ui/helpers.py`, vérification de la conformité CI. |

---

## Outils d'aide à la rédaction

Pour la mise en forme de ce compte rendu et l'harmonisation du style markdown, nous avons utilisé l'assistant d'IA Antigravity de Google DeepMind ; l'ensemble des analyses sémantiques, les codes, les métriques et les justifications architecturales ont été rigoureusement vérifiés et validés par le binôme sur les exécutions réelles du projet.
