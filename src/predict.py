#!/usr/bin/env python
"""Prédiction unitaire depuis le modèle local ou le registre MLflow.

Usage :
  python src/predict.py "Le film est excellent, je recommande." "Le service est décevant."
  python src/predict.py --registre "Le film est excellent, je recommande."
"""
from __future__ import annotations

import argparse
import os
from functools import lru_cache
from pathlib import Path

import joblib
import mlflow
import mlflow.sklearn

RACINE = Path(__file__).resolve().parents[1]
MODELE = RACINE / "models" / "sentiment.joblib"
REGISTRE_URI = "models:/sentiment@champion"


@lru_cache(maxsize=1)
def charger_modele():
    """Charge le modèle local une seule fois par processus."""
    if not MODELE.exists():
        raise FileNotFoundError("models/sentiment.joblib absent : lancez python src/train.py")
    return joblib.load(MODELE)


@lru_cache(maxsize=1)
def charger_modele_registre():
    """Charge la version champion depuis le registre MLflow."""
    uri = os.getenv("MLFLOW_TRACKING_URI", f"sqlite:///{(RACINE / 'mlflow.db').as_posix()}")
    mlflow.set_tracking_uri(uri)
    return mlflow.sklearn.load_model(REGISTRE_URI)


def predict(texte: str, depuis_registre: bool = False) -> dict:
    """Renvoie {'label': str, 'score': float} pour un texte non vide."""
    if not isinstance(texte, str) or not texte.strip():
        raise ValueError("texte vide")
    pipeline = charger_modele_registre() if depuis_registre else charger_modele()
    etiquette = str(pipeline.predict([texte])[0])
    score = float(pipeline.predict_proba([texte]).max())
    return {"label": etiquette, "score": round(score, 4)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registre", action="store_true", help="charger models:/sentiment@champion")
    parser.add_argument("avis", nargs="+", help="un ou plusieurs avis à classer")
    args = parser.parse_args()

    for texte in args.avis:
        resultat = predict(texte, depuis_registre=args.registre)
        print(f"{resultat['label']:9s} {texte} (confiance {resultat['score']:.0%})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
