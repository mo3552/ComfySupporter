# ComfySupporter

[English](README.md) | **한국어**

ComfyUI 사용자를 위한 CustomTkinter 기반 데스크톱 GUI 도구입니다. Civitai와 Hugging Face Hub 모델을 각각 탭으로 분리해 탐색·다운로드하고, 분할된 safetensors 파일을 하나로 병합할 수 있습니다.

![ComfySupporter - Civitai 탭](docs/screenshots/civitai-tab.png)

## 탭 구성

### Civitai 탭
- 모델 페이지에서 복사한 **AIR** 값(`urn:air:zimageturbo:lora:civitai:53601@2530097`)을 붙여넣으면 해당 modelId/versionId로 모델 정보를 불러옵니다.
- `modelId` 또는 `modelId@versionId` 형태의 숫자만 입력해도 동작합니다.
- 버전에 포함된 파일(모델 본체, VAE 등)을 체크박스로 선택해 다운로드합니다.
- 로그인 필요(gated) 모델은 설정에 Civitai API 키를 등록해야 다운로드됩니다.

### Hugging Face 탭
- 모델 카드(repo id) 입력 → 파일 브라우저(트리 뷰)로 저장소 구조 탐색 (하위 폴더 지연 로딩)
- 파일/폴더 다중 선택 후 원하는 항목만 다운로드 (폴더 선택 시 하위 파일 전체 다운로드)
- model / dataset / space 저장소 타입 및 리비전(브랜치/태그) 선택
- **폴더 구조 유지** 체크박스 (기본값: 해제 — 하위 폴더 없이 평탄하게 저장)
- **🧩 샤드 병합**: `model-00001-of-00003.safetensors`처럼 분할된 safetensors 파일들을 하나로 병합 (텐서 바이트를 그대로 재배치하는 방식이라 bfloat16 등 어떤 dtype도 안전하게 처리, torch/numpy 불필요)

### 설정 (⚙)
- **언어**: English(기본값) / 한국어 — 선택하면 재시작 없이 즉시 전체 UI에 반영됩니다
- Hugging Face 액세스 토큰 등록/검증/삭제 (private, gated 모델 접근용)
- Civitai API 키 등록/삭제 (로그인 필요 모델 다운로드용)
- 기본 다운로드 폴더 지정
- 위 값들은 모두 프로젝트 루트의 `.env`에 저장됩니다 (아래 "저장 위치" 참고)

## 실행 방법

```powershell
.\.venv\Scripts\python.exe main.py
```

## 단일 실행 파일로 빌드하기

Windows(`.exe`) / Linux / macOS(`.app`)용 독립 실행 파일을 PyInstaller로 빌드할 수 있습니다.
자세한 내용은 [`packaging/README.md`](packaging/README.md) 참고.

```bat
REM Windows
packaging\build_windows.bat
```
```bash
# Linux
bash packaging/build_linux.sh
# macOS
bash packaging/build_macos.sh
```

반드시 빌드하려는 OS에서 직접 실행해야 합니다 (크로스 컴파일 불가).

## 설치된 패키지

- `customtkinter`
- `huggingface_hub`
- `httpx` (Civitai API 통신용)
- `python-dotenv` (`.env` 설정 관리용)

## 저장 위치

**Hugging Face 토큰, Civitai API 키, 기본 다운로드 폴더, 언어 설정 등 모든 설정은 프로젝트 루트의 `.env` 파일 하나에 저장됩니다** (`HF_TOKEN`, `CIVITAI_API_KEY`, `DOWNLOAD_DIR`, `LANGUAGE`, ...). `huggingface_hub`의 자체 토큰 저장소(`huggingface-cli login`이 쓰던 `~/.cache/huggingface/token`)는 더 이상 사용하지 않습니다 — HF 토큰도 오직 `.env`의 `HF_TOKEN` 값을 그때그때 API 호출에 `token=` 인자로 넘기는 방식으로만 씁니다.

- `.env`는 `.gitignore`에 등록되어 있어 git에 커밋되지 않습니다. 새로 시작하려면 `.env.example`을 `.env`로 복사해 값을 채우거나, 앱의 설정(⚙) 창에서 저장하면 자동으로 `.env`에 기록됩니다.
- 처음 실행 시 `.env`가 없고 예전 버전이 쓰던 `~/.hf_downloader/config.json` 또는 `huggingface-cli`가 저장해둔 토큰이 있으면 값을 자동으로 한 번씩 옮겨옵니다.
- `.env`는 **평문**입니다 — 저장소를 공개(public)로 올릴 경우 실수로 커밋하지 않도록 `.gitignore` 설정을 반드시 유지하세요.

> `huggingface_hub` 라이브러리 자체는 계속 설치되어 있습니다 — Hugging Face 탭의 모델 조회/다운로드 기능(`hf_hub_download`, `list_repo_tree` 등)이 이 라이브러리에 의존하기 때문입니다. 이번에 정리한 것은 그 라이브러리가 자체적으로 관리하던 **토큰 저장 파일**(`huggingface-cli login`의 결과물)뿐입니다.
