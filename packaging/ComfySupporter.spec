# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for ComfySupporter — builds a single-file executable on
Windows/Linux/macOS. Run via one of the build_*.{bat,sh} scripts in this
folder, or directly:

    pyinstaller packaging/ComfySupporter.spec --noconfirm
"""

import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all

PROJECT_ROOT = Path.cwd()
# PyInstaller execs spec files without `__file__` defined; it injects
# `SPECPATH` (the directory containing this .spec file) into the namespace
# instead. See: https://pyinstaller.org/en/stable/spec-files.html
ICON_DIR = Path(SPECPATH).resolve()  # noqa: F821

datas = []
binaries = []
hiddenimports = []

# customtkinter ships its own theme/font/icon assets as package data — these
# must be bundled explicitly or the built app falls back to a broken theme.
for pkg in ("customtkinter",):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

# (.env.example is copied into dist/ by the build_*.{bat,sh} scripts after
# the build — bundling it as PyInstaller `datas` would only make it reachable
# from inside the packed archive, not as a real file next to the .exe/.app.)

# Optional icons — drop icon.ico / icon.icns into packaging/ to use them.
icon = None
if sys.platform == "win32":
    candidate = ICON_DIR / "icon.ico"
    if candidate.exists():
        icon = str(candidate)
elif sys.platform == "darwin":
    candidate = ICON_DIR / "icon.icns"
    if candidate.exists():
        icon = str(candidate)

a = Analysis(
    [str(PROJECT_ROOT / "main.py")],
    pathex=[str(PROJECT_ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="ComfySupporter",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # windowed app — no terminal popup
    disable_windowed_traceback=False,
    argv_emulation=(sys.platform == "darwin"),
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon,
)

if sys.platform == "darwin":
    app = BUNDLE(
        exe,
        name="ComfySupporter.app",
        icon=icon,
        bundle_identifier="dev.comfysupporter.app",
        info_plist={
            "NSHighResolutionCapable": "True",
            "CFBundleShortVersionString": "1.0.0",
            "CFBundleVersion": "1.0.0",
        },
    )
