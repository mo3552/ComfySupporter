"""Minimal i18n layer: language selection + string lookup.

Usage: ``from .i18n import t`` then ``t("some.key")`` or, for strings with
placeholders, ``t("some.key", name=value)`` (uses ``str.format``).

To add a new UI string: add an entry to STRINGS below with "en" and "ko"
text, then call ``t("your.new.key")`` wherever it's needed. A missing
translation falls back to English, then to the key itself, so a typo fails
loud (visible mismatched text) instead of crashing.
"""

from __future__ import annotations

from . import config as app_config

SUPPORTED_LANGUAGES: dict[str, str] = {"en": "English", "ko": "한국어"}
DEFAULT_LANGUAGE = "en"

_current_language: str | None = None  # cached after first lookup


def get_language() -> str:
    global _current_language
    if _current_language is None:
        lang = app_config.load_config().get("language") or DEFAULT_LANGUAGE
        _current_language = lang if lang in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE
    return _current_language


def set_language(lang: str) -> None:
    global _current_language
    if lang not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Unsupported language: {lang}")
    _current_language = lang
    app_config.set_value("language", lang)


def t(key: str, **kwargs) -> str:
    entry = STRINGS.get(key)
    if entry is None:
        return key
    text = entry.get(get_language()) or entry.get(DEFAULT_LANGUAGE) or key
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, IndexError):
            return text
    return text


STRINGS: dict[str, dict[str, str]] = {
    # ---------------------------------------------------------------- app.py
    "app.settings_button": {"en": "⚙ Settings", "ko": "⚙ 설정"},
    "app.tab_civitai": {"en": "Civitai", "ko": "Civitai"},
    "app.tab_huggingface": {"en": "Hugging Face", "ko": "Hugging Face"},

    # ------------------------------------------------------------- hf_tab.py
    "hf.repo_label": {"en": "Model card (repo id)", "ko": "모델 카드 (repo id)"},
    "hf.repo_placeholder": {
        "en": "e.g. meta-llama/Llama-3.1-8B-Instruct",
        "ko": "예: meta-llama/Llama-3.1-8B-Instruct",
    },
    "hf.revision_label": {"en": "Revision", "ko": "리비전"},
    "hf.load_button": {"en": "Load", "ko": "불러오기"},
    "hf.merge_button": {"en": "🧩 Merge shards", "ko": "🧩 샤드 병합"},
    "hf.tree_name": {"en": "Name", "ko": "이름"},
    "hf.tree_size": {"en": "Size", "ko": "크기"},
    "hf.status_initial": {
        "en": "Enter a model card and click 'Load'.",
        "ko": "모델 카드를 입력하고 '불러오기'를 누르세요.",
    },
    "hf.download_dir_label": {"en": "Download location", "ko": "다운로드 위치"},
    "hf.browse_button": {"en": "Browse", "ko": "찾아보기"},
    "hf.keep_structure": {"en": "Keep folder structure", "ko": "폴더 구조 유지"},
    "hf.download_button": {"en": "Download selected", "ko": "선택 다운로드"},
    "hf.cancel_button": {"en": "Cancel", "ko": "취소"},
    "hf.warn_input_required_title": {"en": "Input required", "ko": "입력 필요"},
    "hf.warn_input_required_msg": {
        "en": "Enter a model card (repo id).",
        "ko": "모델 카드(repo id)를 입력하세요.",
    },
    "hf.status_loading": {"en": "Loading '{repo_id}'...", "ko": "'{repo_id}' 불러오는 중..."},
    "hf.load_failed_title": {"en": "Load failed", "ko": "불러오기 실패"},
    "hf.status_loaded": {
        "en": "'{repo_id}' — {count} files (top level)",
        "ko": "'{repo_id}' — 파일 {count}개 (최상위)",
    },
    "hf.warn_no_model_title": {"en": "No model", "ko": "모델 없음"},
    "hf.warn_no_model_msg": {"en": "Load a model first.", "ko": "먼저 모델을 불러오세요."},
    "hf.warn_no_selection_title": {"en": "Nothing selected", "ko": "선택 없음"},
    "hf.warn_no_selection_msg": {
        "en": "Select a file or folder to download.",
        "ko": "다운로드할 파일 또는 폴더를 선택하세요.",
    },
    "hf.warn_no_path_title": {"en": "No path", "ko": "경로 없음"},
    "hf.warn_no_path_msg": {
        "en": "Specify a download location.",
        "ko": "다운로드 위치를 지정하세요.",
    },
    "hf.status_computing_files": {
        "en": "Computing the list of files to download...",
        "ko": "다운로드할 파일 목록을 계산하는 중...",
    },
    "hf.error_no_files": {
        "en": "No files in the selected item(s).",
        "ko": "선택된 항목에 파일이 없습니다.",
    },
    "hf.status_downloading_verb": {"en": "Downloading", "ko": "다운로드 중"},
    "hf.status_done_verb": {"en": "Done", "ko": "완료"},
    "hf.status_file_progress": {
        "en": "{verb}: {filename}",
        "ko": "{verb}: {filename}",
    },
    "hf.status_byte_progress": {
        "en": "Downloading: {filename} ({size})",
        "ko": "다운로드 중: {filename} ({size})",
    },
    "hf.download_failed_title": {"en": "Download failed", "ko": "다운로드 실패"},
    "hf.status_error": {"en": "Error: {message}", "ko": "오류: {message}"},
    "hf.status_cancelled": {
        "en": "Cancelled — {count} file(s) downloaded so far.",
        "ko": "취소됨 — {count}개 파일까지 다운로드됨.",
    },
    "hf.status_download_done": {
        "en": "Done: saved {count} file(s) to '{local_dir}'.",
        "ko": "완료: {count}개 파일을 '{local_dir}' 에 저장했습니다.",
    },
    "hf.status_cancelling": {
        "en": "Cancelling... will stop after the current file finishes.",
        "ko": "취소 중... 현재 파일 다운로드 후 중단됩니다.",
    },

    # -------------------------------------------------------- civitai_tab.py
    "civitai.air_label": {"en": "AIR / Model ID", "ko": "AIR / 모델 ID"},
    "civitai.load_button": {"en": "Load", "ko": "불러오기"},
    "civitai.info_placeholder": {
        "en": (
            "Copy the AIR value from a Civitai model page, paste it in, and click 'Load'.\n"
            "(You can find the 'urn:air:...' value in the model page's file details.)"
        ),
        "ko": (
            "Civitai 모델 페이지에서 AIR 값을 복사해 붙여넣고 '불러오기'를 누르세요.\n"
            "(모델 페이지의 파일 상세정보에서 'urn:air:...' 형식의 값을 확인할 수 있습니다.)"
        ),
    },
    "civitai.file_list_label": {"en": "Files to download", "ko": "다운로드할 파일"},
    "civitai.download_dir_label": {"en": "Download location", "ko": "다운로드 위치"},
    "civitai.browse_button": {"en": "Browse", "ko": "찾아보기"},
    "civitai.download_button": {"en": "Download selected", "ko": "선택 다운로드"},
    "civitai.cancel_button": {"en": "Cancel", "ko": "취소"},
    "civitai.warn_input_required_title": {"en": "Input required", "ko": "입력 필요"},
    "civitai.warn_input_required_msg": {
        "en": "Enter an AIR value or model ID.",
        "ko": "AIR 값 또는 모델 ID를 입력하세요.",
    },
    "civitai.format_error_title": {"en": "Format error", "ko": "형식 오류"},
    "civitai.status_loading": {"en": "Loading...", "ko": "불러오는 중..."},
    "civitai.status_error": {"en": "Error: {message}", "ko": "오류: {message}"},
    "civitai.load_failed_title": {"en": "Load failed", "ko": "불러오기 실패"},
    "civitai.info_loaded": {
        "en": (
            "Model: {model_name}   |   Version: {version_name}\n"
            "Base model: {base_model}   |   Type: {model_type}   |   "
            "modelId={model_id}, versionId={version_id}"
        ),
        "ko": (
            "모델: {model_name}   |   버전: {version_name}\n"
            "베이스 모델: {base_model}   |   타입: {model_type}   |   "
            "modelId={model_id}, versionId={version_id}"
        ),
    },
    "civitai.status_file_count": {"en": "{count} file(s)", "ko": "파일 {count}개"},
    "civitai.file_primary_suffix": {"en": " · primary", "ko": " · 기본"},
    "civitai.warn_no_model_title": {"en": "No model", "ko": "모델 없음"},
    "civitai.warn_no_model_msg": {"en": "Load a model first.", "ko": "먼저 모델을 불러오세요."},
    "civitai.warn_no_selection_title": {"en": "Nothing selected", "ko": "선택 없음"},
    "civitai.warn_no_selection_msg": {
        "en": "Select a file to download.",
        "ko": "다운로드할 파일을 선택하세요.",
    },
    "civitai.warn_no_path_title": {"en": "No path", "ko": "경로 없음"},
    "civitai.warn_no_path_msg": {
        "en": "Specify a download location.",
        "ko": "다운로드 위치를 지정하세요.",
    },
    "civitai.status_preparing": {"en": "Preparing download...", "ko": "다운로드 준비 중..."},
    "civitai.status_byte_progress": {
        "en": "Downloading: {filename} ({size})",
        "ko": "다운로드 중: {filename} ({size})",
    },
    "civitai.download_failed_title": {"en": "Download failed", "ko": "다운로드 실패"},
    "civitai.status_cancelled": {
        "en": "Cancelled — {count} file(s) downloaded so far.",
        "ko": "취소됨 — {count}개 파일까지 다운로드됨.",
    },
    "civitai.status_download_done": {
        "en": "Done: saved {count} file(s) to '{local_dir}'.",
        "ko": "완료: {count}개 파일을 '{local_dir}' 에 저장했습니다.",
    },
    "civitai.status_cancelling": {
        "en": "Cancelling... will stop after the current file finishes.",
        "ko": "취소 중... 현재 파일 다운로드 후 중단됩니다.",
    },

    # --------------------------------------------------------- settings_dialog.py
    "settings.title": {"en": "Settings", "ko": "설정"},
    "settings.language_section": {"en": "Language", "ko": "언어"},
    "settings.language_hint": {
        "en": "Changes apply immediately.",
        "ko": "변경 사항은 즉시 적용됩니다.",
    },
    "settings.hf_section": {
        "en": "Hugging Face Access Token",
        "ko": "Hugging Face 액세스 토큰",
    },
    "settings.show": {"en": "Show", "ko": "표시"},
    "settings.hf_hint": {
        "en": "You can create a token at huggingface.co/settings/tokens",
        "ko": "huggingface.co/settings/tokens 에서 토큰을 생성할 수 있습니다.",
    },
    "settings.verify_button": {"en": "Verify", "ko": "확인"},
    "settings.delete_button": {"en": "Delete", "ko": "삭제"},
    "settings.civitai_section": {"en": "Civitai API Key", "ko": "Civitai API 키"},
    "settings.civitai_placeholder": {"en": "Civitai API key", "ko": "civitai API 키"},
    "settings.civitai_hint": {
        "en": (
            "You can create a key under 'API Keys' at civitai.com/user/account.\n"
            "Required to download models that require login."
        ),
        "ko": (
            "civitai.com/user/account 의 'API Keys'에서 키를 생성할 수 있습니다.\n"
            "로그인 필요 모델을 다운로드하려면 이 키가 있어야 합니다."
        ),
    },
    "settings.download_dir_section": {
        "en": "Default Download Folder",
        "ko": "기본 다운로드 폴더",
    },
    "settings.save_button": {"en": "Save", "ko": "저장"},
    "settings.close_button": {"en": "Close", "ko": "닫기"},
    "settings.enter_token": {"en": "Enter a token.", "ko": "토큰을 입력하세요."},
    "settings.verifying": {"en": "Verifying...", "ko": "확인 중..."},
    "settings.token_valid": {
        "en": "Valid token. (user: {name})",
        "ko": "유효한 토큰입니다. (사용자: {name})",
    },
    "settings.token_invalid": {
        "en": "Invalid token: {error}",
        "ko": "토큰이 유효하지 않습니다: {error}",
    },
    "settings.token_deleted": {"en": "Token deleted.", "ko": "토큰이 삭제되었습니다."},
    "settings.save_failed": {"en": "Save failed: {error}", "ko": "저장 실패: {error}"},

    # ---------------------------------------------------------- merge_dialog.py
    "merge.title": {"en": "Merge Safetensors Shards", "ko": "Safetensors 샤드 병합"},
    "merge.auto_scan_button": {"en": "Auto-scan folder", "ko": "폴더에서 자동 탐색"},
    "merge.pick_files_button": {"en": "Pick files directly", "ko": "파일 직접 선택"},
    "merge.output_label": {"en": "Output file", "ko": "출력 파일"},
    "merge.browse_button": {"en": "Browse", "ko": "찾아보기"},
    "merge.delete_after": {
        "en": "Delete original shards after a successful merge",
        "ko": "병합 성공 후 원본 샤드 삭제",
    },
    "merge.status_initial": {
        "en": "Pick a folder or select files directly.",
        "ko": "폴더를 선택하거나 파일을 직접 고르세요.",
    },
    "merge.start_button": {"en": "Start merge", "ko": "병합 시작"},
    "merge.cancel_button": {"en": "Cancel", "ko": "취소"},
    "merge.close_button": {"en": "Close", "ko": "닫기"},
    "merge.scan_failed_title": {"en": "Scan failed", "ko": "탐색 실패"},
    "merge.no_shards_title": {"en": "No shards found", "ko": "샤드 없음"},
    "merge.no_shards_msg": {
        "en": (
            "No split safetensors files (e.g. model-00001-of-00003.safetensors) "
            "were found in this folder. Use 'Pick files directly' instead."
        ),
        "ko": (
            "이 폴더에서 분할된 safetensors 파일(예: model-00001-of-00003.safetensors)을 "
            "찾지 못했습니다. '파일 직접 선택'으로 골라주세요."
        ),
    },
    "merge.file_filter_all": {"en": "All files", "ko": "모든 파일"},
    "merge.shard_line": {
        "en": "{name}  ({size}, {count} tensors)",
        "ko": "{name}  ({size}, 텐서 {count}개)",
    },
    "merge.error_prefix": {"en": "[error: {error}]", "ko": "[오류: {error}]"},
    "merge.status_shards_selected": {
        "en": "{count} shard(s) selected (total {size})",
        "ko": "샤드 {count}개 선택됨 (합계 {size})",
    },
    "merge.warn_too_few_title": {"en": "Not enough shards", "ko": "샤드 부족"},
    "merge.warn_too_few_msg": {
        "en": "Select 2 or more shards to merge.",
        "ko": "합칠 샤드를 2개 이상 선택하세요.",
    },
    "merge.warn_no_path_title": {"en": "No path", "ko": "경로 없음"},
    "merge.warn_no_path_msg": {
        "en": "Specify an output file path.",
        "ko": "출력 파일 경로를 지정하세요.",
    },
    "merge.overwrite_confirm_title": {"en": "Confirm overwrite", "ko": "덮어쓰기 확인"},
    "merge.overwrite_confirm_msg": {
        "en": "'{path}' already exists. Overwrite it?",
        "ko": "'{path}' 파일이 이미 존재합니다. 덮어쓸까요?",
    },
    "merge.status_merging": {"en": "Merging...", "ko": "병합 중..."},
    "merge.unexpected_error": {
        "en": "Unexpected error: {error}",
        "ko": "예기치 않은 오류: {error}",
    },
    "merge.failed_title": {"en": "Merge failed", "ko": "병합 실패"},
    "merge.status_error": {"en": "Error: {message}", "ko": "오류: {message}"},
    "merge.status_done": {"en": "Done: '{path}'", "ko": "완료: '{path}'"},
    "merge.done_title": {"en": "Merge complete", "ko": "병합 완료"},
    "merge.done_msg": {
        "en": "Merged into file:\n'{path}'",
        "ko": "'{path}'\n파일로 병합되었습니다.",
    },
    "merge.status_cancelling": {"en": "Cancelling...", "ko": "취소 중..."},

    # ------------------------------------------------------------- hf_client.py
    "hf_client.error.empty_token": {"en": "Token is empty.", "ko": "토큰이 비어 있습니다."},
    "hf_client.error.repo_not_found": {
        "en": "Model not found: {repo_id}",
        "ko": "모델을 찾을 수 없습니다: {repo_id}",
    },
    "hf_client.error.gated_repo": {
        "en": (
            "This is a gated model. Enter a valid token in Settings and make sure "
            "you've been granted access on the model page."
        ),
        "ko": (
            "접근이 제한된(gated) 모델입니다. 설정에서 유효한 토큰을 입력하고 "
            "모델 페이지에서 접근 승인을 받았는지 확인하세요."
        ),
    },
    "hf_client.error.revision_not_found": {
        "en": "Revision not found: {revision}",
        "ko": "리비전을 찾을 수 없습니다: {revision}",
    },
    "hf_client.error.repo_info_failed": {
        "en": "Could not load model info: {error}",
        "ko": "모델 정보를 불러오지 못했습니다: {error}",
    },
    "hf_client.error.file_not_found": {
        "en": "File not found: {filename}",
        "ko": "파일을 찾을 수 없습니다: {filename}",
    },
    "hf_client.error.download_failed": {
        "en": "Failed to download '{filename}': {error}",
        "ko": "'{filename}' 다운로드 실패: {error}",
    },

    # -------------------------------------------------------- civitai_client.py
    "civitai_client.error.empty_input": {
        "en": "Enter an AIR value or model ID.",
        "ko": "AIR 값 또는 모델 ID를 입력하세요.",
    },
    "civitai_client.error.bad_air_format": {
        "en": "Invalid AIR format: '{air}'\nExample: urn:air:zimageturbo:lora:civitai:53601@2530097",
        "ko": "AIR 형식이 올바르지 않습니다: '{air}'\n예: urn:air:zimageturbo:lora:civitai:53601@2530097",
    },
    "civitai_client.error.unauthorized": {
        "en": "Authentication failed. Check that a valid Civitai API key is set in Settings.",
        "ko": "인증에 실패했습니다. 설정에서 유효한 Civitai API 키를 등록했는지 확인하세요.",
    },
    "civitai_client.error.not_found": {
        "en": "Model (or version) not found.",
        "ko": "모델(또는 버전)을 찾을 수 없습니다.",
    },
    "civitai_client.error.api_error": {
        "en": "Civitai API error ({status}): {body}",
        "ko": "Civitai API 오류 ({status}): {body}",
    },
    "civitai_client.error.no_versions": {
        "en": "This model has no downloadable versions.",
        "ko": "이 모델에는 다운로드 가능한 버전이 없습니다.",
    },
    "civitai_client.error.connection_failed": {
        "en": "Could not connect to Civitai: {error}",
        "ko": "Civitai에 연결하지 못했습니다: {error}",
    },
    "civitai_client.error.no_files": {
        "en": "This version has no downloadable files.",
        "ko": "이 버전에는 다운로드 가능한 파일이 없습니다.",
    },
    "civitai_client.error.cancelled": {
        "en": "The user cancelled the download.",
        "ko": "사용자가 다운로드를 취소했습니다.",
    },
    "civitai_client.error.download_connection_error": {
        "en": "Connection error while downloading: {error}",
        "ko": "다운로드 중 연결 오류: {error}",
    },

    # ----------------------------------------------------- safetensors_merge.py
    "safetensors.error.invalid_file": {
        "en": "'{filename}' is not a valid safetensors file.",
        "ko": "'{filename}'이 유효한 safetensors 파일이 아닙니다.",
    },
    "safetensors.error.truncated_header": {
        "en": "'{filename}' was truncated while reading its header.",
        "ko": "'{filename}' 헤더를 읽는 중 파일이 잘렸습니다.",
    },
    "safetensors.error.corrupt_header": {
        "en": "'{filename}' has a corrupt header: {error}",
        "ko": "'{filename}' 헤더가 손상되었습니다: {error}",
    },
    "safetensors.error.missing_shards": {
        "en": "The following shards from the index file are missing from the folder: {missing}",
        "ko": "인덱스 파일에 있는 다음 샤드가 폴더에 없습니다: {missing}",
    },
    "safetensors.error.too_few_shards": {
        "en": "Need 2 or more shards to merge.",
        "ko": "합칠 샤드가 2개 이상 필요합니다.",
    },
    "safetensors.error.output_is_shard": {
        "en": "The output path is the same as one of the source shards.",
        "ko": "출력 파일 경로가 원본 샤드 중 하나와 같습니다.",
    },
    "safetensors.error.duplicate_tensor": {
        "en": "Tensor name duplicated across shards: '{name}' (shard: {filename})",
        "ko": "텐서 이름이 여러 샤드에 중복됩니다: '{name}' (샤드: {filename})",
    },
    "safetensors.error.bad_offsets": {
        "en": "'{filename}' has invalid offsets for tensor '{name}'.",
        "ko": "'{filename}'의 텐서 '{name}' 오프셋이 잘못되었습니다.",
    },
    "safetensors.error.no_tensors": {
        "en": "The selected shards contain no tensors.",
        "ko": "선택된 샤드에 텐서가 없습니다.",
    },
    "safetensors.error.cancelled": {
        "en": "The user cancelled the merge.",
        "ko": "사용자가 병합을 취소했습니다.",
    },
    "safetensors.error.unexpected_eof": {
        "en": "Unexpected end of file while reading '{filename}'.",
        "ko": "'{filename}'을 읽는 중 예기치 않게 끝났습니다.",
    },
}
