#!/bin/bash
# Kateni — vérification du projet (moins de 5 minutes, aucune base réelle, aucun secret).
# 1. le code se compile ; 2. tous les tests automatiques, sauf ceux qui touchent une base Neon.
set -euo pipefail
cd "$(dirname "$0")/.."
echo "== Compilation"
python3 -m compileall -q kateni app_pages scripts kateni_app.py
echo "== Tests (sans base réelle)"
python3 -m pytest -q tests -k "not neon" -p no:cacheprovider
echo "== Vérification terminée : tout est bon"
