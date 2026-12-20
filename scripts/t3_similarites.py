"""T3 : embeddings et similarités cosinus. Modifiez la liste PHRASES pour vos essais."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rag.index import Embedder  # noqa: E402

PHRASES = [
    "Ce produit est arrivé cassé, je suis très déçu",
    "Article reçu endommagé, quelle déception",
    "Lancer les tests unitaires avec pytest",
    "Exécuter la suite de tests du projet",
    "Le match de football a fini sur un score nul",
]
# Phrases du kit (T3) :
# "Comment démarrer le serveur MLflow ?", "Lancer l'interface de suivi des expériences",
# "Construire l'image Docker de l'API", "docker compose up --build", "Recette de la tarte aux pommes"
emb = Embedder()
E = np.array(emb.encode(PHRASES))
print(f"{len(PHRASES)} phrases, vecteurs de dimension {E.shape[1]}, norme de la première : {np.linalg.norm(E[0]):.2f}\n")
np.set_printoptions(precision=2, suppress=True)
print(E @ E.T)
print()
for i, p in enumerate(PHRASES):
    print(f"  {i} : {p}")
