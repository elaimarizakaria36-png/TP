"""Tests d'intégration : démarrage réel, absence et pannes du modèle."""
from pathlib import Path
from types import SimpleNamespace

import pytest

MODELE = Path(__file__).resolve().parents[1] / "models" / "sentiment.joblib"
pytestmark = pytest.mark.skipif(not MODELE.exists(), reason="modèle non produit : python src/train.py")


def test_demarrage_reel_charge_le_modele() -> None:
    from fastapi.testclient import TestClient

    from api.main import app

    with TestClient(app) as client:
        reponse = client.get("/health")
    assert reponse.status_code == 200
    assert "TP2" in reponse.json()["model"]


def test_modele_absent_refuse_le_demarrage(monkeypatch, tmp_path) -> None:
    from fastapi.testclient import TestClient

    from api import model as api_model
    from api.main import app

    api_model.predict_module.charger_modele.cache_clear()
    monkeypatch.setattr(api_model.predict_module, "MODELE", tmp_path / "absent.joblib")
    try:
        with pytest.raises(FileNotFoundError, match="sentiment.joblib absent"):
            with TestClient(app):
                pass
    finally:
        api_model.predict_module.charger_modele.cache_clear()


def test_modele_non_charge_repond_503(monkeypatch) -> None:
    from fastapi.testclient import TestClient

    from api import main as api_main

    classifier = SimpleNamespace(model_name="test model")
    monkeypatch.setattr(api_main, "load_model", lambda: classifier)
    with TestClient(api_main.app) as client:
        monkeypatch.setattr(api_main.app.state, "classifier", None, raising=False)
        assert client.get("/health").status_code == 503
        assert client.post("/predict", json={"text": "un avis"}).status_code == 503


def test_pannes_du_modele_repondent_500_sans_detail_interne(monkeypatch) -> None:
    from fastapi.testclient import TestClient

    from api import main as api_main

    for erreur in (RuntimeError("panne modele"), ValueError("bug interne")):
        class FailingClassifier:
            model_name = "test model"
            failure = erreur

            def predict(self, text: str) -> None:
                raise self.failure

        monkeypatch.setattr(api_main, "load_model", FailingClassifier)
        with TestClient(api_main.app) as client:
            reponse = client.post("/predict", json={"text": "un avis"})
        assert reponse.status_code == 500
        assert reponse.json()["detail"] == "Erreur interne du serveur"
        assert str(erreur) not in reponse.text


def test_classes_de_modele_inattendues_refusent_le_chargement(monkeypatch) -> None:
    from api import model as api_model

    pipeline = SimpleNamespace(
        named_steps={"clf": SimpleNamespace(classes_=["negative", "neutral", "positive"])}
    )
    monkeypatch.setattr(api_model, "charger_modele", lambda: pipeline)
    with pytest.raises(ValueError, match="Classes de modèle inattendues"):
        api_model.SentimentClassifier()


def test_seuil_abstention_et_mapping_des_etiquettes(monkeypatch) -> None:
    from api import model as api_model

    pipeline = SimpleNamespace(
        named_steps={"clf": SimpleNamespace(classes_=["negative", "positive"])}
    )
    monkeypatch.setattr(api_model, "charger_modele", lambda: pipeline)
    classifier = api_model.SentimentClassifier()
    monkeypatch.setattr(
        api_model,
        "_predict",
        lambda text: {"label": "positive", "score": 0.59},
    )
    assert classifier.predict("avis incertain")["label"] == "INDETERMINE"
    monkeypatch.setattr(
        api_model,
        "_predict",
        lambda text: {"label": "negative", "score": 0.60},
    )
    assert classifier.predict("avis négatif")["label"] == "NEGATIVE"
