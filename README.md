# ComfySupporter

**English** | [한국어](README.ko.md)

A CustomTkinter desktop GUI for ComfyUI users. Browse and download models from Civitai and Hugging Face Hub in separate tabs, and merge sharded safetensors files back into one.

![ComfySupporter - Civitai tab](docs/screenshots/civitai-tab.png)

## Tabs

### Civitai tab
- Paste an **AIR** value copied from a model page (e.g. `urn:air:zimageturbo:lora:civitai:53601@2530097`) to load that exact modelId/versionId.
- A bare `modelId` or `modelId@versionId` number also works.
- Pick which files in the version to download (checkboxes) — the main model file, VAE, etc.
- Models that require login need a Civitai API key set in Settings.

### Hugging Face tab
- Enter a model card (repo id) → browse the repo structure in a file-browser tree view (subfolders load lazily).
- Multi-select files/folders and download only what you need (selecting a folder downloads everything under it).
- Choose repo type (model / dataset / space) and revision (branch/tag).
- **Keep folder structure** checkbox (default: off — files are saved flat, without subfolders).
- **🧩 Merge shards**: merges split safetensors files like `model-00001-of-00003.safetensors` back into one. Works by relocating raw tensor bytes rather than decoding them, so it safely handles any dtype (including bfloat16) without needing torch/numpy.

### Settings (⚙)
- **Language**: English (default) / 한국어 — applies to the whole UI immediately, no restart needed.
- Register/verify/delete a Hugging Face access token (for private/gated models).
- Register/delete a Civitai API key (for models that require login).
- Set the default download folder.
- All of the above are stored in a `.env` file at the project root (see "Where things are stored" below).

## Running it

```powershell
.\.venv\Scripts\python.exe main.py
```

## Building a standalone executable

You can build a standalone executable for Windows (`.exe`), Linux, or macOS (`.app`) with PyInstaller.
See [`packaging/README.md`](packaging/README.md) for details.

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

You must build on the same OS you're targeting (PyInstaller doesn't cross-compile).

## Dependencies

- `customtkinter`
- `huggingface_hub`
- `httpx` (Civitai API calls)
- `python-dotenv` (`.env` config management)

## Where things are stored

**The Hugging Face token, Civitai API key, default download folder, and language — all settings — live in a single `.env` file at the project root** (`HF_TOKEN`, `CIVITAI_API_KEY`, `DOWNLOAD_DIR`, `LANGUAGE`, ...). This app no longer uses huggingface_hub's own credential store (the `~/.cache/huggingface/token` file that `huggingface-cli login` used to write) — the HF token is only ever passed as a `token=` argument at call time, sourced from `.env`.

- `.env` is listed in `.gitignore`, so it's never committed. To start fresh, copy `.env.example` to `.env` and fill in values, or just save from the app's Settings (⚙) window — it writes to `.env` automatically.
- On first run, if `.env` doesn't exist yet and either the old `~/.hf_downloader/config.json` or a token saved by `huggingface-cli` is found, those values are imported once automatically.
- `.env` is stored in **plain text** — keep `.gitignore` intact if this repo is public, so you don't accidentally commit it.

> `huggingface_hub` itself is still a real dependency — the Hugging Face tab's browsing/download features (`hf_hub_download`, `list_repo_tree`, etc.) rely on it. What was removed is only the **token storage file** that library used to manage on its own (the result of `huggingface-cli login`).
