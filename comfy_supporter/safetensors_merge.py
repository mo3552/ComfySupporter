"""Merge sharded ``.safetensors`` files (e.g. ``model-00001-of-00003.safetensors``)
into a single file.

This works purely on the raw safetensors binary layout — an 8-byte little
endian header length, a JSON header describing each tensor's dtype/shape/byte
range, followed by the concatenated raw tensor bytes. Merging just means
recomputing byte offsets and copying bytes across; tensor values are never
decoded. That keeps this dependency-free (no numpy/torch) and safe for any
dtype, including ones numpy can't represent natively (e.g. bfloat16, fp8).

Reference: https://huggingface.co/docs/safetensors/index#format
"""

from __future__ import annotations

import json
import re
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .i18n import t

_HEADER_LEN_STRUCT = struct.Struct("<Q")  # unsigned little-endian 64-bit
_SHARD_INDEX_RE = re.compile(r"-(\d+)-of-(\d+)\.safetensors$")


class SafetensorsMergeError(RuntimeError):
    pass


@dataclass
class ShardInfo:
    path: Path
    size: int
    tensor_count: int


def _read_header(path: Path) -> tuple[dict, int]:
    with open(path, "rb") as f:
        raw_len = f.read(8)
        if len(raw_len) != 8:
            raise SafetensorsMergeError(t("safetensors.error.invalid_file", filename=path.name))
        (header_len,) = _HEADER_LEN_STRUCT.unpack(raw_len)
        header_bytes = f.read(header_len)
        if len(header_bytes) != header_len:
            raise SafetensorsMergeError(t("safetensors.error.truncated_header", filename=path.name))
        try:
            header = json.loads(header_bytes)
        except json.JSONDecodeError as e:
            raise SafetensorsMergeError(
                t("safetensors.error.corrupt_header", filename=path.name, error=e)
            ) from e
    data_start = 8 + header_len
    return header, data_start


def inspect_shard(path: Path) -> ShardInfo:
    header, _ = _read_header(path)
    tensor_count = sum(1 for k in header if k != "__metadata__")
    return ShardInfo(path=path, size=path.stat().st_size, tensor_count=tensor_count)


def shard_sort_key(path: Path):
    m = _SHARD_INDEX_RE.search(path.name)
    if m:
        return (0, int(m.group(1)))
    return (1, path.name.lower())


def discover_shards(folder: str | Path) -> list[Path]:
    """Find shard files in a folder, preferring the authoritative
    ``*.safetensors.index.json`` weight map when present, falling back to
    filename-pattern matching (``*-00001-of-00003.safetensors``).
    """
    folder = Path(folder)
    index_files = list(folder.glob("*.safetensors.index.json"))
    if index_files:
        with open(index_files[0], "r", encoding="utf-8") as f:
            index = json.load(f)
        weight_map = index.get("weight_map", {})
        shard_names = sorted(set(weight_map.values()), key=lambda n: shard_sort_key(Path(n)))
        shards = [folder / name for name in shard_names]
        missing = [str(s) for s in shards if not s.exists()]
        if missing:
            raise SafetensorsMergeError(
                t("safetensors.error.missing_shards", missing=", ".join(missing))
            )
        return shards

    shards = sorted(folder.glob("*-of-*.safetensors"), key=shard_sort_key)
    return shards


def suggest_output_name(shards: list[Path]) -> str:
    if not shards:
        return "merged.safetensors"
    name = shards[0].name
    merged = _SHARD_INDEX_RE.sub(".safetensors", name)
    return merged


def merge_shards(
    shard_paths: list[Path],
    output_path: Path,
    on_progress: Callable[[int, int], None] | None = None,
    should_cancel: Callable[[], bool] | None = None,
) -> Path:
    """Merge ``shard_paths`` (in the order given) into a single safetensors
    file at ``output_path``. Raises ``SafetensorsMergeError`` on bad input
    (duplicate tensor names, corrupt headers, size mismatch, etc).
    """
    if len(shard_paths) < 2:
        raise SafetensorsMergeError(t("safetensors.error.too_few_shards"))

    output_path = Path(output_path)
    if output_path in shard_paths:
        raise SafetensorsMergeError(t("safetensors.error.output_is_shard"))

    merged_header: dict = {}
    metadata: dict | None = None
    copy_plan: list[tuple[Path, int, int]] = []  # (path, offset_in_file, size)
    running_offset = 0

    for path in shard_paths:
        header, data_start = _read_header(path)
        shard_meta = header.pop("__metadata__", None)
        if shard_meta and metadata is None:
            metadata = shard_meta
        for name, info in header.items():
            if name in merged_header:
                raise SafetensorsMergeError(
                    t("safetensors.error.duplicate_tensor", name=name, filename=path.name)
                )
            start, end = info["data_offsets"]
            size = end - start
            if size < 0:
                raise SafetensorsMergeError(
                    t("safetensors.error.bad_offsets", filename=path.name, name=name)
                )
            merged_header[name] = {
                "dtype": info["dtype"],
                "shape": info["shape"],
                "data_offsets": [running_offset, running_offset + size],
            }
            copy_plan.append((path, data_start + start, size))
            running_offset += size

    if not merged_header:
        raise SafetensorsMergeError(t("safetensors.error.no_tensors"))

    if metadata:
        merged_header["__metadata__"] = metadata

    header_json = json.dumps(merged_header, separators=(",", ":")).encode("utf-8")
    # safetensors convention: pad the JSON header with spaces so the data
    # section starts at an 8-byte-aligned offset.
    pad = (-len(header_json)) % 8
    header_json += b" " * pad
    header_len = len(header_json)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    total_bytes = sum(size for _, _, size in copy_plan)
    written = 0
    chunk_size = 8 * 1024 * 1024
    tmp_path = output_path.with_suffix(output_path.suffix + ".part")

    open_files: dict[Path, "object"] = {}
    try:
        with open(tmp_path, "wb") as out:
            out.write(_HEADER_LEN_STRUCT.pack(header_len))
            out.write(header_json)
            for path, offset, size in copy_plan:
                if should_cancel and should_cancel():
                    raise SafetensorsMergeError(t("safetensors.error.cancelled"))
                f = open_files.get(path)
                if f is None:
                    f = open(path, "rb")
                    open_files[path] = f
                f.seek(offset)
                remaining = size
                while remaining > 0:
                    chunk = f.read(min(chunk_size, remaining))
                    if not chunk:
                        raise SafetensorsMergeError(
                            t("safetensors.error.unexpected_eof", filename=path.name)
                        )
                    out.write(chunk)
                    remaining -= len(chunk)
                    written += len(chunk)
                    if on_progress:
                        on_progress(written, total_bytes)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise
    finally:
        for f in open_files.values():
            f.close()

    tmp_path.replace(output_path)
    return output_path
