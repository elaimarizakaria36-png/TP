# Semaine 2 — Observations sur les erreurs du modèle

## Résultats d'évaluation (jeu demo, 58 avis de test)

| Métrique | Valeur |
|---|---|
| F1 macro | **0.879** |
| Précision globale | 87,9 % |
| Erreurs totales | **7 / 58** |

### Matrice de confusion

|              | prédit negative | prédit positive |
|--------------|-----------------|-----------------|
| **vrai negative** | 27              | 2               |
| **vrai positive** | 5               | 24              |

*2 négatifs classés positifs, 5 positifs classés négatifs.*

---

## Analyse des erreurs (C4)

**Quelles erreurs ?**
Sur les 7 erreurs commises par le modèle, toutes portent sur des avis mitigés construits sur un retournement de sentiment : par exemple, *« Taille trop petite et retour payant au déballage, sauf que ensuite produit conforme à la description, très satisfait »* (vérité = positive, prédit = negative) ou *« Service impeccable et livraison en avance sur le papier, sauf que ensuite produit cassé à l'arrivée »* (vérité = negative, prédit = positive).

**Pourquoi le modèle se trompe-t-il ?**
Le pipeline repose sur un sac de mots (CountVectorizer + régression logistique) : il compte les occurrences de termes positifs et négatifs dans le document entier, sans tenir compte de leur ordre ni de leur position par rapport au marqueur de retournement (« mais finalement », « sauf que ensuite »).
Ainsi, un avis qui commence par des mots négatifs puis se conclut positivement contient autant de mots des deux polarités ; le modèle vote pour la polarité majoritaire et rate la conclusion, qui est pourtant celle qui détermine l'étiquette.

**Ce qu'il faudrait pour corriger ?**
Des embeddings contextuels (par exemple BERT ou CamemBERT, traités en semaine 9) qui représentent chaque mot en fonction de son contexte et peuvent donc percevoir le retournement introduit par le connecteur adversatif.

---

*Binôme : Mohammed Haitham Msika (Membre A) & Zakaria Elaimari (Membre B) — TP2, semaine 2.*
