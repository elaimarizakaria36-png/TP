"""Test de réception de la pile Docker Compose TP6."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from collections.abc import Callable

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API_URL = f"http://127.0.0.1:{os.getenv('API_PORT', '8000')}"
UI_URL = f"http://127.0.0.1:{os.getenv('UI_PORT', '8501')}"
CHECK_NAMES = (
    "docker compose up --wait (services healthy)",
    "GET /health répond 200",
    "le modèle est chargé",
    "POST /predict avis positif",
    "POST /predict avis négatif",
    "POST /predict texte vide refusé (422)",
    "Streamlit répond sur /_stcore/health",
    "l'API ne tourne pas en root (uid 10001)",
    "aucun .env dans l'image",
)


class CheckFailure(RuntimeError):
    """Échec d'un contrôle de réception avec son diagnostic."""


def run_docker(*arguments: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["docker", "compose", *arguments],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if check and result.returncode:
        raise CheckFailure((result.stdout + result.stderr)[-3000:])
    return result


def attendre_reponse(url: str) -> requests.Response:
    derniere_erreur: requests.RequestException | None = None
    for _ in range(60):
        try:
            return requests.get(url, timeout=2)
        except requests.RequestException as erreur:
            derniere_erreur = erreur
            time.sleep(1)
    raise CheckFailure(f"{url} indisponible après 60 secondes : {derniere_erreur}")


def verifier_statut(status: int, attendu: int) -> None:
    if status != attendu:
        raise CheckFailure(f"HTTP {status}, attendu {attendu}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep", action="store_true", help="laisser les services démarrés")
    parser.add_argument("--no-build", action="store_true", help="réutiliser les images locales")
    args = parser.parse_args()

    checks: list[tuple[str, Callable[[], None]]] = []

    def demarrer() -> None:
        options = ["up", "-d", "--wait", "--wait-timeout", "180"]
        if not args.no_build:
            options.append("--build")
        run_docker(*options)

    checks.append((CHECK_NAMES[0], demarrer))

    def health_api() -> None:
        verifier_statut(attendre_reponse(f"{API_URL}/health").status_code, 200)

    checks.append((CHECK_NAMES[1], health_api))

    def modele_charge() -> None:
        corps = attendre_reponse(f"{API_URL}/health").json()
        if corps.get("status") != "OK" or "TP2" not in corps.get("model", ""):
            raise CheckFailure(f"réponse inattendue : {corps}")

    checks.append((CHECK_NAMES[2], modele_charge))

    def prediction(texte: str, etiquette: str) -> None:
        response = requests.post(f"{API_URL}/predict", json={"text": texte}, timeout=10)
        verifier_statut(response.status_code, 200)
        corps = response.json()
        if corps.get("label") != etiquette:
            raise CheckFailure(f"étiquette {corps.get('label')!r}, attendue {etiquette!r}")

    checks.append((
        CHECK_NAMES[3],
        lambda: prediction("Livraison rapide, produit conforme, très satisfait", "POSITIVE"),
    ))
    checks.append((
        CHECK_NAMES[4],
        lambda: prediction("Produit cassé et service injoignable, à fuir", "NEGATIVE"),
    ))

    def texte_vide() -> None:
        response = requests.post(f"{API_URL}/predict", json={"text": "   "}, timeout=10)
        verifier_statut(response.status_code, 422)

    checks.append((CHECK_NAMES[5], texte_vide))

    def health_ui() -> None:
        verifier_statut(attendre_reponse(f"{UI_URL}/_stcore/health").status_code, 200)

    checks.append((CHECK_NAMES[6], health_ui))

    def utilisateur_non_root() -> None:
        result = run_docker("exec", "-T", "api", "id", "-u")
        if result.stdout.strip() != "10001":
            raise CheckFailure(f"uid {result.stdout.strip()!r}, attendu '10001'")

    checks.append((CHECK_NAMES[7], utilisateur_non_root))

    def image_sans_env() -> None:
        run_docker("exec", "-T", "api", "sh", "-c", "test ! -e /app/.env")

    checks.append((CHECK_NAMES[8], image_sans_env))

    print("== Test de réception TP6 ==")
    reussis = 0
    try:
        for numero, (nom, action) in enumerate(checks, start=1):
            print(f"{numero}) {nom}")
            try:
                action()
            except (CheckFailure, requests.RequestException, subprocess.SubprocessError) as erreur:
                print(f"  [FAIL  ] {erreur}")
            else:
                reussis += 1
                print(f"  [OK    ] {nom}")
    finally:
        if not args.keep:
            arret = run_docker("down", check=False)
            if arret.returncode:
                print(f"[WARN  ] docker compose down : {arret.stderr.strip()}")

    print(f"\nRésultat : {reussis}/9 vérifications réussies")
    return 0 if reussis == len(CHECK_NAMES) else 1


if __name__ == "__main__":
    sys.exit(main())
