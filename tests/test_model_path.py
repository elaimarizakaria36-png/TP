"""Tests du chargement configurable du modèle (MODEL_PATH)."""
from pathlib import Path
from types import SimpleNamespace

import pytest

from api import model


def _modele(classes: tuple[str, ...] = ("negative", "positive")) -> SimpleNamespace:
    return SimpleNamespace(named_steps={"clf": SimpleNamespace(classes_=classes)})


def test_chargeur_local_signale_un_fichier_absent(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="montez /models"):
        model._charger_local(str(tmp_path / "absent.joblib"))


def test_chargeur_local_charge_un_fichier(monkeypatch, tmp_path: Path) -> None:
    chemin = tmp_path / "sentiment.joblib"
    chemin.touch()
    attendu = object()
    model._charger_local.cache_clear()
    monkeypatch.setattr(model.joblib, "load", lambda _: attendu)

    assert model._charger_local(str(chemin)) is attendu


def test_charger_modele_utilise_le_chargeur_tp2_sans_variable(monkeypatch) -> None:
    attendu = object()
    monkeypatch.delenv("MODEL_PATH", raising=False)
    monkeypatch.setattr(
        model, "predict_module", SimpleNamespace(charger_modele=lambda: attendu)
    )

    assert model.charger_modele() is attendu


def test_charger_modele_utilise_model_path(monkeypatch, tmp_path: Path) -> None:
    chemin = tmp_path / "sentiment.joblib"
    attendu = object()
    appele_avec: list[str] = []
    monkeypatch.setenv("MODEL_PATH", str(chemin))
    monkeypatch.setattr(model, "predict_module", object())
    monkeypatch.setattr(
        model,
        "_charger_local",
        lambda value: appele_avec.append(value) or attendu,
    )

    assert model.charger_modele() is attendu
    assert appele_avec == [str(chemin)]


def test_charger_modele_utilise_le_chemin_par_defaut_sans_predictor(
    monkeypatch, tmp_path: Path
) -> None:
    chemin = tmp_path / "modele-par-defaut.joblib"
    attendu = object()
    appele_avec: list[str] = []
    monkeypatch.delenv("MODEL_PATH", raising=False)
    monkeypatch.setattr(model, "predict_module", None)
    monkeypatch.setattr(model, "MODEL_PATH", chemin)
    monkeypatch.setattr(
        model,
        "_charger_local",
        lambda value: appele_avec.append(value) or attendu,
    )

    assert model.charger_modele() is attendu
    assert appele_avec == [str(chemin)]


def test_predict_refuse_un_texte_vide() -> None:
    with pytest.raises(ValueError, match="texte vide"):
        model._predict_avec_env("   ")


def test_predict_utilise_predict_tp2_sans_model_path(monkeypatch) -> None:
    attendu = {"label": "positive", "score": 0.8}
    monkeypatch.delenv("MODEL_PATH", raising=False)
    monkeypatch.setattr(
        model, "predict_module", SimpleNamespace(predict=lambda _: attendu)
    )

    assert model._predict_avec_env("avis") == attendu


def test_predict_utilise_le_modele_configure(monkeypatch, tmp_path: Path) -> None:
    class Scores:
        def max(self) -> float:
            return 0.73126

    class Pipeline:
        def predict(self, textes: list[str]) -> list[str]:
            return ["positive"]

        def predict_proba(self, textes: list[str]) -> Scores:
            return Scores()

    chemin = tmp_path / "sentiment.joblib"
    monkeypatch.setenv("MODEL_PATH", str(chemin))
    monkeypatch.setattr(model, "_charger_local", lambda _: Pipeline())

    assert model._predict_avec_env("avis") == {"label": "positive", "score": 0.7313}


@pytest.mark.parametrize("source", ["argument", "variable", "defaut"])
def test_classifier_charge_le_chemin_selectionne(
    monkeypatch, tmp_path: Path, source: str
) -> None:
    chemin = tmp_path / f"{source}.joblib"
    attendu = _modele()
    appele_avec: list[str] = []

    if source == "argument":
        argument = chemin
        monkeypatch.delenv("MODEL_PATH", raising=False)
    elif source == "variable":
        argument = None
        monkeypatch.setenv("MODEL_PATH", str(chemin))
    else:
        argument = None
        monkeypatch.delenv("MODEL_PATH", raising=False)
        monkeypatch.setattr(model, "MODEL_PATH", chemin)
        monkeypatch.setattr(model, "charger_modele", lambda: attendu)

    monkeypatch.setattr(
        model,
        "_charger_local",
        lambda value: appele_avec.append(value) or attendu,
    )

    classifier = model.load_model(argument)

    assert classifier.model_name == "tfidf-logreg (TP2, models/sentiment.joblib)"
    assert appele_avec == ([] if source == "defaut" else [str(chemin)])


def test_classifier_refuse_des_classes_inattendues(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(model, "_charger_local", lambda _: _modele(("positive",)))

    with pytest.raises(ValueError, match="Classes de modèle inattendues"):
        model.load_model(tmp_path / "sentiment.joblib")


def test_classifier_refuse_une_prediction_inconnue(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(model, "_charger_local", lambda _: _modele())
    monkeypatch.setattr(
        model, "_predict", lambda _: {"label": "unknown", "score": 0.9}
    )
    classifier = model.load_model(tmp_path / "sentiment.joblib")

    with pytest.raises(ValueError, match="Étiquette de modèle inattendue"):
        classifier.predict("avis")
