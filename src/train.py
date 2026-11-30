#!/usr/bin/env python
"""Entraîne, évalue et journalise dans MLflow le modèle de sentiment.

Usage :
  python src/train.py              # lit data/prepared/ et params.yaml
  python src/train.py --allocine   # jeu public Allociné (20 000 avis)

Produit : models/sentiment.joblib, models/metrics.json et un run MLflow.
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import date
from pathlib import Path

import joblib
import mlflow
import mlflow.sklearn
import pandas as pd
import yaml
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

RACINE = Path(__file__).resolve().parents[1]
PARAMS_PATH = RACINE / "params.yaml"
PREPARED_DIR = RACINE / "data" / "prepared"
DEMO = RACINE / "data" / "demo_reviews.csv"
URL_ALLOCINE = (
    "https://huggingface.co/datasets/tblard/allocine/resolve/main/"
    "allocine/validation-00000-of-00001.parquet"
)
MODELE = RACINE / "models" / "sentiment.joblib"
METRIQUES = RACINE / "models" / "metrics.json"
EXPERIMENT_NAME = "sentiment-app"
SEUIL_F1 = 0.85
GRAINE = 42


def charger_params(params_path: Path = PARAMS_PATH) -> dict:
    """Charge les hyperparamètres depuis params.yaml."""
    if params_path.exists():
        return yaml.safe_load(params_path.read_text(encoding="utf-8"))
    return {"train": {"seed": GRAINE, "ngram_max": 2, "min_df": 2}, "promote": {"min_f1": 0.80}}


def charger(allocine: bool) -> tuple[pd.DataFrame, str]:
    """Compatibilité avec evaluate.py pour charger le jeu complet."""
    if allocine:
        df = pd.read_parquet(URL_ALLOCINE)
        df["label"] = df["label"].map({0: "negative", 1: "positive"})
        return df[["review", "label"]].dropna(), "allocine"
    if not DEMO.exists():
        raise SystemExit("data/demo_reviews.csv absent : lancez d'abord python src/make_demo.py")
    return pd.read_csv(DEMO), "demo"


def charger_splits(allocine: bool, seed: int) -> tuple[pd.DataFrame, pd.DataFrame, str]:
    """Charge train/test depuis data/prepared/ ou depuis Allociné."""
    if allocine:
        df, source = charger(True)
        train_df, test_df = train_test_split(
            df, test_size=0.2, random_state=seed, stratify=df["label"]
        )
        return train_df, test_df, source

    train_csv = PREPARED_DIR / "train.csv"
    test_csv = PREPARED_DIR / "test.csv"
    if train_csv.exists() and test_csv.exists():
        return pd.read_csv(train_csv), pd.read_csv(test_csv), "demo"

    df, source = charger(False)
    train_df, test_df = train_test_split(
        df, test_size=0.25, random_state=seed, stratify=df["label"]
    )
    return train_df, test_df, source


def construire_pipeline(ngram_max: int = 2, min_df: int = 2, seed: int = GRAINE) -> Pipeline:
    """Construit le pipeline TF-IDF + Régression Logistique."""
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, ngram_max), min_df=min_df, sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=seed)),
    ])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allocine", action="store_true", help="utiliser le jeu public Allociné")
    args = parser.parse_args()

    cfg = charger_params()
    train_cfg = cfg["train"]
    seed = int(train_cfg["seed"])
    ngram_max = int(train_cfg["ngram_max"])
    min_df = int(train_cfg["min_df"])
    seuil_f1 = float(cfg.get("promote", {}).get("min_f1", SEUIL_F1))

    train_df, test_df, source = charger_splits(args.allocine, seed)
    X_train, y_train = train_df["review"], train_df["label"]
    X_test, y_test = test_df["review"], test_df["label"]

    pipeline = construire_pipeline(ngram_max=ngram_max, min_df=min_df, seed=seed)
    pipeline.fit(X_train, y_train)
    vocab_size = len(pipeline.named_steps["tfidf"].vocabulary_)

    rapport = classification_report(
        y_test, pipeline.predict(X_test), output_dict=True, zero_division=0
    )
    f1 = float(rapport["macro avg"]["f1-score"])
    acc = float(rapport["accuracy"])
    neg_key = "negative" if "negative" in rapport else next(
        (k for k in rapport if k not in {"accuracy", "macro avg", "weighted avg"}), "negative"
    )
    rec_neg = float(rapport.get(neg_key, {}).get("recall", 0.0))

    MODELE.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, MODELE)
    METRIQUES.write_text(
        json.dumps(
            {
                "source": source,
                "date": date.today().isoformat(),
                "n_train": len(X_train),
                "n_test": len(X_test),
                "ngram_max": ngram_max,
                "min_df": min_df,
                "vocab_size": vocab_size,
                "f1_macro": round(f1, 4),
                "accuracy": round(acc, 4),
                "recall_negative": round(rec_neg, 4),
                "seuil_f1": seuil_f1,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    tracking_uri = os.getenv("MLFLOW_TRACKING_URI", f"sqlite:///{(RACINE / 'mlflow.db').as_posix()}")
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(EXPERIMENT_NAME)
    run_name = f"tfidf-logreg-ngram{ngram_max}"
    with mlflow.start_run(run_name=run_name) as run:
        mlflow.log_params({"seed": seed, "ngram_max": ngram_max, "min_df": min_df})
        mlflow.log_metrics({
            "f1_macro": round(f1, 4),
            "accuracy": round(acc, 4),
            "recall_negative": round(rec_neg, 4),
            "vocab_size": vocab_size,
        })
        mlflow.log_artifact(str(METRIQUES))
        mlflow.sklearn.log_model(pipeline, artifact_path="model")
        run_id = run.info.run_id

    print(f"F1 macro (test) : {f1:.4f} | run MLflow : {run_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
