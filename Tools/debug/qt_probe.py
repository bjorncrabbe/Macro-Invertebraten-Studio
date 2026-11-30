import ctypes
import os
import sys
import traceback


def loaded_module_path(name):
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetModuleHandleW.argtypes = [ctypes.c_wchar_p]
    kernel32.GetModuleHandleW.restype = ctypes.c_void_p
    kernel32.GetModuleFileNameW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint]
    kernel32.GetModuleFileNameW.restype = ctypes.c_uint
    handle = kernel32.GetModuleHandleW(name)
    if not handle:
        return "not loaded"
    buffer = ctypes.create_unicode_buffer(32768)
    kernel32.GetModuleFileNameW(handle, buffer, len(buffer))
    return buffer.value


print("Executable:", sys.executable, flush=True)
print("MEIPASS:", getattr(sys, "_MEIPASS", "not frozen"), flush=True)
print("PATH:", os.environ.get("PATH", ""), flush=True)

try:
    internal = getattr(sys, "_MEIPASS", os.path.dirname(__file__))
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.LoadLibraryW.argtypes = [ctypes.c_wchar_p]
    kernel32.LoadLibraryW.restype = ctypes.c_void_p
    icu_names = sorted(
        name for name in os.listdir(internal)
        if name.lower().startswith(("icudt", "icuuc", "icuin"))
        and name.lower().endswith(".dll")
    )
    for name in icu_names:
        path = os.path.join(internal, name)
        handle = kernel32.LoadLibraryW(path)
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        print("Preloaded bundled ICU:", path, flush=True)

    for relative in (
        "PySide6/pyside6.abi3.dll",
        "PySide6/Qt6Core.dll",
    ):
        path = os.path.join(internal, *relative.split("/"))
        handle = kernel32.LoadLibraryW(path)
        if handle:
            print("WinAPI loaded:", path, flush=True)
        else:
            print(
                "WinAPI load failed:", path,
                "error=", ctypes.get_last_error(),
                flush=True,
            )

    import PySide6
    print("PySide6:", PySide6.__file__, PySide6.__version__, flush=True)
    internal = getattr(sys, "_MEIPASS", os.path.dirname(PySide6.__file__))
    for relative in (
        "shiboken6/shiboken6.abi3.dll",
        "PySide6/pyside6.abi3.dll",
        "PySide6/Qt6Core.dll",
    ):
        path = os.path.join(internal, relative)
        try:
            ctypes.WinDLL(path)
            print("Loaded directly:", path, flush=True)
        except OSError as error:
            print("Direct load failed:", path, repr(error), flush=True)
    from PySide6 import QtCore
    print("QtCore:", QtCore.__file__, flush=True)
    from PySide6 import QtGui
    print("QtGui:", QtGui.__file__, flush=True)
    print("Qt6Core loaded from:", loaded_module_path("Qt6Core.dll"), flush=True)
    print("Qt6Gui loaded from:", loaded_module_path("Qt6Gui.dll"), flush=True)
except Exception:
    traceback.print_exc()
    for dll in (
        "Qt6Core.dll",
        "Qt6Gui.dll",
        "pyside6.abi3.dll",
        "shiboken6.abi3.dll",
        "python3.dll",
        "python311.dll",
        "icuuc.dll",
        "icudt78.dll",
        "VCRUNTIME140.dll",
        "MSVCP140.dll",
    ):
        try:
            print(f"{dll} loaded from:", loaded_module_path(dll), flush=True)
        except Exception as error:
            print(f"{dll} lookup failed: {error}", flush=True)
    raise
