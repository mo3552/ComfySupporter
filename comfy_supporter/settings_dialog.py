"""Settings window: language, Hugging Face token, Civitai API key, default download folder."""

from __future__ import annotations

import threading
import tkinter.filedialog as filedialog
from typing import Callable

import customtkinter as ctk

from . import config as app_config
from . import hf_client
from . import i18n
from .i18n import t


class SettingsDialog(ctk.CTkToplevel):
    def __init__(self, master, on_saved: Callable[[bool], None] | None = None):
        super().__init__(master)
        self.title(t("settings.title"))
        self.geometry("560x660")
        self.minsize(480, 460)
        self.transient(master)
        self.grab_set()

        self._on_saved = on_saved
        self._initial_language = i18n.get_language()
        cfg = app_config.load_config()

        body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=4, pady=(4, 0))

        # --- Language ---------------------------------------------------------------
        ctk.CTkLabel(body, text=t("settings.language_section"), anchor="w").pack(
            fill="x", padx=16, pady=(16, 4)
        )
        self.language_var = ctk.StringVar(value=i18n.SUPPORTED_LANGUAGES[self._initial_language])
        self._language_by_label = {v: k for k, v in i18n.SUPPORTED_LANGUAGES.items()}
        ctk.CTkOptionMenu(
            body,
            values=list(i18n.SUPPORTED_LANGUAGES.values()),
            variable=self.language_var,
            width=160,
        ).pack(anchor="w", padx=16)
        ctk.CTkLabel(
            body,
            text=t("settings.language_hint"),
            text_color="gray60",
            font=ctk.CTkFont(size=11),
            anchor="w",
        ).pack(fill="x", padx=16, pady=(4, 0))

        ctk.CTkFrame(body, height=1, fg_color="gray30").pack(fill="x", padx=16, pady=18)

        # --- Hugging Face token -------------------------------------------------
        ctk.CTkLabel(body, text=t("settings.hf_section"), anchor="w").pack(
            fill="x", padx=16, pady=(0, 4)
        )

        hf_token_frame = ctk.CTkFrame(body, fg_color="transparent")
        hf_token_frame.pack(fill="x", padx=16)

        current_token = hf_client.get_saved_token() or ""
        self.hf_token_var = ctk.StringVar(value=current_token)
        self.hf_token_entry = ctk.CTkEntry(
            hf_token_frame, textvariable=self.hf_token_var, show="*", placeholder_text="hf_..."
        )
        self.hf_token_entry.pack(side="left", fill="x", expand=True)

        self.hf_show_var = ctk.BooleanVar(value=False)

        def toggle_hf_show():
            self.hf_token_entry.configure(show="" if self.hf_show_var.get() else "*")

        ctk.CTkCheckBox(
            hf_token_frame, text=t("settings.show"), variable=self.hf_show_var,
            command=toggle_hf_show, width=60,
        ).pack(side="left", padx=(8, 0))

        ctk.CTkLabel(
            body,
            text=t("settings.hf_hint"),
            text_color="gray60",
            font=ctk.CTkFont(size=11),
            anchor="w",
        ).pack(fill="x", padx=16, pady=(4, 0))

        self.hf_token_status = ctk.CTkLabel(body, text="", anchor="w", font=ctk.CTkFont(size=11))
        self.hf_token_status.pack(fill="x", padx=16, pady=(4, 8))

        hf_btn_frame = ctk.CTkFrame(body, fg_color="transparent")
        hf_btn_frame.pack(fill="x", padx=16)
        ctk.CTkButton(
            hf_btn_frame, text=t("settings.verify_button"), width=90, command=self._verify_hf_token
        ).pack(side="left")
        ctk.CTkButton(
            hf_btn_frame, text=t("settings.delete_button"), width=90, fg_color="gray40",
            command=self._clear_hf_token,
        ).pack(side="left", padx=(8, 0))

        ctk.CTkFrame(body, height=1, fg_color="gray30").pack(fill="x", padx=16, pady=18)

        # --- Civitai API key ------------------------------------------------------
        ctk.CTkLabel(body, text=t("settings.civitai_section"), anchor="w").pack(
            fill="x", padx=16, pady=(0, 4)
        )

        civitai_frame = ctk.CTkFrame(body, fg_color="transparent")
        civitai_frame.pack(fill="x", padx=16)

        self.civitai_key_var = ctk.StringVar(value=cfg.get("civitai_api_key", ""))
        self.civitai_key_entry = ctk.CTkEntry(
            civitai_frame, textvariable=self.civitai_key_var, show="*",
            placeholder_text=t("settings.civitai_placeholder"),
        )
        self.civitai_key_entry.pack(side="left", fill="x", expand=True)

        self.civitai_show_var = ctk.BooleanVar(value=False)

        def toggle_civitai_show():
            self.civitai_key_entry.configure(show="" if self.civitai_show_var.get() else "*")

        ctk.CTkCheckBox(
            civitai_frame,
            text=t("settings.show"),
            variable=self.civitai_show_var,
            command=toggle_civitai_show,
            width=60,
        ).pack(side="left", padx=(8, 0))

        ctk.CTkLabel(
            body,
            text=t("settings.civitai_hint"),
            text_color="gray60",
            font=ctk.CTkFont(size=11),
            anchor="w",
            justify="left",
        ).pack(fill="x", padx=16, pady=(4, 8))

        civitai_btn_frame = ctk.CTkFrame(body, fg_color="transparent")
        civitai_btn_frame.pack(fill="x", padx=16)
        ctk.CTkButton(
            civitai_btn_frame, text=t("settings.delete_button"), width=90, fg_color="gray40",
            command=self._clear_civitai_key,
        ).pack(side="left")

        ctk.CTkFrame(body, height=1, fg_color="gray30").pack(fill="x", padx=16, pady=18)

        # --- Default download directory -------------------------------------------
        ctk.CTkLabel(body, text=t("settings.download_dir_section"), anchor="w").pack(
            fill="x", padx=16, pady=(0, 4)
        )

        dir_frame = ctk.CTkFrame(body, fg_color="transparent")
        dir_frame.pack(fill="x", padx=16, pady=(0, 16))

        self.dir_var = ctk.StringVar(value=cfg.get("download_dir", ""))
        ctk.CTkEntry(dir_frame, textvariable=self.dir_var).pack(
            side="left", fill="x", expand=True
        )
        ctk.CTkButton(
            dir_frame, text=t("settings.browse_button"), width=90, command=self._browse_dir
        ).pack(side="left", padx=(8, 0))

        # --- Save / Close -----------------------------------------------------------
        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(fill="x", padx=20, pady=16, side="bottom")
        ctk.CTkButton(bottom, text=t("settings.save_button"), width=100, command=self._save).pack(
            side="right"
        )
        ctk.CTkButton(
            bottom, text=t("settings.close_button"), width=100, fg_color="gray40",
            command=self.destroy,
        ).pack(side="right", padx=(0, 8))

    def _browse_dir(self):
        path = filedialog.askdirectory(initialdir=self.dir_var.get() or None)
        if path:
            self.dir_var.set(path)

    def _verify_hf_token(self):
        token = self.hf_token_var.get().strip()
        if not token:
            self.hf_token_status.configure(text=t("settings.enter_token"), text_color="#e07b39")
            return
        self.hf_token_status.configure(text=t("settings.verifying"), text_color="gray60")

        def worker():
            try:
                info = hf_client.whoami(token=token)
                name = info.get("name", "?")
                self.after(
                    0,
                    lambda: self.hf_token_status.configure(
                        text=t("settings.token_valid", name=name), text_color="#2fa84f"
                    ),
                )
            except Exception as e:  # noqa: BLE001
                self.after(
                    0,
                    lambda e=e: self.hf_token_status.configure(
                        text=t("settings.token_invalid", error=e), text_color="#e0473e"
                    ),
                )

        threading.Thread(target=worker, daemon=True).start()

    def _clear_hf_token(self):
        hf_client.clear_token()
        self.hf_token_var.set("")
        self.hf_token_status.configure(text=t("settings.token_deleted"), text_color="gray60")

    def _clear_civitai_key(self):
        self.civitai_key_var.set("")
        app_config.set_value("civitai_api_key", "")

    def _save(self):
        token = self.hf_token_var.get().strip()
        if token:
            try:
                hf_client.save_token(token)
            except Exception as e:  # noqa: BLE001
                self.hf_token_status.configure(
                    text=t("settings.save_failed", error=e), text_color="#e0473e"
                )
                return

        app_config.set_value("civitai_api_key", self.civitai_key_var.get().strip())
        app_config.set_value("download_dir", self.dir_var.get().strip())

        selected_lang = self._language_by_label.get(self.language_var.get(), self._initial_language)
        language_changed = selected_lang != self._initial_language
        if language_changed:
            i18n.set_language(selected_lang)

        if self._on_saved:
            self._on_saved(language_changed)
        self.destroy()
