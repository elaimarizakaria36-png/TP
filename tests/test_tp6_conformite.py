"""Contrôles de conformité Docker et Compose pour le TP6."""
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def lire(chemin: str) -> str:
    return (ROOT / chemin).read_text(encoding="utf-8")


def test_dockerignore_exclut_env() -> None:
    assert ".env" in lire(".dockerignore").splitlines()


def test_dockerignore_exclut_venv() -> None:
    lignes = lire(".dockerignore").splitlines()
    assert ".venv" in lignes and "venv" in lignes


def test_dockerignore_exclut_modeles() -> None:
    assert "models/" in lire(".dockerignore").splitlines()


def test_dockerignore_exclut_donnees_et_tests() -> None:
    lignes = lire(".dockerignore").splitlines()
    assert "data/" in lignes and "tests/" in lignes


def test_modele_lit_model_path() -> None:
    texte = lire("api/model.py")
    assert 'os.getenv("MODEL_PATH"' in texte
    assert "sentiment.joblib" in texte


def test_dockerfile_final_est_multi_etapes() -> None:
    texte = lire("Dockerfile")
    assert "AS builder" in texte and "AS runtime" in texte
    assert texte.count("FROM python:3.12-slim") == 2
    assert "COPY --from=builder" in texte


def test_dockerfile_final_cache_les_dependances() -> None:
    texte = lire("Dockerfile")
    assert texte.index("COPY requirements.txt") < texte.index("RUN pip install")
    assert texte.index("RUN pip install") < texte.index("COPY api ./api")


def test_dockerfile_final_desactive_cache_pip() -> None:
    assert "PIP_NO_CACHE_DIR=1" in lire("Dockerfile")


def test_dockerfile_final_utilise_appuser_non_root() -> None:
    texte = lire("Dockerfile")
    assert "--uid 10001 appuser" in texte
    assert "USER appuser" in texte


def test_dockerfile_final_a_un_healthcheck() -> None:
    assert "HEALTHCHECK" in lire("Dockerfile")


def test_dockerfile_final_commande_exec_ecoute_sur_toutes_interfaces() -> None:
    texte = lire("Dockerfile")
    assert 'CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0"' in texte


def test_dockerfile_v1_est_conserve() -> None:
    texte = lire("etapes/Dockerfile.v1")
    assert "COPY . ." in texte
    assert texte.index("COPY . .") < texte.index("RUN pip install")


def test_dockerfile_v2_est_conserve() -> None:
    texte = lire("etapes/Dockerfile.v2")
    assert texte.index("COPY requirements.txt") < texte.index("RUN pip install")
    assert texte.index("RUN pip install") < texte.index("COPY api ./api")
    assert "USER appuser" in texte and "HEALTHCHECK" in texte


def test_compose_api_monte_le_modele_en_lecture_seule() -> None:
    texte = lire("docker-compose.yml")
    assert "./models:/models:ro" in texte
    assert "MODEL_PATH:" in texte


def test_compose_api_charge_env_et_publie_port_configurable() -> None:
    texte = lire("docker-compose.yml")
    assert "env_file: .env" in texte
    assert "${API_PORT:-8000}:8000" in texte


def test_compose_ui_utilise_le_nom_du_service_api() -> None:
    texte = lire("docker-compose.yml")
    assert "API_URL: http://api:8000" in texte
    assert "dockerfile: ui/Dockerfile" in texte


def test_compose_ui_attend_api_healthy() -> None:
    texte = lire("docker-compose.yml")
    assert "condition: service_healthy" in texte


def test_compose_mlflow_est_optionnel_avec_volume_nomme() -> None:
    texte = lire("docker-compose.yml")
    assert 'profiles: ["tracking"]' in texte
    assert "mlflow-data:/mlflow" in texte
    assert "mlflow-data:" in texte


def test_smoke_test_contient_neuf_controles() -> None:
    namespace = runpy.run_path(str(ROOT / "scripts" / "smoke_test.py"))
    assert len(namespace["CHECK_NAMES"]) == 9


def test_secrets_exclus_et_dockerfiles_sans_secrets() -> None:
    assert ".env" in lire(".gitignore").splitlines()
    for chemin in ("Dockerfile", "ui/Dockerfile"):
        texte = lire(chemin).upper()
        assert "API_KEY" not in texte
        assert "SECRET" not in texte
        assert "PASSWORD" not in texte
