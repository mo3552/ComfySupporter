"""Thin wrapper around huggingface_hub for the GUI downloader."""

from __future__ import annotations

import io
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

from tqdm import tqdm as _base_tqdm

from huggingface_hub import HfApi, hf_hub_download
from huggingface_hub.errors import (
    EntryNotFoundError,
    GatedRepoError,
    RepositoryNotFoundError,
    RevisionNotFoundError,
)
from huggingface_hub import whoami as _hf_whoami

from . import config as app_config
from .i18n import t


# ---------------------------------------------------------------------------
# Token management — stored in the project-local ``.env`` file (via
# ``config.py``), same as the Civitai API key. This app no longer touches
# huggingface_hub's own credential store (``huggingface-cli login``'s
# ``~/.cache/huggingface/token``); the token here is only ever passed
# explicitly as a ``token=`` argument to huggingface_hub calls.
# ---------------------------------------------------------------------------

def get_saved_token() -> str | None:
    return app_config.load_config().get("hf_token") or None


def save_token(token: str) -> None:
    token = token.strip()
    if not token:
        raise ValueError(t("hf_client.error.empty_token"))
    app_config.set_value("hf_token", token)


def clear_token() -> None:
    try:
        app_config.set_value("hf_token", "")
    except Exception:
        pass


def whoami(token: str | None = None) -> dict:
    """Raises on invalid token."""
    return _hf_whoami(token=token)


# ---------------------------------------------------------------------------
# Repo browsing
# ---------------------------------------------------------------------------

@dataclass
class RepoEntry:
    path: str          # full path in repo, e.g. "subdir/file.bin"
    name: str          # basename
    is_dir: bool
    size: int | None    # bytes, None for directories


class HfRepoError(RuntimeError):
    """Raised for user-facing repo access errors (not found / gated / etc)."""


def _api(token: str | None) -> HfApi:
    return HfApi(token=token)


def list_repo_entries(
    repo_id: str,
    path_in_repo: str = "",
    revision: str = "main",
    repo_type: str = "model",
    token: str | None = None,
) -> list[RepoEntry]:
    """List the immediate children of a path inside a repo (non-recursive)."""
    api = _api(token)
    try:
        items = api.list_repo_tree(
            repo_id,
            path_in_repo=path_in_repo or None,
            recursive=False,
            repo_type=repo_type,
            revision=revision,
        )
        entries: list[RepoEntry] = []
        for item in items:
            is_dir = type(item).__name__ == "RepoFolder"
            entries.append(
                RepoEntry(
                    path=item.path,
                    name=item.path.rsplit("/", 1)[-1],
                    is_dir=is_dir,
                    size=None if is_dir else getattr(item, "size", None),
                )
            )
        # Folders first, then files, alphabetically.
        entries.sort(key=lambda e: (not e.is_dir, e.name.lower()))
        return entries
    except RepositoryNotFoundError as e:
        raise HfRepoError(t("hf_client.error.repo_not_found", repo_id=repo_id)) from e
    except GatedRepoError as e:
        raise HfRepoError(t("hf_client.error.gated_repo")) from e
    except RevisionNotFoundError as e:
        raise HfRepoError(t("hf_client.error.revision_not_found", revision=revision)) from e
    except Exception as e:  # noqa: BLE001 - surface as a friendly error
        raise HfRepoError(t("hf_client.error.repo_info_failed", error=e)) from e


def list_all_files_under(
    repo_id: str,
    path_in_repo: str,
    revision: str = "main",
    repo_type: str = "model",
    token: str | None = None,
) -> list[RepoEntry]:
    """Recursively list all files (not directories) under a given path."""
    api = _api(token)
    items = api.list_repo_tree(
        repo_id,
        path_in_repo=path_in_repo or None,
        recursive=True,
        repo_type=repo_type,
        revision=revision,
    )
    files = []
    for item in items:
        if type(item).__name__ != "RepoFolder":
            files.append(
                RepoEntry(
                    path=item.path,
                    name=item.path.rsplit("/", 1)[-1],
                    is_dir=False,
                    size=getattr(item, "size", None),
                )
            )
    return files


# ---------------------------------------------------------------------------
# Downloading
# ---------------------------------------------------------------------------

def _make_progress_tqdm_class(callback: Callable[[int, int], None]):
    """Build a tqdm subclass that reports byte progress via ``callback``
    instead of printing a bar to the console.

    ``hf_hub_download`` calls ``progress.update(chunk_size)`` for every chunk
    received, with ``self.total`` set to the file size. We hijack that to
    drive the GUI's progress bar instead of a terminal render.
    """

    class _CallbackTqdm(_base_tqdm):
        def __init__(self, *args, **kwargs):
            # Redirect tqdm's own rendering away from the real console.
            kwargs["file"] = io.StringIO()
            super().__init__(*args, **kwargs)

        def update(self, n=1):
            ret = super().update(n)
            try:
                callback(self.n, self.total or 0)
            except Exception:
                pass
            return ret

    return _CallbackTqdm


def download_files(
    repo_id: str,
    filenames: Iterable[str],
    local_dir: str,
    revision: str = "main",
    repo_type: str = "model",
    token: str | None = None,
    on_file_start: Callable[[str, int, int], None] | None = None,
    on_file_done: Callable[[str, int, int], None] | None = None,
    on_progress: Callable[[str, int, int, int, int], None] | None = None,
    should_cancel: Callable[[], bool] | None = None,
    flatten: bool = False,
) -> list[str]:
    """Download a list of files.

    By default the repo's subfolder structure (e.g. ``unet/config.json``) is
    preserved under ``local_dir`` — this matches the original repo layout and
    avoids collisions between same-named files in different folders. Pass
    ``flatten=True`` to drop all subfolders and place every file directly
    under ``local_dir`` instead (later duplicates overwrite earlier ones).

    ``on_progress(filename, file_idx, file_total, bytes_done, bytes_total)``
    is invoked periodically while a file streams in, so callers can drive a
    byte-accurate progress bar instead of only updating at file boundaries.

    Returns the list of local file paths written.
    """
    filenames = list(filenames)
    total = len(filenames)
    written: list[str] = []
    Path(local_dir).mkdir(parents=True, exist_ok=True)

    for idx, filename in enumerate(filenames, start=1):
        if should_cancel and should_cancel():
            break
        if on_file_start:
            on_file_start(filename, idx, total)

        tqdm_class = None
        if on_progress is not None:
            def _cb(n, tot, _filename=filename, _idx=idx):
                on_progress(_filename, _idx, total, n, tot)

            tqdm_class = _make_progress_tqdm_class(_cb)

        try:
            path = hf_hub_download(
                repo_id=repo_id,
                filename=filename,
                revision=revision,
                repo_type=repo_type,
                local_dir=local_dir,
                token=token,
                tqdm_class=tqdm_class,
            )
            if flatten and "/" in filename:
                dest = Path(local_dir) / Path(filename).name
                if Path(path).resolve() != dest.resolve():
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(path, dest)
                    path = str(dest)
            written.append(path)
        except EntryNotFoundError as e:
            raise HfRepoError(t("hf_client.error.file_not_found", filename=filename)) from e
        except Exception as e:  # noqa: BLE001
            raise HfRepoError(t("hf_client.error.download_failed", filename=filename, error=e)) from e
        if on_file_done:
            on_file_done(filename, idx, total)

    if flatten:
        _remove_empty_dirs(local_dir)

    return written


def _remove_empty_dirs(root: str) -> None:
    """Remove now-empty subdirectories left behind after flattening.
    Never removes ``root`` itself or a non-empty ``.cache`` folder still in use.
    """
    root_path = Path(root)
    if not root_path.is_dir():
        return
    for dirpath in sorted(root_path.rglob("*"), key=lambda p: len(p.parts), reverse=True):
        if dirpath.is_dir() and dirpath != root_path:
            try:
                dirpath.rmdir()  # only succeeds if empty
            except OSError:
                pass


def cleanup_local_cache(local_dir: str) -> None:
    """Remove the bookkeeping ``.cache/huggingface`` folder that
    ``hf_hub_download`` leaves inside ``local_dir`` (used to track ETags so
    re-downloads can skip unchanged files). Safe to delete; only means the
    next download of the same repo won't be able to skip unchanged files.
    """
    cache_dir = Path(local_dir) / ".cache"
    if cache_dir.exists():
        shutil.rmtree(cache_dir, ignore_errors=True)


def format_size(num_bytes: int | None) -> str:
    if num_bytes is None:
        return ""
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} {unit}"
        size /= 1024
    return f"{size:.1f} TB"
