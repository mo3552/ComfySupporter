"""GUI dialog for merging sharded .safetensors files into one."""

from __future__ import annotations

import threading
import tkinter.filedialog as filedialog
import tkinter.messagebox as messagebox
from pathlib import Path

import customtkinter as ctk

from . import safetensors_merge as sm
from .hf_client import format_size
from .i18n import t


class MergeDialog(ctk.CTkToplevel):
    def __init__(self, master, initial_folder: str | None = None):
        super().__init__(master)
        self.title(t("merge.title"))
        self.geometry("620x520")
        self.minsize(560, 460)
        self.transient(master)
        self.grab_set()

        self.shards: list[Path] = []
        self._cancel_flag = False
        self._merging = False

        self._build_ui()

        if initial_folder:
            self._load_from_folder(initial_folder)

    # ------------------------------------------------------------------
    def _build_ui(self):
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(16, 8))

        ctk.CTkButton(top, text=t("merge.auto_scan_button"), command=self._browse_folder).pack(
            side="left"
        )
        ctk.CTkButton(top, text=t("merge.pick_files_button"), command=self._browse_files).pack(
            side="left", padx=(8, 0)
        )

        list_frame = ctk.CTkFrame(self)
        list_frame.pack(fill="both", expand=True, padx=16, pady=8)

        self.list_box = ctk.CTkTextbox(list_frame, wrap="none")
        self.list_box.pack(fill="both", expand=True, padx=4, pady=4)
        self.list_box.configure(state="disabled")

        out_frame = ctk.CTkFrame(self, fg_color="transparent")
        out_frame.pack(fill="x", padx=16, pady=(0, 4))
        ctk.CTkLabel(out_frame, text=t("merge.output_label")).pack(side="left", padx=(0, 6))
        self.output_var = ctk.StringVar()
        ctk.CTkEntry(out_frame, textvariable=self.output_var).pack(
            side="left", fill="x", expand=True
        )
        ctk.CTkButton(
            out_frame, text=t("merge.browse_button"), width=90, command=self._browse_output
        ).pack(side="left", padx=(8, 0))

        opt_frame = ctk.CTkFrame(self, fg_color="transparent")
        opt_frame.pack(fill="x", padx=16, pady=(4, 4))
        self.delete_shards_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            opt_frame, text=t("merge.delete_after"), variable=self.delete_shards_var
        ).pack(side="left")

        self.status_label = ctk.CTkLabel(self, text=t("merge.status_initial"))
        self.status_label.pack(fill="x", padx=16, pady=(4, 2))

        progress_frame = ctk.CTkFrame(self, fg_color="transparent")
        progress_frame.pack(fill="x", padx=16, pady=(0, 8))
        self.progress_bar = ctk.CTkProgressBar(progress_frame)
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x", side="left", expand=True)
        self.progress_label = ctk.CTkLabel(progress_frame, text="", width=110, anchor="e")
        self.progress_label.pack(side="left", padx=(10, 0))

        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(fill="x", padx=16, pady=(0, 16), side="bottom")
        self.merge_btn = ctk.CTkButton(
            bottom, text=t("merge.start_button"), command=self._on_merge_clicked
        )
        self.merge_btn.pack(side="right")
        self.cancel_btn = ctk.CTkButton(
            bottom, text=t("merge.cancel_button"), fg_color="gray40", state="disabled",
            command=self._on_cancel,
        )
        self.cancel_btn.pack(side="right", padx=(0, 8))
        ctk.CTkButton(
            bottom, text=t("merge.close_button"), width=90, fg_color="gray40", command=self.destroy
        ).pack(side="left")

    # ------------------------------------------------------------------
    def _browse_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self._load_from_folder(folder)

    def _load_from_folder(self, folder: str):
        try:
            shards = sm.discover_shards(folder)
        except sm.SafetensorsMergeError as e:
            messagebox.showerror(t("merge.scan_failed_title"), str(e))
            return
        if not shards:
            messagebox.showinfo(t("merge.no_shards_title"), t("merge.no_shards_msg"))
            return
        self._set_shards(shards)

    def _browse_files(self):
        paths = filedialog.askopenfilenames(
            filetypes=[("safetensors", "*.safetensors"), (t("merge.file_filter_all"), "*.*")]
        )
        if not paths:
            return
        shards = sorted((Path(p) for p in paths), key=sm.shard_sort_key)
        self._set_shards(shards)

    def _set_shards(self, shards: list[Path]):
        self.shards = shards
        total_size = 0
        lines = []
        for s in shards:
            try:
                info = sm.inspect_shard(s)
                total_size += info.size
                lines.append(
                    t(
                        "merge.shard_line",
                        name=s.name,
                        size=format_size(info.size),
                        count=info.tensor_count,
                    )
                )
            except sm.SafetensorsMergeError as e:
                lines.append(f"{s.name}  {t('merge.error_prefix', error=e)}")

        self.list_box.configure(state="normal")
        self.list_box.delete("1.0", "end")
        self.list_box.insert("1.0", "\n".join(lines))
        self.list_box.configure(state="disabled")

        if shards:
            default_out = shards[0].parent / sm.suggest_output_name(shards)
            self.output_var.set(str(default_out))

        self.status_label.configure(
            text=t("merge.status_shards_selected", count=len(shards), size=format_size(total_size))
        )

    def _browse_output(self):
        initial = self.output_var.get()
        path = filedialog.asksaveasfilename(
            defaultextension=".safetensors",
            filetypes=[("safetensors", "*.safetensors")],
            initialfile=Path(initial).name if initial else "merged.safetensors",
            initialdir=str(Path(initial).parent) if initial else None,
        )
        if path:
            self.output_var.set(path)

    # ------------------------------------------------------------------
    def _on_merge_clicked(self):
        if self._merging:
            return
        if len(self.shards) < 2:
            messagebox.showwarning(t("merge.warn_too_few_title"), t("merge.warn_too_few_msg"))
            return
        output_path = self.output_var.get().strip()
        if not output_path:
            messagebox.showwarning(t("merge.warn_no_path_title"), t("merge.warn_no_path_msg"))
            return
        if Path(output_path).exists():
            if not messagebox.askyesno(
                t("merge.overwrite_confirm_title"),
                t("merge.overwrite_confirm_msg", path=output_path),
            ):
                return

        self._merging = True
        self._cancel_flag = False
        self.merge_btn.configure(state="disabled")
        self.cancel_btn.configure(state="normal")
        self.progress_bar.set(0)
        self.status_label.configure(text=t("merge.status_merging"))

        shards = list(self.shards)
        delete_after = self.delete_shards_var.get()

        def on_progress(done, total):
            self.after(0, lambda: self._update_progress(done, total))

        def worker():
            try:
                result = sm.merge_shards(
                    shards,
                    Path(output_path),
                    on_progress=on_progress,
                    should_cancel=lambda: self._cancel_flag,
                )
            except sm.SafetensorsMergeError as e:
                self.after(0, lambda e=e: self._on_merge_error(str(e)))
                return
            except Exception as e:  # noqa: BLE001
                self.after(0, lambda e=e: self._on_merge_error(t("merge.unexpected_error", error=e)))
                return

            if delete_after:
                for s in shards:
                    try:
                        s.unlink(missing_ok=True)
                    except OSError:
                        pass

            self.after(0, lambda: self._on_merge_done(result))

        threading.Thread(target=worker, daemon=True).start()

    def _update_progress(self, done: int, total: int):
        fraction = done / total if total else 0
        self.progress_bar.set(fraction)
        self.progress_label.configure(text=f"{format_size(done)} / {format_size(total)}")

    def _on_merge_error(self, message: str):
        self._merging = False
        self.merge_btn.configure(state="normal")
        self.cancel_btn.configure(state="disabled")
        self.status_label.configure(text=t("merge.status_error", message=message))
        messagebox.showerror(t("merge.failed_title"), message)

    def _on_merge_done(self, result: Path):
        self._merging = False
        self.merge_btn.configure(state="normal")
        self.cancel_btn.configure(state="disabled")
        self.progress_bar.set(1)
        self.status_label.configure(text=t("merge.status_done", path=result))
        messagebox.showinfo(t("merge.done_title"), t("merge.done_msg", path=result))

    def _on_cancel(self):
        self._cancel_flag = True
        self.cancel_btn.configure(state="disabled")
        self.status_label.configure(text=t("merge.status_cancelling"))
