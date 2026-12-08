"""Raccord entre l'API et le modèle entraîné au TP2.

L'API lit le chemin du modèle depuis la variable d'environnement MODEL_PATH
(ou utilise models/sentiment.joblib par défaut) et charge le modèle une seule fois.
"""
import logging
import os
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal, TypedDict

import joblib

RACINE = Path(__file__).resolve().parents[1]
logger = logging.getLogger("uvicorn.error")
MODEL_PATH = Path(os.getenv("MODEL_PATH", str(RACINE / "models" / "sentiment.joblib")))

_predict_module: Any = None
if (RACINE / "src" / "predict.py").is_file():
    sys.path.insert(0, str(RACINE / "src"))
    import predict as _imported_predict  # noqa: E402

    _predict_module = _imported_predict

predict_module = _predict_module


@lru_cache(maxsize=1)
def _charger_local(chemin_str: str) -> Any:
    chemin = Path(chemin_str)
    if not chemin.exists():
        raise FileNotFoundError(f"{chemin} absent : lancez python src/train.py ou montez /models")
    return joblib.load(chemin)


def charger_modele() -> Any:
    """Charge le pipeline depuis MODEL_PATH (ou src/predict.py en local)."""
    env_path = os.getenv("MODEL_PATH")
    if predict_module is not None and not env_path:
        return predict_module.charger_modele()
    chemin = Path(env_path) if env_path else MODEL_PATH
    return _charger_local(str(chemin))


def _predict_avec_env(texte: str) -> dict[str, Any]:
    if not isinstance(texte, str) or not texte.strip():
        raise ValueError("texte vide")
    env_path = os.getenv("MODEL_PATH")
    if predict_module is not None and not env_path:
        return dict(predict_module.predict(texte))
    chemin = Path(env_path) if env_path else MODEL_PATH
    pipeline = _charger_local(str(chemin))
    etiquette = str(pipeline.predict([texte])[0])
    score = float(pipeline.predict_proba([texte]).max())
    return {"label": etiquette, "score": round(score, 4)}


_predict = _predict_avec_env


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

    def __init__(self, path: Path | None = None) -> None:
        env_path = os.getenv("MODEL_PATH")
        if path is not None:
            model = _charger_local(str(path))
            chemin = path
        elif env_path:
            chemin = Path(env_path)
            model = _charger_local(str(chemin))
        else:
            chemin = MODEL_PATH
            model = charger_modele()
        logger.info("Modèle chargé depuis %s", chemin)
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


def load_model(path: Path | None = None) -> SentimentClassifier:
    """Construit le classifier avec chemin configurable via MODEL_PATH."""
    return SentimentClassifier(path=path)
