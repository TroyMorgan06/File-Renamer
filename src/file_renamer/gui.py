from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from file_renamer.renamer import RenameOptions, apply_renames, plan_renames, preview_lines


def _pick_folder(parent: tk.Tk, initial: str = "") -> str:
    """Open a folder picker that works from source and from the frozen .exe."""
    start = initial.strip() or None

    # Windowed PyInstaller builds often hide dialogs behind the app unless we
    # force focus / topmost around the native dialog call.
    parent.lift()
    parent.focus_force()
    parent.update_idletasks()
    try:
        parent.attributes("-topmost", True)
    except tk.TclError:
        pass

    try:
        if sys.platform == "win32":
            try:
                return _pick_folder_windows(parent, start)
            except Exception:
                # Fall back to tkinter if the shell dialog is unavailable.
                pass

        path = filedialog.askdirectory(
            parent=parent,
            title="Select folder containing files",
            mustexist=True,
            initialdir=start,
        )
        return path or ""
    finally:
        try:
            parent.attributes("-topmost", False)
        except tk.TclError:
            pass
        parent.lift()


def _pick_folder_windows(parent: tk.Tk, initial: str | None) -> str:
    """Windows shell folder dialog via ctypes (reliable in frozen apps)."""
    import ctypes
    from ctypes import wintypes

    ole32 = ctypes.windll.ole32
    shell32 = ctypes.windll.shell32
    user32 = ctypes.windll.user32

    BFFM_INITIALIZED = 1
    BFFM_SETSELECTIONW = 0x0467  # WM_USER + 103
    BIF_RETURNONLYFSDIRS = 0x00000001
    BIF_NEWDIALOGSTYLE = 0x00000040
    BIF_EDITBOX = 0x00000010
    MAX_PATH = 260

    BFFCALLBACK = ctypes.WINFUNCTYPE(
        ctypes.c_int, wintypes.HWND, ctypes.c_uint, wintypes.LPARAM, wintypes.LPARAM
    )

    class BROWSEINFOW(ctypes.Structure):
        _fields_ = [
            ("hwndOwner", wintypes.HWND),
            ("pidlRoot", ctypes.c_void_p),
            ("pszDisplayName", wintypes.LPWSTR),
            ("lpszTitle", wintypes.LPCWSTR),
            ("ulFlags", wintypes.UINT),
            ("lpfn", BFFCALLBACK),
            ("lParam", wintypes.LPARAM),
            ("iImage", ctypes.c_int),
        ]

    shell32.SHBrowseForFolderW.argtypes = [ctypes.POINTER(BROWSEINFOW)]
    shell32.SHBrowseForFolderW.restype = ctypes.c_void_p
    shell32.SHGetPathFromIDListW.argtypes = [ctypes.c_void_p, wintypes.LPWSTR]
    shell32.SHGetPathFromIDListW.restype = wintypes.BOOL
    ole32.CoTaskMemFree.argtypes = [ctypes.c_void_p]

    start_path = initial or ""

    @BFFCALLBACK
    def _browse_callback(hwnd, msg, _lp, _data):
        if msg == BFFM_INITIALIZED and start_path:
            # lParam is a pointer to a UTF-16 path when wParam is TRUE.
            user32.SendMessageW(hwnd, BFFM_SETSELECTIONW, 1, start_path)
        return 0

    display_name = ctypes.create_unicode_buffer(MAX_PATH)
    bi = BROWSEINFOW()
    try:
        bi.hwndOwner = parent.winfo_id()
    except tk.TclError:
        bi.hwndOwner = user32.GetForegroundWindow()
    bi.pszDisplayName = ctypes.cast(display_name, wintypes.LPWSTR)
    bi.lpszTitle = "Select folder containing files"
    bi.ulFlags = BIF_RETURNONLYFSDIRS | BIF_NEWDIALOGSTYLE | BIF_EDITBOX
    bi.lpfn = _browse_callback

    ole32.CoInitialize(None)
    pidl = None
    try:
        pidl = shell32.SHBrowseForFolderW(ctypes.byref(bi))
        if not pidl:
            return ""
        path_buf = ctypes.create_unicode_buffer(MAX_PATH)
        if not shell32.SHGetPathFromIDListW(pidl, path_buf):
            return ""
        return path_buf.value
    finally:
        if pidl:
            ole32.CoTaskMemFree(pidl)
        ole32.CoUninitialize()


class FileRenamerApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("File Renamer")
        self.minsize(640, 480)
        self.geometry("780x520")

        self.folder_var = tk.StringVar()
        self.base_var = tk.StringVar(value="Photo")
        self.start_var = tk.IntVar(value=1)
        self.padding_var = tk.IntVar(value=4)
        self.separator_var = tk.StringVar(value="_")
        self.sort_var = tk.StringVar(value="name")
        self.direction_var = tk.StringVar(value="Ascending")

        self._build_ui()
        self._bind_preview_updates()

    def _build_ui(self) -> None:
        pad = {"padx": 10, "pady": 6}
        form = ttk.Frame(self)
        form.pack(fill=tk.X, **pad)

        ttk.Label(form, text="Folder").grid(row=0, column=0, sticky=tk.W)
        folder_row = ttk.Frame(form)
        folder_row.grid(row=0, column=1, sticky=tk.EW, padx=(8, 0))
        form.columnconfigure(1, weight=1)
        ttk.Entry(folder_row, textvariable=self.folder_var).pack(
            side=tk.LEFT, fill=tk.X, expand=True
        )
        ttk.Button(folder_row, text="Browse…", command=self._browse_folder).pack(
            side=tk.LEFT, padx=(8, 0)
        )

        ttk.Label(form, text="Base name").grid(row=1, column=0, sticky=tk.W, pady=(8, 0))
        ttk.Entry(form, textvariable=self.base_var).grid(
            row=1, column=1, sticky=tk.EW, padx=(8, 0), pady=(8, 0)
        )

        opts = ttk.Frame(form)
        opts.grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=(8, 0))

        ttk.Label(opts, text="Start #").grid(row=0, column=0, sticky=tk.W)
        ttk.Spinbox(opts, from_=0, to=999_999, textvariable=self.start_var, width=8).grid(
            row=0, column=1, padx=(6, 16)
        )

        ttk.Label(opts, text="Digits").grid(row=0, column=2, sticky=tk.W)
        ttk.Spinbox(opts, from_=1, to=10, textvariable=self.padding_var, width=5).grid(
            row=0, column=3, padx=(6, 16)
        )

        ttk.Label(opts, text="Separator").grid(row=0, column=4, sticky=tk.W)
        ttk.Combobox(
            opts,
            textvariable=self.separator_var,
            values=["_", " ", "-", "(none)"],
            width=10,
            state="readonly",
        ).grid(row=0, column=5, padx=(6, 16))

        ttk.Label(opts, text="Order by").grid(row=0, column=6, sticky=tk.W)
        ttk.Combobox(
            opts,
            textvariable=self.sort_var,
            values=["name", "modified"],
            width=10,
            state="readonly",
        ).grid(row=0, column=7, padx=(6, 8))

        ttk.Label(opts, text="Direction").grid(row=0, column=8, sticky=tk.W)
        ttk.Combobox(
            opts,
            textvariable=self.direction_var,
            values=["Ascending", "Descending"],
            width=12,
            state="readonly",
        ).grid(row=0, column=9, padx=(6, 0))

        actions = ttk.Frame(self)
        actions.pack(fill=tk.X, **pad)
        ttk.Button(actions, text="Refresh preview", command=self._refresh_preview).pack(
            side=tk.LEFT
        )
        ttk.Button(actions, text="Rename files", command=self._rename).pack(
            side=tk.RIGHT
        )

        preview_frame = ttk.LabelFrame(self, text="Preview")
        preview_frame.pack(fill=tk.BOTH, expand=True, **pad)

        self.preview = tk.Text(preview_frame, wrap=tk.NONE, state=tk.DISABLED)
        scroll_y = ttk.Scrollbar(preview_frame, orient=tk.VERTICAL, command=self.preview.yview)
        scroll_x = ttk.Scrollbar(preview_frame, orient=tk.HORIZONTAL, command=self.preview.xview)
        self.preview.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        self.preview.grid(row=0, column=0, sticky=tk.NSEW)
        scroll_y.grid(row=0, column=1, sticky=tk.NS)
        scroll_x.grid(row=1, column=0, sticky=tk.EW)
        preview_frame.rowconfigure(0, weight=1)
        preview_frame.columnconfigure(0, weight=1)

        self.status_var = tk.StringVar(value="Choose a folder to begin.")
        ttk.Label(self, textvariable=self.status_var).pack(anchor=tk.W, **pad)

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
            var.trace_add("write", lambda *_: self._refresh_preview())

    def _browse_folder(self) -> None:
        try:
            path = _pick_folder(self, self.folder_var.get())
        except Exception as exc:  # noqa: BLE001 - surface picker failures in the UI
            messagebox.showerror("Browse failed", f"Could not open the folder picker:\n{exc}")
            return
        if path:
            self.folder_var.set(path)
            self._refresh_preview()

    def _options(self) -> RenameOptions:
        sep = self.separator_var.get()
        separator = "" if sep == "(none)" else sep
        return RenameOptions(
            base_name=self.base_var.get(),
            start_number=int(self.start_var.get()),
            padding=int(self.padding_var.get()),
            separator=separator,
            sort_by=self.sort_var.get(),
            descending=self.direction_var.get() == "Descending",
        )

    def _refresh_preview(self) -> None:
        folder_text = self.folder_var.get().strip()
        if not folder_text:
            self._set_preview([])
            self.status_var.set("Choose a folder to begin.")
            return

        folder = Path(folder_text)
        try:
            plans = plan_renames(folder, self._options())
        except (OSError, ValueError) as exc:
            self._set_preview([f"Error: {exc}"])
            self.status_var.set("Fix the issue above, then refresh.")
            return

        lines = preview_lines(plans, limit=500)
        self._set_preview(lines)
        count = len(plans)
        unchanged = sum(1 for p in plans if p.source.name == p.target.name)
        self.status_var.set(
            f"{count} file(s) in folder — {count - unchanged} will be renamed."
        )

    def _set_preview(self, lines: list[str]) -> None:
        self.preview.configure(state=tk.NORMAL)
        self.preview.delete("1.0", tk.END)
        if lines:
            self.preview.insert(tk.END, "\n".join(lines))
        self.preview.configure(state=tk.DISABLED)

    def _rename(self) -> None:
        folder_text = self.folder_var.get().strip()
        if not folder_text:
            messagebox.showwarning("Missing folder", "Select a folder first.")
            return

        folder = Path(folder_text)
        try:
            plans = plan_renames(folder, self._options())
        except (OSError, ValueError) as exc:
            messagebox.showerror("Cannot rename", str(exc))
            return

        to_apply = [p for p in plans if p.source != p.target]
        if not to_apply:
            messagebox.showinfo("Nothing to do", "All files already match the target names.")
            return

        if not messagebox.askyesno(
            "Confirm rename",
            f"Rename {len(to_apply)} file(s) in:\n{folder}\n\nThis cannot be undone automatically.",
        ):
            return

        try:
            apply_renames(to_apply)
        except OSError as exc:
            messagebox.showerror("Rename failed", str(exc))
            self._refresh_preview()
            return

        messagebox.showinfo("Done", f"Renamed {len(to_apply)} file(s).")
        self._refresh_preview()


def main() -> None:
    app = FileRenamerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
