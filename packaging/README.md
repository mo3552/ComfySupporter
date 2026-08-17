# 빌드 (Windows / Linux / macOS)

[PyInstaller](https://pyinstaller.org/)로 OS별 단일 실행 파일을 만듭니다. 공통 설정은
`ComfySupporter.spec` 하나에 들어있고, 각 `build_*` 스크립트는 이 spec을 해당 OS의
Python/venv로 실행해주는 얇은 래퍼입니다.

## 사용법

프로젝트 어디서든 실행 가능합니다 (스크립트가 알아서 프로젝트 루트로 이동합니다).

**Windows**
```bat
packaging\build_windows.bat
```
→ `dist\ComfySupporter.exe`

**Linux**
```bash
bash packaging/build_linux.sh
```
→ `dist/ComfySupporter`
(빌드 전에 시스템에 tkinter가 있어야 합니다: `sudo apt install python3-tk` 등 배포판에 맞게)

**macOS**
```bash
bash packaging/build_macos.sh
```
→ `dist/ComfySupporter.app`
(서명이 안 된 앱이라 첫 실행 시 Gatekeeper가 막을 수 있습니다 — 우클릭 후 "열기"를 사용하거나
`xattr -cr dist/ComfySupporter.app` 실행)

각 스크립트는 `.venv`가 없으면 새로 만들고, `requirements.txt` + `pyinstaller`를 설치한 뒤
`dist/`, `build/`를 정리하고 빌드합니다. 반드시 **해당 OS에서** 실행해야 합니다 —
PyInstaller는 크로스 컴파일을 지원하지 않으므로 Windows에서 macOS용 빌드는 만들 수 없습니다.

## 아이콘 (선택)

`packaging/icon.ico`(Windows), `packaging/icon.icns`(macOS) 파일을 넣으면 spec이 자동으로
인식해서 아이콘을 입힙니다. 없으면 아이콘 없이 빌드됩니다. Linux는 `.desktop` 파일을 따로
만들어야 아이콘이 표시되는데, 이 프로젝트에는 포함하지 않았습니다.

## 빌드된 실행 파일의 설정 저장 위치

빌드된 실행 파일은 **실행 파일이 있는 폴더에 `.env`를 만들고 사용**합니다 (개발 모드에서
프로젝트 루트에 `.env`를 쓰는 것과 동일한 방식이며, `comfy_supporter/config.py`가
`sys.frozen`을 감지해서 자동으로 전환합니다). 즉 `dist/ComfySupporter.exe`를 다른 폴더로
옮기면 그 폴더에 새 `.env`가 생깁니다 — 배포할 때 실행 파일과 `.env`를 같은 폴더에 유지하세요.

## 참고

- `console=False`로 빌드되어 실행 시 터미널 창이 뜨지 않습니다.
- 단일 파일(onefile) 빌드입니다 — 실행 시 임시 폴더에 압축을 풀기 때문에 첫 실행이 약간
  느릴 수 있습니다.
- 빌드 스크립트가 `.env.example`을 `dist/` 폴더에 함께 복사해둡니다 (참고용 템플릿 — 실행 파일과
  같은 폴더에 `.env`로 이름을 바꿔 값을 채우면 됩니다).
