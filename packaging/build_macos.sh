#!/usr/bin/env bash
# Build a standalone ComfySupporter.app for macOS.
# Run from anywhere: bash packaging/build_macos.sh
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
echo "Build complete: dist/ComfySupporter.app"
echo "Note: the app is unsigned. On first launch, Gatekeeper will block it —"
echo "right-click the .app -> Open, or run: xattr -cr dist/ComfySupporter.app"
echo "If tkinter is missing from your Python, install it via:"
echo "  brew install python-tk"
