"""Application-level configuration, stored in a project-local ``.env`` file.

Both the Hugging Face token and the Civitai API key live in this ``.env``
file at the project root (this app does not use huggingface_hub's own
credential store / ``huggingface-cli login`` at all). ``.env`` is listed in
``.gitignore`` so it never gets committed/pushed alongside the source — only
``.env.example`` (with blank placeholder values) is tracked in git.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from dotenv import dotenv_values, set_key

if getattr(sys, "frozen", False):
    # Running as a PyInstaller-built executable: __file__ points inside a
    # bundled/temp extraction dir, not somewhere we can persist to. Use the
    # folder the executable itself lives in instead, so settings survive
    # between runs of the built app.
    PROJECT_ROOT = Path(sys.executable).resolve().parent
else:
    PROJECT_ROOT = Path(__file__).resolve().parent.parent

ENV_PATH = PROJECT_ROOT / ".env"

# Legacy location used before the .env migration (kept only to auto-import
# a user's existing settings once; never written to again).
_LEGACY_CONFIG_PATH = Path.home() / ".hf_downloader" / "config.json"

# internal (lower_snake, used throughout the app) -> .env key (UPPER_SNAKE)
_KEY_MAP: dict[str, str] = {
    "download_dir": "DOWNLOAD_DIR",
    "last_repo_id": "LAST_REPO_ID",
    "civitai_api_key": "CIVITAI_API_KEY",
    "last_civitai_air": "LAST_CIVITAI_AIR",
    "hf_token": "HF_TOKEN",
    "language": "LANGUAGE",
}

DEFAULTS: dict[str, Any] = {
    "download_dir": str(Path.home() / "Downloads" / "ai_models"),
    "last_repo_id": "",
    "civitai_api_key": "",
    "language": "en",
    "last_civitai_air": "",
    "hf_token": "",
}


def _migrate_legacy_config_if_needed() -> None:
    """One-time import of settings from the pre-.env JSON config file."""
    if ENV_PATH.exists() or not _LEGACY_CONFIG_PATH.exists():
        return
    import json

    try:
        with open(_LEGACY_CONFIG_PATH, "r", encoding="utf-8") as f:
            legacy = json.load(f)
    except (json.JSONDecodeError, OSError):
        return

    ENV_PATH.touch()
    for internal_key, env_key in _KEY_MAP.items():
        if internal_key in legacy and legacy[internal_key] not in (None, ""):
            set_key(str(ENV_PATH), env_key, str(legacy[internal_key]), quote_mode="always")


def _migrate_hf_token_if_needed() -> None:
    """One-time import of an existing token from huggingface_hub's own
    credential store (``huggingface-cli login``), the first time ``HF_TOKEN``
    doesn't exist in ``.env`` yet. Once ``HF_TOKEN`` is present (even set to
    empty, e.g. after the user clears it in Settings) this never runs again.
    """
    if ENV_PATH.exists() and "HF_TOKEN" in dotenv_values(ENV_PATH):
        return
    try:
        from huggingface_hub import get_token as _hf_get_token

        token = _hf_get_token()
    except Exception:
        token = None
    if not ENV_PATH.exists():
        ENV_PATH.touch()
    set_key(str(ENV_PATH), "HF_TOKEN", token or "", quote_mode="always")


def load_config() -> dict[str, Any]:
    _migrate_legacy_config_if_needed()
    _migrate_hf_token_if_needed()
    if not ENV_PATH.exists():
        return dict(DEFAULTS)

    raw = dotenv_values(ENV_PATH)
    config = dict(DEFAULTS)
    for internal_key, env_key in _KEY_MAP.items():
        value = raw.get(env_key)
        if value is not None:
            config[internal_key] = value
    return config


def save_config(config: dict[str, Any]) -> None:
    for key, value in config.items():
        if key in _KEY_MAP:
            set_value(key, value)


def set_value(key: str, value: Any) -> None:
    env_key = _KEY_MAP.get(key)
    if env_key is None:
        raise KeyError(f"Unknown config key: {key}")
    if not ENV_PATH.exists():
        ENV_PATH.touch()
    set_key(str(ENV_PATH), env_key, "" if value is None else str(value), quote_mode="always")
