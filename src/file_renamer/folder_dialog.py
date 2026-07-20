"""Modern Windows folder picker (IFileOpenDialog) with tkinter fallback."""

from __future__ import annotations

import sys
import tkinter as tk
from ctypes import (
    HRESULT,
    POINTER,
    Structure,
    byref,
    c_ubyte,
    c_uint32,
    c_ushort,
    c_void_p,
    cast,
    windll,
)
from ctypes import WINFUNCTYPE
from ctypes.wintypes import DWORD, HWND, LPCWSTR, LPWSTR
from tkinter import filedialog


class GUID(Structure):
    _fields_ = [
        ("Data1", DWORD),
        ("Data2", c_ushort),
        ("Data3", c_ushort),
        ("Data4", c_ubyte * 8),
    ]

    def __init__(self, guid: str) -> None:
        super().__init__()
        result = windll.ole32.CLSIDFromString(LPCWSTR(guid), byref(self))
        if result:
            raise OSError(f"Invalid GUID: {guid}")


CLSID_FileOpenDialog = "{DC1C5A9C-E88A-4dde-A5A1-60F82A20AEF7}"
IID_IFileOpenDialog = "{D57C7288-D4AD-4768-BE02-9D969532D960}"
IID_IShellItem = "{43826D1E-E718-42EE-BC55-A1E261C37BFE}"

FOS_PICKFOLDERS = 0x00000020
FOS_FORCEFILESYSTEM = 0x00000040
SIGDN_FILESYSPATH = 0x80058000
CLSCTX_INPROC_SERVER = 0x1


def _com_fn(obj: c_void_p, index: int, *argtypes, restype=HRESULT):
    """Bind a COM vtable method."""
    vtable = cast(cast(obj, POINTER(c_void_p))[0], POINTER(c_void_p))
    func = WINFUNCTYPE(restype, c_void_p, *argtypes)(vtable[index])

    def caller(*args):
        return func(obj, *args)

    return caller


def pick_folder_windows(
    hwnd_owner: int = 0,
    title: str = "Select folder",
    initial: str | None = None,
) -> str:
    """Open the modern Windows folder dialog. Returns '' if cancelled."""
    ole32 = windll.ole32
    shell32 = windll.shell32

    ole32.CoInitialize(None)
    dialog = c_void_p()
    try:
        hr = ole32.CoCreateInstance(
            byref(GUID(CLSID_FileOpenDialog)),
            None,
            CLSCTX_INPROC_SERVER,
            byref(GUID(IID_IFileOpenDialog)),
            byref(dialog),
        )
        if hr != 0 or not dialog:
            raise OSError(f"CoCreateInstance failed: 0x{hr & 0xFFFFFFFF:08X}")

        set_options = _com_fn(dialog, 9, c_uint32)
        get_options = _com_fn(dialog, 10, POINTER(c_uint32))
        set_title = _com_fn(dialog, 17, LPCWSTR)
        show = _com_fn(dialog, 3, HWND)
        get_result = _com_fn(dialog, 20, POINTER(c_void_p))
        release = _com_fn(dialog, 2, restype=c_uint32)

        options = c_uint32()
        get_options(byref(options))
        set_options(options.value | FOS_PICKFOLDERS | FOS_FORCEFILESYSTEM)
        set_title(title)

        if initial:
            item = c_void_p()
            hr = shell32.SHCreateItemFromParsingName(
                LPCWSTR(initial),
                None,
                byref(GUID(IID_IShellItem)),
                byref(item),
            )
            if hr == 0 and item:
                set_folder = _com_fn(dialog, 12, c_void_p)
                set_folder(item)
                _com_fn(item, 2, restype=c_uint32)()

        hr = show(HWND(hwnd_owner or 0))
        if hr != 0:
            release()
            return ""

        result_item = c_void_p()
        get_result(byref(result_item))
        if not result_item:
            release()
            return ""

        get_display_name = _com_fn(result_item, 5, c_uint32, POINTER(LPWSTR))
        path_ptr = LPWSTR()
        get_display_name(SIGDN_FILESYSPATH, byref(path_ptr))
        path = path_ptr.value or ""
        if path_ptr:
            ole32.CoTaskMemFree(path_ptr)

        _com_fn(result_item, 2, restype=c_uint32)()
        release()
        return path
    finally:
        ole32.CoUninitialize()


def pick_folder(
    parent: tk.Misc,
    initial: str = "",
    title: str = "Select folder containing files",
) -> str:
    """Pick a folder using the best dialog available on this platform."""
    start = initial.strip() or None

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
                hwnd = int(parent.winfo_id())
            except (tk.TclError, TypeError, ValueError):
                hwnd = 0
            try:
                return pick_folder_windows(hwnd_owner=hwnd, title=title, initial=start)
            except Exception:
                pass

        path = filedialog.askdirectory(
            parent=parent,
            title=title,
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
