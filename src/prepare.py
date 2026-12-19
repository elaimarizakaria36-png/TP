#!/usr/bin/env python
"""Nettoie le jeu de données et le découpe de façon stratifiée.

Usage :
  python src/prepare.py

Lit les paramètres prepare.seed et prepare.test_size dans params.yaml
et écrit data/prepared/train.csv et data/prepared/test.csv.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml
from sklearn.model_selection import train_test_split

RACINE = Path(__file__).resolve().parents[1]
PARAMS_PATH = RACINE / "params.yaml"
SOURCE_CSV = RACINE / "data" / "demo_reviews.csv"
SORTIE_DIR = RACINE / "data" / "prepared"


def charger_params(params_path: Path = PARAMS_PATH) -> dict:
    """Charge la configuration depuis params.yaml."""
    return yaml.safe_load(params_path.read_text(encoding="utf-8"))


def nettoyer_avis(df: pd.DataFrame) -> pd.DataFrame:
    """Supprime les avis vides/nuls et les doublons."""
    propre = df[["review", "label"]].copy()
    propre = propre.dropna(subset=["review", "label"])
    propre["review"] = propre["review"].astype(str).str.strip()
    propre["label"] = propre["label"].astype(str).str.strip()
    propre = propre[(propre["review"] != "") & (propre["label"] != "")]
    propre = propre.drop_duplicates(subset=["review"]).reset_index(drop=True)
    return propre


def preparer_donnees(
    source_csv: Path = SOURCE_CSV,
    sortie_dir: Path = SORTIE_DIR,
    seed: int = 42,
    test_size: float = 0.25,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Nettoie et découpe les données en ensembles train/test stratifiés."""
    if not source_csv.exists():
        raise FileNotFoundError(f"Fichier source absent : {source_csv}")
    df = pd.read_csv(source_csv)
    propre = nettoyer_avis(df)
    train_df, test_df = train_test_split(
        propre,
        test_size=test_size,
        random_state=seed,
        stratify=propre["label"],
    )
    sortie_dir.mkdir(parents=True, exist_ok=True)
    train_df.to_csv(sortie_dir / "train.csv", index=False)
    test_df.to_csv(sortie_dir / "test.csv", index=False)
    return train_df.reset_index(drop=True), test_df.reset_index(drop=True)


def main() -> int:
    params = charger_params()["prepare"]
    seed = int(params["seed"])
    test_size = float(params["test_size"])
    train_df, test_df = preparer_donnees(seed=seed, test_size=test_size)
    print(f"train : {len(train_df)} avis, test : {len(test_df)} avis -> data\\prepared")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
