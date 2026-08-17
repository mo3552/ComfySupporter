"""ComfySupporter v1.0 — root window: tabbed Civitai / Hugging Face downloader."""

from __future__ import annotations

import customtkinter as ctk

from .civitai_tab import CivitaiTab
from .hf_tab import HuggingFaceTab
from .i18n import t
from .settings_dialog import SettingsDialog

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("ComfySupporter v1.0")
        self.geometry("980x680")
        self.minsize(760, 520)

        self._build_ui()

    # ------------------------------------------------------------------
    def _build_ui(self):
        self._build_top_bar()

        self.tabview = ctk.CTkTabview(self)
        self.tabview.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        civitai_tab_frame = self.tabview.add(t("app.tab_civitai"))
        hf_tab_frame = self.tabview.add(t("app.tab_huggingface"))

        self.civitai_tab = CivitaiTab(civitai_tab_frame)
        self.civitai_tab.pack(fill="both", expand=True)

        self.hf_tab = HuggingFaceTab(hf_tab_frame)
        self.hf_tab.pack(fill="both", expand=True)

        self.tabview.set(t("app.tab_civitai"))

    def _build_top_bar(self):
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=12, pady=(12, 0))

        ctk.CTkLabel(
            bar, text="ComfySupporter", font=ctk.CTkFont(size=16, weight="bold")
        ).pack(side="left", padx=(4, 0))

        settings_btn = ctk.CTkButton(
            bar, text=t("app.settings_button"), width=90, command=self._open_settings
        )
        settings_btn.pack(side="right")

    def _open_settings(self):
        SettingsDialog(self, on_saved=self._on_settings_saved)

    def _on_settings_saved(self, language_changed: bool = False):
        if language_changed:
            self._rebuild_ui()
        else:
            self.civitai_tab.refresh_from_config()
            self.hf_tab.refresh_from_config()

    def _rebuild_ui(self):
        """Tear down and recreate the whole UI so every widget picks up the
        newly selected language's text. A handful of simple text fields are
        preserved across the rebuild; the file browser/list contents reset
        (the user can just reload — this keeps the switch simple and safe).
        """
        hf_state = {
            "repo": self.hf_tab.repo_var.get(),
            "dir": self.hf_tab.dir_var.get(),
            "revision": self.hf_tab.revision_var.get(),
            "repo_type": self.hf_tab.repo_type_var.get(),
            "keep_structure": self.hf_tab.keep_structure_var.get(),
        }
        civ_state = {
            "air": self.civitai_tab.air_var.get(),
            "dir": self.civitai_tab.dir_var.get(),
        }

        for child in self.winfo_children():
            child.destroy()

        self._build_ui()

        self.hf_tab.repo_var.set(hf_state["repo"])
        self.hf_tab.dir_var.set(hf_state["dir"])
        self.hf_tab.revision_var.set(hf_state["revision"])
        self.hf_tab.repo_type_var.set(hf_state["repo_type"])
        self.hf_tab.keep_structure_var.set(hf_state["keep_structure"])
        self.civitai_tab.air_var.set(civ_state["air"])
        self.civitai_tab.dir_var.set(civ_state["dir"])


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
