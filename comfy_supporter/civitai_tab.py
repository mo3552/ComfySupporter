"""Civitai model browser + downloader tab."""

from __future__ import annotations

import threading
import tkinter.filedialog as filedialog
import tkinter.messagebox as messagebox
from pathlib import Path

import customtkinter as ctk

from . import civitai_client as cc
from . import config as app_config
from . import hf_client  # reuse format_size() for byte-level progress text
from .i18n import t


class CivitaiTab(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")

        self.cfg = app_config.load_config()
        self.current_info: cc.CivitaiVersionInfo | None = None
        self.file_vars: list[tuple[cc.CivitaiFile, ctk.BooleanVar]] = []
        self._cancel_flag = False
        self._download_thread: threading.Thread | None = None
        self.last_download_dir: str | None = None

        self._build_top_bar()
        self._build_info_panel()
        self._build_file_list()
        self._build_bottom_bar()

        if self.cfg.get("last_civitai_air"):
            self.air_var.set(self.cfg["last_civitai_air"])

    def refresh_from_config(self):
        """Called by the root window after Settings are saved."""
        self.cfg = app_config.load_config()
        self.dir_var.set(self.cfg.get("download_dir", ""))

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------
    def _build_top_bar(self):
        bar = ctk.CTkFrame(self)
        bar.pack(fill="x", padx=12, pady=(12, 6))

        ctk.CTkLabel(bar, text=t("civitai.air_label")).pack(side="left", padx=(10, 6), pady=10)

        self.air_var = ctk.StringVar()
        self.air_entry = ctk.CTkEntry(
            bar,
            textvariable=self.air_var,
            placeholder_text="urn:air:zimageturbo:lora:civitai:53601@2530097",
        )
        self.air_entry.pack(side="left", fill="x", expand=True, padx=6, pady=10)
        self.air_entry.bind("<Return>", lambda _e: self._on_load_clicked())

        self.load_btn = ctk.CTkButton(
            bar, text=t("civitai.load_button"), width=100, command=self._on_load_clicked
        )
        self.load_btn.pack(side="left", padx=(6, 10), pady=10)

    def _build_info_panel(self):
        frame = ctk.CTkFrame(self)
        frame.pack(fill="x", padx=12, pady=6)
        self.info_label = ctk.CTkLabel(
            frame,
            text=t("civitai.info_placeholder"),
            anchor="w",
            justify="left",
        )
        self.info_label.pack(fill="x", padx=12, pady=10)

    def _build_file_list(self):
        outer = ctk.CTkFrame(self)
        outer.pack(fill="both", expand=True, padx=12, pady=6)

        self.file_list_frame = ctk.CTkScrollableFrame(outer, label_text=t("civitai.file_list_label"))
        self.file_list_frame.pack(fill="both", expand=True, padx=4, pady=4)

        self.status_label = ctk.CTkLabel(self, text="")
        self.status_label.pack(fill="x", padx=16, pady=(0, 4))

    def _build_bottom_bar(self):
        bar = ctk.CTkFrame(self)
        bar.pack(fill="x", padx=12, pady=(6, 12))

        ctk.CTkLabel(bar, text=t("civitai.download_dir_label")).pack(
            side="left", padx=(10, 6), pady=10
        )
        self.dir_var = ctk.StringVar(value=self.cfg.get("download_dir", ""))
        dir_entry = ctk.CTkEntry(bar, textvariable=self.dir_var)
        dir_entry.pack(side="left", fill="x", expand=True, padx=6, pady=10)
        ctk.CTkButton(bar, text=t("civitai.browse_button"), width=90, command=self._browse_dir).pack(
            side="left", padx=6, pady=10
        )

        self.download_btn = ctk.CTkButton(
            bar, text=t("civitai.download_button"), width=130, command=self._on_download_clicked
        )
        self.download_btn.pack(side="left", padx=(12, 6), pady=10)

        self.cancel_btn = ctk.CTkButton(
            bar, text=t("civitai.cancel_button"), width=80, fg_color="gray40",
            command=self._on_cancel_clicked, state="disabled",
        )
        self.cancel_btn.pack(side="left", padx=6, pady=10)

        progress_frame = ctk.CTkFrame(self, fg_color="transparent")
        progress_frame.pack(fill="x", padx=16, pady=(0, 10))
        self.progress_bar = ctk.CTkProgressBar(progress_frame)
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x", side="left", expand=True)
        self.progress_label = ctk.CTkLabel(progress_frame, text="", width=140, anchor="e")
        self.progress_label.pack(side="left", padx=(10, 0))

    # ------------------------------------------------------------------
    def _browse_dir(self):
        path = filedialog.askdirectory(initialdir=self.dir_var.get() or None)
        if path:
            self.dir_var.set(path)
            app_config.set_value("download_dir", path)

    def _set_status(self, text: str):
        self.status_label.configure(text=text)

    def _api_key(self) -> str | None:
        return app_config.load_config().get("civitai_api_key") or None

    # ------------------------------------------------------------------
    # Loading model version info
    # ------------------------------------------------------------------
    def _on_load_clicked(self):
        air_text = self.air_var.get().strip()
        if not air_text:
            messagebox.showwarning(
                t("civitai.warn_input_required_title"), t("civitai.warn_input_required_msg")
            )
            return
        try:
            air = cc.parse_air(air_text)
        except cc.CivitaiError as e:
            messagebox.showerror(t("civitai.format_error_title"), str(e))
            return

        self.load_btn.configure(state="disabled")
        self._set_status(t("civitai.status_loading"))
        api_key = self._api_key()

        def worker():
            try:
                info = cc.fetch_version_info(air, api_key=api_key)
            except cc.CivitaiError as e:
                self.after(0, lambda e=e: self._on_load_error(str(e)))
                return
            self.after(0, lambda: self._on_load_success(info))

        threading.Thread(target=worker, daemon=True).start()

    def _on_load_error(self, message: str):
        self.load_btn.configure(state="normal")
        self._set_status(t("civitai.status_error", message=message))
        messagebox.showerror(t("civitai.load_failed_title"), message)

    def _on_load_success(self, info: cc.CivitaiVersionInfo):
        self.load_btn.configure(state="normal")
        self.current_info = info
        self.info_label.configure(
            text=t(
                "civitai.info_loaded",
                model_name=info.model_name,
                version_name=info.version_name,
                base_model=info.base_model,
                model_type=info.model_type,
                model_id=info.model_id,
                version_id=info.version_id,
            )
        )
        self._populate_file_list(info.files)
        self._set_status(t("civitai.status_file_count", count=len(info.files)))
        app_config.set_value("last_civitai_air", self.air_var.get().strip())

    def _populate_file_list(self, files: list[cc.CivitaiFile]):
        for child in self.file_list_frame.winfo_children():
            child.destroy()
        self.file_vars = []
        for f in files:
            var = ctk.BooleanVar(value=f.primary or len(files) == 1)
            primary_suffix = t("civitai.file_primary_suffix") if f.primary else ""
            label = f"{f.name}  ({cc.format_size_kb(f.size_kb)}, {f.type}{primary_suffix})"
            cb = ctk.CTkCheckBox(self.file_list_frame, text=label, variable=var)
            cb.pack(anchor="w", padx=8, pady=4)
            self.file_vars.append((f, var))

    # ------------------------------------------------------------------
    # Download
    # ------------------------------------------------------------------
    def _on_download_clicked(self):
        if not self.current_info:
            messagebox.showwarning(
                t("civitai.warn_no_model_title"), t("civitai.warn_no_model_msg")
            )
            return
        selected = [f for f, var in self.file_vars if var.get()]
        if not selected:
            messagebox.showwarning(
                t("civitai.warn_no_selection_title"), t("civitai.warn_no_selection_msg")
            )
            return

        local_dir = self.dir_var.get().strip()
        if not local_dir:
            messagebox.showwarning(t("civitai.warn_no_path_title"), t("civitai.warn_no_path_msg"))
            return

        info = self.current_info
        model_subdir = f"civitai__{info.model_id}_{info.version_id}"
        local_dir = str(Path(local_dir) / model_subdir)

        self.download_btn.configure(state="disabled")
        self.cancel_btn.configure(state="normal")
        self._cancel_flag = False
        self.progress_bar.set(0)
        self.progress_label.configure(text="")
        self._set_status(t("civitai.status_preparing"))

        api_key = self._api_key()
        total_files = len(selected)

        def worker():
            written: list[str] = []
            for idx, f in enumerate(selected, start=1):
                if self._cancel_flag:
                    break
                dest = Path(local_dir) / f.name

                def on_progress(done, total, _idx=idx, _f=f):
                    self.after(
                        0, lambda: self._update_progress(_f.name, _idx, total_files, done, total)
                    )

                try:
                    cc.download_file(
                        f.download_url,
                        dest,
                        api_key=api_key,
                        on_progress=on_progress,
                        should_cancel=lambda: self._cancel_flag,
                    )
                    written.append(str(dest))
                except cc.CivitaiError as e:
                    if self._cancel_flag:
                        break
                    self.after(0, lambda e=e: self._on_download_error(str(e)))
                    return

            self.after(0, lambda: self._on_download_finished(written, local_dir))

        self._download_thread = threading.Thread(target=worker, daemon=True)
        self._download_thread.start()

    def _update_progress(
        self, filename: str, idx: int, total: int, bytes_done: int, bytes_total: int
    ):
        file_fraction = bytes_done / bytes_total if bytes_total else 0
        overall_fraction = ((idx - 1) + file_fraction) / total if total else 0
        self.progress_bar.set(overall_fraction)
        pct = int(file_fraction * 100)
        self.progress_label.configure(text=f"{idx}/{total} ({pct}%)")
        size_text = f"{hf_client.format_size(bytes_done)} / {hf_client.format_size(bytes_total)}"
        self._set_status(t("civitai.status_byte_progress", filename=filename, size=size_text))

    def _on_download_error(self, message: str):
        self.download_btn.configure(state="normal")
        self.cancel_btn.configure(state="disabled")
        self._set_status(t("civitai.status_error", message=message))
        messagebox.showerror(t("civitai.download_failed_title"), message)

    def _on_download_finished(self, written: list[str], local_dir: str):
        self.download_btn.configure(state="normal")
        self.cancel_btn.configure(state="disabled")
        self.last_download_dir = local_dir
        if self._cancel_flag:
            self._set_status(t("civitai.status_cancelled", count=len(written)))
        else:
            self._set_status(
                t("civitai.status_download_done", count=len(written), local_dir=local_dir)
            )
            self.progress_bar.set(1)

    def _on_cancel_clicked(self):
        self._cancel_flag = True
        self.cancel_btn.configure(state="disabled")
        self._set_status(t("civitai.status_cancelling"))
