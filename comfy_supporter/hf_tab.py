"""Hugging Face Hub model browser + downloader tab."""

from __future__ import annotations

import threading
import tkinter.filedialog as filedialog
import tkinter.messagebox as messagebox
from tkinter import ttk
from pathlib import Path

import customtkinter as ctk

from . import config as app_config
from . import hf_client
from .i18n import t
from .merge_dialog import MergeDialog

DUMMY_SUFFIX = "__dummy__"


def _style_treeview():
    style = ttk.Style()
    style.theme_use("default")
    style.configure(
        "Hf.Treeview",
        background="#2a2d2e",
        foreground="#dce4ee",
        fieldbackground="#2a2d2e",
        borderwidth=0,
        rowheight=24,
    )
    style.map(
        "Hf.Treeview",
        background=[("selected", "#1f6aa5")],
        foreground=[("selected", "#ffffff")],
    )
    style.configure(
        "Hf.Treeview.Heading",
        background="#212121",
        foreground="#dce4ee",
        borderwidth=0,
        relief="flat",
    )
    style.map("Hf.Treeview.Heading", background=[("active", "#2a2d2e")])


class HuggingFaceTab(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")

        self.cfg = app_config.load_config()
        self.current_repo_id: str | None = None
        self.loaded_dirs: set[str] = set()
        self._cancel_flag = False
        self._download_thread: threading.Thread | None = None
        self.last_download_dir: str | None = None

        self._build_top_bar()
        self._build_file_browser()
        self._build_bottom_bar()

        if self.cfg.get("last_repo_id"):
            self.repo_var.set(self.cfg["last_repo_id"])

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

        ctk.CTkLabel(bar, text=t("hf.repo_label")).pack(side="left", padx=(10, 6), pady=10)

        self.repo_var = ctk.StringVar()
        self.repo_entry = ctk.CTkEntry(
            bar, textvariable=self.repo_var, placeholder_text=t("hf.repo_placeholder")
        )
        self.repo_entry.pack(side="left", fill="x", expand=True, padx=6, pady=10)
        self.repo_entry.bind("<Return>", lambda _e: self._on_load_repo())

        self.repo_type_var = ctk.StringVar(value="model")
        repo_type_menu = ctk.CTkOptionMenu(
            bar, values=["model", "dataset", "space"], variable=self.repo_type_var, width=100
        )
        repo_type_menu.pack(side="left", padx=6, pady=10)

        ctk.CTkLabel(bar, text=t("hf.revision_label")).pack(side="left", padx=(6, 4))
        self.revision_var = ctk.StringVar(value="main")
        revision_entry = ctk.CTkEntry(bar, textvariable=self.revision_var, width=90)
        revision_entry.pack(side="left", padx=(0, 6), pady=10)

        self.load_btn = ctk.CTkButton(bar, text=t("hf.load_button"), width=100, command=self._on_load_repo)
        self.load_btn.pack(side="left", padx=6, pady=10)

        merge_btn = ctk.CTkButton(
            bar, text=t("hf.merge_button"), width=110, command=self._open_merge_dialog
        )
        merge_btn.pack(side="left", padx=(6, 0), pady=10)

    def _build_file_browser(self):
        frame = ctk.CTkFrame(self)
        frame.pack(fill="both", expand=True, padx=12, pady=6)

        _style_treeview()

        columns = ("size",)
        self.tree = ttk.Treeview(
            frame, columns=columns, style="Hf.Treeview", selectmode="extended"
        )
        self.tree.heading("#0", text=t("hf.tree_name"))
        self.tree.heading("size", text=t("hf.tree_size"))
        self.tree.column("#0", width=560, anchor="w")
        self.tree.column("size", width=110, anchor="e", stretch=False)

        vsb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)

        self.tree.pack(side="left", fill="both", expand=True, padx=(2, 0), pady=2)
        vsb.pack(side="right", fill="y", pady=2)

        self.tree.bind("<<TreeviewOpen>>", self._on_tree_open)

        self.status_label = ctk.CTkLabel(self, text=t("hf.status_initial"))
        self.status_label.pack(fill="x", padx=16, pady=(0, 4))

    def _build_bottom_bar(self):
        bar = ctk.CTkFrame(self)
        bar.pack(fill="x", padx=12, pady=(6, 12))

        ctk.CTkLabel(bar, text=t("hf.download_dir_label")).pack(side="left", padx=(10, 6), pady=10)
        self.dir_var = ctk.StringVar(value=self.cfg.get("download_dir", ""))
        dir_entry = ctk.CTkEntry(bar, textvariable=self.dir_var)
        dir_entry.pack(side="left", fill="x", expand=True, padx=6, pady=10)
        ctk.CTkButton(bar, text=t("hf.browse_button"), width=90, command=self._browse_dir).pack(
            side="left", padx=6, pady=10
        )

        # Default OFF: most users downloading individual files don't want
        # the repo's subfolder hierarchy reproduced locally.
        self.keep_structure_var = ctk.BooleanVar(value=False)
        keep_structure_check = ctk.CTkCheckBox(
            bar, text=t("hf.keep_structure"), variable=self.keep_structure_var, width=20
        )
        keep_structure_check.pack(side="left", padx=(6, 0), pady=10)

        self.download_btn = ctk.CTkButton(
            bar, text=t("hf.download_button"), width=130, command=self._on_download_clicked
        )
        self.download_btn.pack(side="left", padx=(12, 6), pady=10)

        self.cancel_btn = ctk.CTkButton(
            bar, text=t("hf.cancel_button"), width=80, fg_color="gray40",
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
    # Safetensors shard merge
    # ------------------------------------------------------------------
    def _open_merge_dialog(self):
        initial_folder = self.last_download_dir or self.dir_var.get().strip() or None
        MergeDialog(self, initial_folder=initial_folder)

    # ------------------------------------------------------------------
    def _browse_dir(self):
        path = filedialog.askdirectory(initialdir=self.dir_var.get() or None)
        if path:
            self.dir_var.set(path)
            app_config.set_value("download_dir", path)

    # ------------------------------------------------------------------
    # Repo loading / tree browsing
    # ------------------------------------------------------------------
    def _set_status(self, text: str):
        self.status_label.configure(text=text)

    def _on_load_repo(self):
        repo_id = self.repo_var.get().strip()
        if not repo_id:
            messagebox.showwarning(
                t("hf.warn_input_required_title"), t("hf.warn_input_required_msg")
            )
            return

        self.load_btn.configure(state="disabled")
        self._set_status(t("hf.status_loading", repo_id=repo_id))
        self.tree.delete(*self.tree.get_children())
        self.loaded_dirs.clear()

        # Capture Tk variable values on the main thread before handing off
        # to the worker thread — Tk variables must not be read off-thread.
        token = hf_client.get_saved_token()
        revision = self.revision_var.get().strip() or "main"
        repo_type = self.repo_type_var.get()

        def worker():
            try:
                entries = hf_client.list_repo_entries(
                    repo_id, "", revision=revision, repo_type=repo_type, token=token
                )
            except hf_client.HfRepoError as e:
                self.after(0, lambda e=e: self._on_load_error(str(e)))
                return
            self.after(0, lambda: self._on_load_success(repo_id, entries))

        threading.Thread(target=worker, daemon=True).start()

    def _on_load_error(self, message: str):
        self.load_btn.configure(state="normal")
        self._set_status(message)
        messagebox.showerror(t("hf.load_failed_title"), message)

    def _on_load_success(self, repo_id: str, entries):
        self.current_repo_id = repo_id
        self.load_btn.configure(state="normal")
        self._set_status(t("hf.status_loaded", repo_id=repo_id, count=len(entries)))
        self._populate_node("", entries)
        app_config.set_value("last_repo_id", repo_id)

    def _populate_node(self, parent_iid: str, entries: list[hf_client.RepoEntry]):
        for entry in entries:
            display_size = hf_client.format_size(entry.size)
            iid = entry.path or entry.name
            if self.tree.exists(iid):
                continue
            node = self.tree.insert(
                parent_iid,
                "end",
                iid=iid,
                text=("📁 " if entry.is_dir else "📄 ") + entry.name,
                values=(display_size,),
            )
            if entry.is_dir:
                self.tree.insert(node, "end", iid=node + "/" + DUMMY_SUFFIX, text="")

    def _on_tree_open(self, _event):
        iid = self.tree.focus()
        if not iid or iid in self.loaded_dirs:
            return
        children = self.tree.get_children(iid)
        if not (len(children) == 1 and children[0].endswith(DUMMY_SUFFIX)):
            return  # already real content

        self.loaded_dirs.add(iid)
        repo_id = self.current_repo_id
        revision = self.revision_var.get().strip() or "main"
        repo_type = self.repo_type_var.get()
        token = hf_client.get_saved_token()
        path_in_repo = iid

        def worker():
            try:
                entries = hf_client.list_repo_entries(
                    repo_id, path_in_repo, revision=revision, repo_type=repo_type, token=token
                )
            except hf_client.HfRepoError as e:
                self.after(0, lambda e=e: self._on_load_error(str(e)))
                return
            self.after(0, lambda: self._finish_folder_load(iid, entries))

        threading.Thread(target=worker, daemon=True).start()

    def _finish_folder_load(self, node_iid: str, entries):
        for child in self.tree.get_children(node_iid):
            self.tree.delete(child)
        self._populate_node(node_iid, entries)

    # ------------------------------------------------------------------
    # Download
    # ------------------------------------------------------------------
    def _on_download_clicked(self):
        if not self.current_repo_id:
            messagebox.showwarning(t("hf.warn_no_model_title"), t("hf.warn_no_model_msg"))
            return
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning(
                t("hf.warn_no_selection_title"), t("hf.warn_no_selection_msg")
            )
            return

        local_dir = self.dir_var.get().strip()
        if not local_dir:
            messagebox.showwarning(t("hf.warn_no_path_title"), t("hf.warn_no_path_msg"))
            return
        # Keep files under a per-model subfolder for clarity.
        model_subdir = self.current_repo_id.replace("/", "__")
        local_dir = str(Path(local_dir) / model_subdir)

        self.download_btn.configure(state="disabled")
        self.cancel_btn.configure(state="normal")
        self._cancel_flag = False
        self._set_status(t("hf.status_computing_files"))
        self.progress_bar.set(0)
        self.progress_label.configure(text="")

        repo_id = self.current_repo_id
        revision = self.revision_var.get().strip() or "main"
        repo_type = self.repo_type_var.get()
        token = hf_client.get_saved_token()
        flatten = not self.keep_structure_var.get()

        def worker():
            try:
                filenames = self._resolve_filenames(selection, repo_id, revision, repo_type, token)
            except hf_client.HfRepoError as e:
                self.after(0, lambda e=e: self._on_download_error(str(e)))
                return

            if not filenames:
                self.after(0, lambda: self._on_download_error(t("hf.error_no_files")))
                return

            def on_start(filename, idx, total):
                self.after(0, lambda: self._update_progress(filename, idx, total, done=False))

            def on_done(filename, idx, total):
                self.after(0, lambda: self._update_progress(filename, idx, total, done=True))

            def on_progress(filename, idx, total, bytes_done, bytes_total):
                self.after(
                    0,
                    lambda: self._update_byte_progress(filename, idx, total, bytes_done, bytes_total),
                )

            try:
                written = hf_client.download_files(
                    repo_id,
                    filenames,
                    local_dir,
                    revision=revision,
                    repo_type=repo_type,
                    token=token,
                    on_file_start=on_start,
                    on_file_done=on_done,
                    on_progress=on_progress,
                    should_cancel=lambda: self._cancel_flag,
                    flatten=flatten,
                )
            except hf_client.HfRepoError as e:
                self.after(0, lambda e=e: self._on_download_error(str(e)))
                return

            if not self._cancel_flag:
                # Remove the internal ETag-tracking .cache folder so only the
                # actual model files remain in the download directory.
                hf_client.cleanup_local_cache(local_dir)

            self.after(0, lambda: self._on_download_finished(written, local_dir))

        self._download_thread = threading.Thread(target=worker, daemon=True)
        self._download_thread.start()

    def _resolve_filenames(self, selection, repo_id, revision, repo_type, token) -> list[str]:
        filenames: list[str] = []
        seen: set[str] = set()
        for iid in selection:
            if iid.endswith(DUMMY_SUFFIX):
                continue
            is_dir = self.tree.item(iid, "text").startswith("📁")
            if is_dir:
                sub_entries = hf_client.list_all_files_under(
                    repo_id, iid, revision=revision, repo_type=repo_type, token=token
                )
                for e in sub_entries:
                    if e.path not in seen:
                        seen.add(e.path)
                        filenames.append(e.path)
            else:
                if iid not in seen:
                    seen.add(iid)
                    filenames.append(iid)
        return filenames

    def _update_progress(self, filename: str, idx: int, total: int, done: bool):
        # Coarse file-count based fraction; refined further by
        # _update_byte_progress once bytes start streaming in.
        fraction = idx / total if done else (idx - 1) / total if total else 0
        self.progress_bar.set(fraction)
        self.progress_label.configure(text=f"{idx}/{total}")
        verb = t("hf.status_done_verb") if done else t("hf.status_downloading_verb")
        self._set_status(t("hf.status_file_progress", verb=verb, filename=filename))

    def _update_byte_progress(
        self, filename: str, idx: int, total: int, bytes_done: int, bytes_total: int
    ):
        file_fraction = bytes_done / bytes_total if bytes_total else 0
        overall_fraction = ((idx - 1) + file_fraction) / total if total else 0
        self.progress_bar.set(overall_fraction)
        pct = int(file_fraction * 100)
        self.progress_label.configure(text=f"{idx}/{total} ({pct}%)")
        size_text = f"{hf_client.format_size(bytes_done)} / {hf_client.format_size(bytes_total)}"
        self._set_status(t("hf.status_byte_progress", filename=filename, size=size_text))

    def _on_download_error(self, message: str):
        self.download_btn.configure(state="normal")
        self.cancel_btn.configure(state="disabled")
        self._set_status(t("hf.status_error", message=message))
        messagebox.showerror(t("hf.download_failed_title"), message)

    def _on_download_finished(self, written: list[str], local_dir: str):
        self.download_btn.configure(state="normal")
        self.cancel_btn.configure(state="disabled")
        self.last_download_dir = local_dir
        if self._cancel_flag:
            self._set_status(t("hf.status_cancelled", count=len(written)))
        else:
            self._set_status(t("hf.status_download_done", count=len(written), local_dir=local_dir))
            self.progress_bar.set(1)

    def _on_cancel_clicked(self):
        self._cancel_flag = True
        self.cancel_btn.configure(state="disabled")
        self._set_status(t("hf.status_cancelling"))
