from __future__ import annotations

import os
import tkinter as tk
from pathlib import Path
from tkinter import ttk

from file_renamer.folder_dialog import pick_folder
from file_renamer.renamer import RenameOptions, RenamePlan, apply_renames, plan_renames, preview_lines

COLORS = {
    "bg": "#eef2f6",
    "surface": "#ffffff",
    "surface_muted": "#f7f9fc",
    "border": "#d7dee8",
    "text": "#1f2937",
    "muted": "#64748b",
    "accent": "#0f766e",
    "accent_hover": "#0d9488",
    "accent_text": "#ffffff",
    "warn": "#b45309",
    "warn_bg": "#fff7ed",
    "ok": "#166534",
    "ok_bg": "#ecfdf3",
    "preview_bg": "#0b1220",
    "preview_fg": "#e2e8f0",
    "preview_dim": "#94a3b8",
}


def _font(size: int = 10, weight: str = "normal") -> tuple:
    return ("Segoe UI", size, weight)


def _same_path(a: Path, b: Path) -> bool:
    try:
        return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))
    except OSError:
        return a == b


class FileRenamerApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("File Renamer")
        self.minsize(780, 580)
        self.geometry("920x660")
        self.configure(bg=COLORS["bg"])

        self.folder_var = tk.StringVar()
        self.base_var = tk.StringVar(value="Photo")
        self.start_var = tk.StringVar(value="1")
        self.padding_var = tk.StringVar(value="4")
        self.separator_var = tk.StringVar(value="_")
        self.sort_var = tk.StringVar(value="name")
        self.direction_var = tk.StringVar(value="Ascending")
        self.status_var = tk.StringVar(value="Choose a folder to begin.")

        self._pending_plans: list[RenamePlan] = []
        self._busy = False

        self._setup_style()
        self._build_ui()
        self._bind_preview_updates()

    def _setup_style(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("App.TFrame", background=COLORS["bg"])
        style.configure("Card.TFrame", background=COLORS["surface"])
        style.configure(
            "Title.TLabel",
            background=COLORS["bg"],
            foreground=COLORS["text"],
            font=_font(18, "bold"),
        )
        style.configure(
            "Subtitle.TLabel",
            background=COLORS["bg"],
            foreground=COLORS["muted"],
            font=_font(10),
        )
        style.configure(
            "Card.TLabel",
            background=COLORS["surface"],
            foreground=COLORS["text"],
            font=_font(10),
        )
        style.configure(
            "Muted.TLabel",
            background=COLORS["surface"],
            foreground=COLORS["muted"],
            font=_font(9),
        )
        style.configure(
            "Status.TLabel",
            background=COLORS["bg"],
            foreground=COLORS["muted"],
            font=_font(9),
        )
        style.configure(
            "Card.TEntry",
            fieldbackground=COLORS["surface_muted"],
            foreground=COLORS["text"],
            bordercolor=COLORS["border"],
            lightcolor=COLORS["accent"],
            darkcolor=COLORS["border"],
            insertcolor=COLORS["text"],
            padding=8,
        )
        style.configure(
            "Card.TCombobox",
            fieldbackground=COLORS["surface_muted"],
            foreground=COLORS["text"],
            arrowsize=14,
            padding=6,
        )
        style.map(
            "Card.TCombobox",
            fieldbackground=[("readonly", COLORS["surface_muted"])],
            foreground=[("readonly", COLORS["text"])],
        )
        style.configure(
            "Secondary.TButton",
            font=_font(10),
            padding=(14, 8),
            background=COLORS["surface_muted"],
            foreground=COLORS["text"],
            bordercolor=COLORS["border"],
        )
        style.map("Secondary.TButton", background=[("active", COLORS["border"])])
        style.configure(
            "Accent.TButton",
            font=_font(10, "bold"),
            padding=(16, 9),
            background=COLORS["accent"],
            foreground=COLORS["accent_text"],
            bordercolor=COLORS["accent"],
        )
        style.map(
            "Accent.TButton",
            background=[("active", COLORS["accent_hover"]), ("disabled", "#99b4b0")],
            foreground=[("disabled", "#eef7f6")],
        )
        style.configure(
            "Danger.TButton",
            font=_font(10, "bold"),
            padding=(14, 8),
            background="#c2410c",
            foreground="#ffffff",
            bordercolor="#c2410c",
        )
        style.map("Danger.TButton", background=[("active", "#ea580c")])

    def _card(self, parent: tk.Misc) -> ttk.Frame:
        border = tk.Frame(parent, bg=COLORS["border"], padx=1, pady=1)
        inner = ttk.Frame(border, style="Card.TFrame", padding=16)
        inner.pack(fill=tk.BOTH, expand=True)
        # Attach border so callers can pack the outer frame.
        inner._border = border  # type: ignore[attr-defined]
        return inner

    def _build_ui(self) -> None:
        root = ttk.Frame(self, style="App.TFrame", padding=18)
        root.pack(fill=tk.BOTH, expand=True)
        self._root = root

        header = ttk.Frame(root, style="App.TFrame")
        header.pack(fill=tk.X, pady=(0, 14))
        ttk.Label(header, text="File Renamer", style="Title.TLabel").pack(anchor=tk.W)
        ttk.Label(
            header,
            text="Preview first, then rename thousands of files in one click.",
            style="Subtitle.TLabel",
        ).pack(anchor=tk.W, pady=(2, 0))

        card = self._card(root)
        card._border.pack(fill=tk.X)  # type: ignore[attr-defined]

        ttk.Label(card, text="Folder", style="Card.TLabel").grid(row=0, column=0, sticky=tk.W)
        folder_row = ttk.Frame(card, style="Card.TFrame")
        folder_row.grid(row=0, column=1, sticky=tk.EW, padx=(12, 0))
        card.columnconfigure(1, weight=1)
        ttk.Entry(folder_row, textvariable=self.folder_var, style="Card.TEntry").pack(
            side=tk.LEFT, fill=tk.X, expand=True
        )
        ttk.Button(
            folder_row,
            text="Browse",
            style="Secondary.TButton",
            command=self._browse_folder,
        ).pack(side=tk.LEFT, padx=(8, 0))

        ttk.Label(card, text="Base name", style="Card.TLabel").grid(
            row=1, column=0, sticky=tk.W, pady=(12, 0)
        )
        ttk.Entry(card, textvariable=self.base_var, style="Card.TEntry").grid(
            row=1, column=1, sticky=tk.EW, padx=(12, 0), pady=(12, 0)
        )

        opts = ttk.Frame(card, style="Card.TFrame")
        opts.grid(row=2, column=0, columnspan=2, sticky=tk.EW, pady=(14, 0))

        self._add_field(opts, 0, "Start #", entry_var=self.start_var, width=10)
        self._add_field(opts, 1, "Digits", entry_var=self.padding_var, width=8)
        self._add_field(
            opts, 2, "Separator", combo_var=self.separator_var, values=["_", " ", "-", "(none)"]
        )
        self._add_field(
            opts, 3, "Order by", combo_var=self.sort_var, values=["name", "modified"]
        )
        self._add_field(
            opts,
            4,
            "Direction",
            combo_var=self.direction_var,
            values=["Ascending", "Descending"],
            width=12,
        )

        # In-app banner (avoids silent system dialogs in the .exe)
        self.banner = tk.Frame(root, bg=COLORS["warn_bg"], padx=12, pady=10)
        self.banner_label = tk.Label(
            self.banner,
            text="",
            bg=COLORS["warn_bg"],
            fg=COLORS["warn"],
            font=_font(10),
            justify=tk.LEFT,
            anchor=tk.W,
            wraplength=640,
        )
        self.banner_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.banner_actions = tk.Frame(self.banner, bg=COLORS["warn_bg"])
        self.banner_actions.pack(side=tk.RIGHT, padx=(12, 0))
        self.confirm_btn = ttk.Button(
            self.banner_actions,
            text="Confirm rename",
            style="Danger.TButton",
            command=self._confirm_rename,
        )
        self.dismiss_btn = ttk.Button(
            self.banner_actions,
            text="Cancel",
            style="Secondary.TButton",
            command=self._dismiss_banner,
        )

        actions = ttk.Frame(root, style="App.TFrame")
        actions.pack(fill=tk.X, pady=(14, 8))
        self._actions = actions
        ttk.Button(
            actions,
            text="Refresh preview",
            style="Secondary.TButton",
            command=self._refresh_preview,
        ).pack(side=tk.LEFT)
        self.rename_btn = ttk.Button(
            actions,
            text="Rename files",
            style="Accent.TButton",
            command=self._request_rename,
        )
        self.rename_btn.pack(side=tk.RIGHT)

        preview_outer = self._card(root)
        preview_outer._border.pack(fill=tk.BOTH, expand=True, pady=(4, 8))  # type: ignore[attr-defined]
        preview_outer.configure(padding=12)

        ttk.Label(preview_outer, text="Preview", style="Card.TLabel").pack(anchor=tk.W)
        ttk.Label(preview_outer, text="Old name → new name", style="Muted.TLabel").pack(
            anchor=tk.W, pady=(0, 8)
        )

        text_wrap = tk.Frame(preview_outer, bg=COLORS["preview_bg"])
        text_wrap.pack(fill=tk.BOTH, expand=True)
        self.preview = tk.Text(
            text_wrap,
            wrap=tk.NONE,
            state=tk.DISABLED,
            bg=COLORS["preview_bg"],
            fg=COLORS["preview_fg"],
            insertbackground=COLORS["preview_fg"],
            selectbackground=COLORS["accent"],
            selectforeground=COLORS["accent_text"],
            font=("Consolas", 10),
            relief=tk.FLAT,
            padx=12,
            pady=12,
            highlightthickness=0,
            borderwidth=0,
        )
        scroll_y = ttk.Scrollbar(text_wrap, orient=tk.VERTICAL, command=self.preview.yview)
        self.preview.configure(yscrollcommand=scroll_y.set)
        self.preview.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)

        ttk.Label(root, textvariable=self.status_var, style="Status.TLabel").pack(anchor=tk.W)

    def _add_field(
        self,
        parent: ttk.Frame,
        column: int,
        label: str,
        *,
        entry_var: tk.StringVar | None = None,
        combo_var: tk.StringVar | None = None,
        values: list[str] | None = None,
        width: int = 10,
    ) -> None:
        padx = (0, 10) if column == 0 else (6, 10)
        ttk.Label(parent, text=label, style="Muted.TLabel").grid(
            row=0, column=column, sticky=tk.W, padx=padx
        )
        if entry_var is not None:
            ttk.Entry(parent, textvariable=entry_var, style="Card.TEntry", width=width).grid(
                row=1, column=column, sticky=tk.EW, padx=padx, pady=(4, 0)
            )
        else:
            ttk.Combobox(
                parent,
                textvariable=combo_var,
                values=values or [],
                state="readonly",
                style="Card.TCombobox",
                width=width,
            ).grid(row=1, column=column, sticky=tk.EW, padx=padx, pady=(4, 0))
        parent.columnconfigure(column, weight=1)

    def _bind_preview_updates(self) -> None:
        for var in (
            self.folder_var,
            self.base_var,
            self.start_var,
            self.padding_var,
            self.separator_var,
            self.sort_var,
            self.direction_var,
        ):
            var.trace_add("write", lambda *_: self._on_options_changed())

    def _on_options_changed(self) -> None:
        if self._pending_plans:
            self._pending_plans = []
            self._hide_banner()
        self._refresh_preview()

    def _pack_banner(self) -> None:
        if not self.banner.winfo_ismapped():
            self.banner.pack(fill=tk.X, pady=(12, 0), before=self._actions)

    def _hide_banner(self) -> None:
        self.confirm_btn.pack_forget()
        self.dismiss_btn.pack_forget()
        if self.banner.winfo_ismapped():
            self.banner.pack_forget()

    def _show_confirm_banner(self, message: str) -> None:
        bg, fg = COLORS["warn_bg"], COLORS["warn"]
        self.banner.configure(bg=bg)
        self.banner_actions.configure(bg=bg)
        self.banner_label.configure(text=message, bg=bg, fg=fg)
        self.confirm_btn.pack(side=tk.LEFT, padx=(0, 8))
        self.dismiss_btn.configure(text="Cancel")
        self.dismiss_btn.pack(side=tk.LEFT)
        self._pack_banner()

    def _show_message_banner(self, message: str, ok: bool) -> None:
        bg = COLORS["ok_bg"] if ok else COLORS["warn_bg"]
        fg = COLORS["ok"] if ok else COLORS["warn"]
        self.banner.configure(bg=bg)
        self.banner_actions.configure(bg=bg)
        self.banner_label.configure(text=message, bg=bg, fg=fg)
        self.confirm_btn.pack_forget()
        self.dismiss_btn.configure(text="Dismiss")
        self.dismiss_btn.pack(side=tk.LEFT)
        self._pack_banner()

    def _dismiss_banner(self) -> None:
        had_pending = bool(self._pending_plans)
        self._pending_plans = []
        self._hide_banner()
        if had_pending:
            self.status_var.set("Rename cancelled.")
        self._refresh_preview()

    def _browse_folder(self) -> None:
        try:
            path = pick_folder(self, self.folder_var.get())
        except Exception as exc:  # noqa: BLE001
            self.status_var.set(f"Browse failed: {exc}")
            self._show_message_banner(f"Could not open the folder picker: {exc}", ok=False)
            return
        if path:
            self.folder_var.set(path)
            self._refresh_preview()

    def _rename_options(self) -> RenameOptions:
        # Named to avoid clashing with tkinter.Misc._options used by configure().
        sep = self.separator_var.get()
        separator = "" if sep == "(none)" else sep
        try:
            start_number = int(self.start_var.get().strip())
            padding = int(self.padding_var.get().strip())
        except ValueError as exc:
            raise ValueError("Start # and Digits must be whole numbers.") from exc
        return RenameOptions(
            base_name=self.base_var.get(),
            start_number=start_number,
            padding=padding,
            separator=separator,
            sort_by=self.sort_var.get(),
            descending=self.direction_var.get() == "Descending",
        )

    def _refresh_preview(self) -> None:
        folder_text = self.folder_var.get().strip()
        if not folder_text:
            self._set_preview([], placeholder=True)
            self.status_var.set("Choose a folder to begin.")
            return

        folder = Path(folder_text)
        try:
            plans = plan_renames(folder, self._rename_options())
        except (OSError, ValueError) as exc:
            self._set_preview([f"Error: {exc}"])
            self.status_var.set("Fix the issue above, then try again.")
            return

        self._set_preview(preview_lines(plans, limit=500))
        count = len(plans)
        unchanged = sum(1 for p in plans if _same_path(p.source, p.target))
        self.status_var.set(f"{count} file(s) ready — {count - unchanged} will be renamed.")

    def _set_preview(self, lines: list[str], placeholder: bool = False) -> None:
        self.preview.configure(state=tk.NORMAL)
        self.preview.delete("1.0", tk.END)
        if not lines:
            self.preview.insert(tk.END, "Nothing to preview yet.")
            self.preview.configure(fg=COLORS["preview_dim"])
        else:
            self.preview.insert(tk.END, "\n".join(lines))
            self.preview.configure(
                fg=COLORS["preview_dim"] if placeholder else COLORS["preview_fg"]
            )
        self.preview.configure(state=tk.DISABLED)

    def _request_rename(self) -> None:
        if self._busy:
            return

        folder_text = self.folder_var.get().strip()
        if not folder_text:
            self.status_var.set("Select a folder first.")
            self._show_message_banner("Select a folder first.", ok=False)
            return

        try:
            plans = plan_renames(Path(folder_text), self._rename_options())
        except (OSError, ValueError) as exc:
            self.status_var.set(str(exc))
            self._show_message_banner(str(exc), ok=False)
            return

        to_apply = [p for p in plans if not _same_path(p.source, p.target)]
        if not to_apply:
            self.status_var.set("Nothing to rename.")
            self._show_message_banner("All files already match the target names.", ok=True)
            return

        self._pending_plans = to_apply
        self.status_var.set("Confirm the rename to continue.")
        self._show_confirm_banner(
            f"Rename {len(to_apply)} file(s) in this folder? This cannot be undone automatically."
        )

    def _confirm_rename(self) -> None:
        if self._busy or not self._pending_plans:
            return

        plans = list(self._pending_plans)
        self._busy = True
        self.rename_btn.configure(state=tk.DISABLED)
        self.confirm_btn.configure(state=tk.DISABLED)
        self.status_var.set(f"Renaming {len(plans)} file(s)…")
        self.update_idletasks()

        try:
            count = apply_renames(plans)
        except OSError as exc:
            self._finish_busy()
            self.status_var.set("Rename failed.")
            self._show_message_banner(str(exc), ok=False)
            self._refresh_preview()
            return
        except Exception as exc:  # noqa: BLE001
            self._finish_busy()
            self.status_var.set("Rename failed.")
            self._show_message_banner(f"Unexpected error: {exc}", ok=False)
            self._refresh_preview()
            return

        self._finish_busy()
        self._pending_plans = []
        self.status_var.set(f"Renamed {count} file(s).")
        self._show_message_banner(f"Done — renamed {count} file(s).", ok=True)
        self._refresh_preview()

    def _finish_busy(self) -> None:
        self._busy = False
        self.rename_btn.configure(state=tk.NORMAL)
        self.confirm_btn.configure(state=tk.NORMAL)


def main() -> None:
    app = FileRenamerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
