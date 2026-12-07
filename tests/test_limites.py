"""Tests aux limites du contrat d'entrée et tests de propriété (TP4, étape B)."""
import json
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

MODELE = Path(__file__).resolve().parents[1] / "models" / "sentiment.joblib"
pytestmark = pytest.mark.skipif(not MODELE.exists(), reason="modèle non produit : python src/train.py")


@pytest.fixture(scope="module")
def client():
    """La portée module évite de redémarrer l'API à chaque exemple Hypothesis."""
    from fastapi.testclient import TestClient

    from api.main import app

    with TestClient(app) as test_client:
        yield test_client


def en_json(valeur: object) -> bytes:
    """Encode aussi les valeurs invalides pour tester le contrat HTTP."""
    return json.dumps(valeur).encode("utf-8")


CAS = [
    pytest.param(en_json({"text": ""}), 422, id="texte-vide"),
    pytest.param(en_json({"text": "   \t\n"}), 422, id="texte-blanc"),
    pytest.param(en_json({"text": "x"}), 200, id="un-caractere"),
    pytest.param(en_json({"text": "x" * 2000}), 200, id="2000-caracteres"),
    pytest.param(en_json({"text": "x" * 2001}), 422, id="2001-caracteres"),
    pytest.param(en_json({}), 422, id="champ-absent"),
    pytest.param(en_json({"text": 42}), 422, id="type-invalide"),
    pytest.param(b"pas du json", 422, id="json-invalide"),
]


def verifier_detail_standard(reponse) -> None:
    erreurs = reponse.json()["detail"]
    assert isinstance(erreurs, list)
    assert erreurs
    assert all({"loc", "msg", "type"} <= erreur.keys() for erreur in erreurs)


@pytest.mark.parametrize("corps, code_attendu", CAS)
def test_frontieres_du_contrat(client, corps: bytes, code_attendu: int) -> None:
    reponse = client.post(
        "/predict",
        content=corps,
        headers={"Content-Type": "application/json"},
    )
    assert reponse.status_code == code_attendu
    if code_attendu == 422:
        verifier_detail_standard(reponse)


@settings(deadline=None)
@given(st.text(min_size=1, max_size=2000).filter(lambda value: value.strip() != ""))
def test_tout_texte_non_blanc_est_accepte(client, texte: str) -> None:
    reponse = client.post("/predict", json={"text": texte})
    assert reponse.status_code == 200
    resultat = reponse.json()
    assert resultat["label"] in {"POSITIVE", "NEGATIVE", "INDETERMINE"}
    assert 0 <= resultat["score"] <= 1


@settings(deadline=None)
@given(st.text(alphabet=" \t\n\r\u00a0\u2003", min_size=1, max_size=2000))
def test_tout_texte_blanc_est_refuse(client, texte: str) -> None:
    reponse = client.post("/predict", json={"text": texte})
    assert reponse.status_code == 422
    verifier_detail_standard(reponse)
