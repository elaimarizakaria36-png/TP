#!/usr/bin/env bash
# Initialisation du dépôt Git pour le TP1
set -euo pipefail

echo "Initialisation du dépôt sentiment-app..."
git init
git add -A
git commit -m "Semaine 1 : structure du dépôt et kit TP1"
git branch -M main

echo "Dépôt initialisé sur la branche main."
echo "Pour associer votre remote GitHub :"
echo "  git remote add origin https://github.com/<organisation>/sentiment-app.git"
echo "  git push -u origin main"
