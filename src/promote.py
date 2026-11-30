#!/usr/bin/env python
"""Promeut le meilleur run MLflow vers le registre sous l'alias champion.

Usage :
  python src/promote.py
"""
from __future__ import annotations

import os
from pathlib import Path

import mlflow
import yaml
from mlflow.tracking import MlflowClient

RACINE = Path(__file__).resolve().parents[1]
PARAMS_PATH = RACINE / "params.yaml"
EXPERIMENT_NAME = "sentiment-app"
MODEL_NAME = "sentiment"
ALIAS = "champion"


def charger_seuil(params_path: Path = PARAMS_PATH) -> float:
    """Lit promote.min_f1 depuis params.yaml."""
    cfg = yaml.safe_load(params_path.read_text(encoding="utf-8"))
    return float(cfg["promote"]["min_f1"])


def promouvoir(
    tracking_uri: str | None = None,
    min_f1: float | None = None,
    experiment_name: str = EXPERIMENT_NAME,
    model_name: str = MODEL_NAME,
    alias: str = ALIAS,
) -> int:
    """Sélectionne le meilleur run fini, vérifie le seuil et pose l'alias champion."""
    uri = tracking_uri or os.getenv("MLFLOW_TRACKING_URI", f"sqlite:///{(RACINE / 'mlflow.db').as_posix()}")
    seuil = float(min_f1) if min_f1 is not None else charger_seuil()

    mlflow.set_tracking_uri(uri)
    client = MlflowClient(tracking_uri=uri)
    exp = client.get_experiment_by_name(experiment_name)
    if exp is None:
        print(f"Refusé : expérience '{experiment_name}' introuvable.")
        return 1

    runs = client.search_runs(
        experiment_ids=[exp.experiment_id],
        filter_string="attributes.status = 'FINISHED'",
        order_by=["metrics.f1_macro DESC"],
        max_results=1,
    )
    if not runs:
        print(f"Refusé : aucun run terminé dans '{experiment_name}'.")
        return 1

    best_run = runs[0]
    run_id = best_run.info.run_id
    best_f1 = float(best_run.data.metrics.get("f1_macro", 0.0))

    if best_f1 < seuil:
        print(f"Refusé : F1 {best_f1:.4f} < seuil {seuil} (run {run_id})")
        return 1

    mv = mlflow.register_model(model_uri=f"runs:/{run_id}/model", name=model_name)
    client.set_registered_model_alias(name=model_name, alias=alias, version=mv.version)
    print(f"Promu : version {mv.version} (F1 {best_f1:.4f}, run {run_id})")
    return 0


def main() -> int:
    return promouvoir()


if __name__ == "__main__":
    raise SystemExit(main())
