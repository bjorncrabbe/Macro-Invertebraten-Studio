"""Register bundled Qt DLL folders before importing PySide6."""

import os
import sys
import ctypes


if sys.platform == "win32" and getattr(sys, "frozen", False):
    _dll_directory_handles = []
    for _relative_dir in ("PySide6", "shiboken6"):
        _dll_dir = os.path.join(sys._MEIPASS, _relative_dir)
        if os.path.isdir(_dll_dir):
            _dll_directory_handles.append(os.add_dll_directory(_dll_dir))

    # Qt6Core imports ICU by the generic name ``icuuc.dll``. A colleague may
    # have another application's ICU earlier on PATH, with incompatible
    # version-suffixed exports. Load Windows 11's system ICU by absolute path
    # before Qt is imported so the generic import resolves to this known-good
    # implementation.
    _windows_icu = os.path.join(
        os.environ.get("SystemRoot", r"C:\Windows"), "System32", "icuuc.dll"
    )
    if os.path.isfile(_windows_icu):
        _windows_icu_handle = ctypes.WinDLL(_windows_icu)
