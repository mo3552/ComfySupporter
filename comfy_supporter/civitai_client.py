"""Thin wrapper around the Civitai REST API.

Civitai identifies a specific model version using an "AIR" URI, e.g.::

    urn:air:zimageturbo:lora:civitai:53601@2530097
    #        ecosystem  type  source   modelId  versionId

Copying the AIR value from a model's page on civitai.com is the fastest way
to point this tool at an exact version to download.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import httpx

from .i18n import t

API_BASE = "https://civitai.com/api/v1"

_AIR_RE = re.compile(
    r"^urn:air:(?P<ecosystem>[^:]+):(?P<type>[^:]+):(?P<source>[^:]+):"
    r"(?P<model_id>\d+)(?:@(?P<version_id>\d+))?$"
)


class CivitaiError(RuntimeError):
    pass


@dataclass
class AirRef:
    ecosystem: str
    type: str
    source: str
    model_id: int
    version_id: int | None


def parse_air(air: str) -> AirRef:
    """Parse an AIR URI, or a bare numeric model id, into an ``AirRef``."""
    air = air.strip()
    if not air:
        raise CivitaiError(t("civitai_client.error.empty_input"))

    m = _AIR_RE.match(air)
    if m:
        d = m.groupdict()
        return AirRef(
            ecosystem=d["ecosystem"],
            type=d["type"],
            source=d["source"],
            model_id=int(d["model_id"]),
            version_id=int(d["version_id"]) if d["version_id"] else None,
        )

    # Allow a plain "modelId" or "modelId@versionId" as a convenience.
    if re.match(r"^\d+(@\d+)?$", air):
        parts = air.split("@")
        return AirRef(
            ecosystem="",
            type="",
            source="civitai",
            model_id=int(parts[0]),
            version_id=int(parts[1]) if len(parts) > 1 else None,
        )

    raise CivitaiError(t("civitai_client.error.bad_air_format", air=air))


@dataclass
class CivitaiFile:
    id: int
    name: str
    size_kb: float
    type: str
    primary: bool
    download_url: str


@dataclass
class CivitaiVersionInfo:
    model_id: int
    version_id: int
    model_name: str
    version_name: str
    base_model: str
    model_type: str
    files: list[CivitaiFile] = field(default_factory=list)


def _headers(api_key: str | None) -> dict:
    return {"Authorization": f"Bearer {api_key}"} if api_key else {}


def _raise_for_status(resp: httpx.Response):
    if resp.status_code == 401:
        raise CivitaiError(t("civitai_client.error.unauthorized"))
    if resp.status_code == 404:
        raise CivitaiError(t("civitai_client.error.not_found"))
    if resp.status_code >= 400:
        raise CivitaiError(
            t("civitai_client.error.api_error", status=resp.status_code, body=resp.text[:200])
        )


def fetch_version_info(air: AirRef, api_key: str | None = None) -> CivitaiVersionInfo:
    """Resolve an AirRef to full model-version metadata + downloadable files."""
    try:
        with httpx.Client(timeout=30, follow_redirects=True) as client:
            if air.version_id is not None:
                resp = client.get(
                    f"{API_BASE}/model-versions/{air.version_id}", headers=_headers(api_key)
                )
                _raise_for_status(resp)
                version = resp.json()
                model_name = (version.get("model") or {}).get("name", "")
                model_type = (version.get("model") or {}).get("type", "")
            else:
                resp = client.get(
                    f"{API_BASE}/models/{air.model_id}", headers=_headers(api_key)
                )
                _raise_for_status(resp)
                data = resp.json()
                versions = data.get("modelVersions", [])
                if not versions:
                    raise CivitaiError(t("civitai_client.error.no_versions"))
                version = versions[0]  # most recent first
                model_name = data.get("name", "")
                model_type = data.get("type", "")
    except httpx.RequestError as e:
        raise CivitaiError(t("civitai_client.error.connection_failed", error=e)) from e

    files = [
        CivitaiFile(
            id=f.get("id"),
            name=f.get("name", f"file_{f.get('id')}"),
            size_kb=f.get("sizeKB", 0) or 0,
            type=f.get("type", ""),
            primary=bool(f.get("primary", False)),
            download_url=f.get("downloadUrl", ""),
        )
        for f in version.get("files", [])
    ]
    if not files:
        raise CivitaiError(t("civitai_client.error.no_files"))

    return CivitaiVersionInfo(
        model_id=version.get("modelId", air.model_id),
        version_id=version.get("id"),
        model_name=model_name,
        version_name=version.get("name", ""),
        base_model=version.get("baseModel", ""),
        model_type=model_type,
        files=files,
    )


def _with_token(url: str, api_key: str | None) -> str:
    if not api_key:
        return url
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}token={api_key}"


def download_file(
    url: str,
    dest_path: str | Path,
    api_key: str | None = None,
    on_progress: Callable[[int, int], None] | None = None,
    should_cancel: Callable[[], bool] | None = None,
) -> Path:
    """Stream-download a single Civitai file to ``dest_path``."""
    dest_path = Path(dest_path)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest_path.with_suffix(dest_path.suffix + ".part")

    try:
        with httpx.stream(
            "GET",
            _with_token(url, api_key),
            headers=_headers(api_key),
            timeout=60,
            follow_redirects=True,
        ) as resp:
            _raise_for_status(resp)
            total = int(resp.headers.get("content-length") or 0)
            written = 0
            try:
                with open(tmp_path, "wb") as f:
                    for chunk in resp.iter_bytes(chunk_size=1024 * 1024):
                        if should_cancel and should_cancel():
                            raise CivitaiError(t("civitai_client.error.cancelled"))
                        if not chunk:
                            continue
                        f.write(chunk)
                        written += len(chunk)
                        if on_progress:
                            on_progress(written, total)
            except Exception:
                tmp_path.unlink(missing_ok=True)
                raise
    except httpx.RequestError as e:
        raise CivitaiError(t("civitai_client.error.download_connection_error", error=e)) from e

    tmp_path.replace(dest_path)
    return dest_path


def format_size_kb(size_kb: float) -> str:
    size = float(size_kb) * 1024
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} {unit}"
        size /= 1024
    return f"{size:.1f} TB"
