import logging
import os
from pathlib import Path

import joblib

logger = logging.getLogger("uvicorn.error")

# Chemin du modèle lu dans l'environnement (TP6) : dans le conteneur, MODEL_PATH=/models/sentiment.joblib.
# Par défaut, le chemin local du dépôt, pour que les tests et uvicorn en local fonctionnent sans rien régler.
MODEL_PATH = Path(os.getenv("MODEL_PATH", Path(__file__).parent.parent / "models" / "sentiment.joblib"))
SEUIL_ABSTENTION = 0.60


def load_model(path: Path | None = None):
    chemin = Path(path) if path else MODEL_PATH
    if not chemin.exists():
        raise FileNotFoundError(f"{chemin} non trouvé")
    modele = joblib.load(chemin)
    logger.info("Modèle chargé depuis %s", chemin)
    return modele


model = load_model()


def predict(text: str) -> dict:
    """Prédiction avec abstention si confiance < seuil"""
    proba = model.predict_proba([text])[0]
    score = max(proba)

    if score < SEUIL_ABSTENTION:
        return {"label": "INDETERMINE", "score": float(score)}

    label = model.classes_[proba.argmax()].upper()
    return {"label": label, "score": float(score)}
