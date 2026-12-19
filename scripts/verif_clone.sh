#!/usr/bin/env bash
# Vérification sur un clone frais (test enseignant / CI locale)
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "Vérification du projet dans : $ROOT_DIR"

if [ ! -d "$ROOT_DIR/.venv" ]; then
    echo "Création de l'environnement virtuel..."
    python3 -m venv "$ROOT_DIR/.venv"
fi

if [ -f "$ROOT_DIR/.venv/bin/activate" ]; then
    source "$ROOT_DIR/.venv/bin/activate"
elif [ -f "$ROOT_DIR/.venv/Scripts/activate" ]; then
    source "$ROOT_DIR/.venv/Scripts/activate"
fi

echo "Installation des dépendances..."
pip install -r "$ROOT_DIR/requirements.txt"

echo "Exécution du diagnostic..."
python "$ROOT_DIR/scripts/check_setup.py"

echo "Exécution des tests pytest..."
pytest "$ROOT_DIR" -q

echo "Tout est conforme !"
