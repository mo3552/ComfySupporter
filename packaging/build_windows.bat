@echo off
REM Build a standalone ComfySupporter.exe for Windows.
REM Run from anywhere: packaging\build_windows.bat

setlocal
cd /d "%~dp0\.."

set VENV_PY=.venv\Scripts\python.exe

if exist "%VENV_PY%" (
    set PY=%VENV_PY%
) else (
    echo [info] .venv not found, creating one...
    python -m venv .venv || goto :error
    set PY=%VENV_PY%
)

echo [1/3] Installing/updating dependencies...
"%PY%" -m pip install --upgrade pip >nul
"%PY%" -m pip install -r requirements.txt pyinstaller || goto :error

echo [2/3] Cleaning previous build output...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo [3/3] Building with PyInstaller...
"%PY%" -m PyInstaller packaging\ComfySupporter.spec --noconfirm || goto :error

if exist .env.example copy /y .env.example dist\.env.example >nul

echo.
echo Build complete: dist\ComfySupporter.exe
exit /b 0

:error
echo.
echo Build failed.
exit /b 1
