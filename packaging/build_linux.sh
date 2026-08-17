#!/usr/bin/env bash
# Build a standalone ComfySupporter binary for Linux.
# Run from anywhere: bash packaging/build_linux.sh
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

VENV_PY=".venv/bin/python"

if [ -x "$VENV_PY" ]; then
    PY="$VENV_PY"
else
    echo "[info] .venv not found, creating one..."
    python3 -m venv .venv
    PY="$VENV_PY"
fi

echo "[1/3] Installing/updating dependencies..."
"$PY" -m pip install --upgrade pip >/dev/null
"$PY" -m pip install -r requirements.txt pyinstaller

echo "[2/3] Cleaning previous build output..."
rm -rf build dist

echo "[3/3] Building with PyInstaller..."
"$PY" -m PyInstaller packaging/ComfySupporter.spec --noconfirm

[ -f .env.example ] && cp .env.example dist/.env.example

echo
echo "Build complete: dist/ComfySupporter"
echo "Note: tkinter must be installed via your system package manager"
echo "(e.g. 'sudo apt install python3-tk') for the build's Python to embed it."
