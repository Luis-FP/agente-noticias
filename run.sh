#!/bin/bash
# Corrida local (misma lógica que GitHub Actions). Requiere la variable GEMINI_API_KEY.
set -e
cd "$(dirname "$0")"
PY=$(command -v python3 || command -v python)
$PY recolectar.py
$PY resumir.py
