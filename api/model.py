"""Raccord entre l'API et le modèle entraîné au TP2.

L'API n'entraîne rien et ne connaît pas scikit-learn : elle appelle la fonction
predict() de src/predict.py, qui charge models/sentiment.joblib une seule fois.
"""
import sys
from pathlib import Path
from typing import Literal, TypedDict

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))
# Import follows the path setup so the TP2 module is available from both the API and CLI.
import predict as predict_module  # noqa: E402

charger_modele = predict_module.charger_modele
_predict = predict_module.predict

Label = Literal["POSITIVE", "NEGATIVE", "INDETERMINE"]
LABELS: dict[str, Literal["POSITIVE", "NEGATIVE"]] = {
    "positive": "POSITIVE",
    "negative": "NEGATIVE",
}
SEUIL_ABSTENTION = 0.60


class SentimentPrediction(TypedDict):
    label: Label
    score: float
    text: str


class SentimentClassifier:
    """Enveloppe du modèle TP2 avec l'interface attendue par l'API."""

    model_name = "tfidf-logreg (TP2, models/sentiment.joblib)"

    def __init__(self) -> None:
        model = charger_modele()
        classes = set(model.named_steps["clf"].classes_)
        if classes != set(LABELS):
            raise ValueError(
                f"Classes de modèle inattendues : {sorted(classes)!r}; "
                f"classes attendues : {sorted(LABELS)!r}"
            )

    def predict(self, text: str) -> SentimentPrediction:
        """Renvoie une étiquette du contrat, le score et l'aperçu du texte."""
        result = _predict(text)
        label = LABELS.get(result["label"])
        if label is None:
            raise ValueError(f"Étiquette de modèle inattendue : {result['label']!r}")
        prediction_label: Label = label
        if result["score"] < SEUIL_ABSTENTION:
            prediction_label = "INDETERMINE"
        return {"label": prediction_label, "score": result["score"], "text": text[:100]}


def load_model() -> SentimentClassifier:
    """Construit le classifier (le cache de chargement est dans src/predict.py)."""
    return SentimentClassifier()
