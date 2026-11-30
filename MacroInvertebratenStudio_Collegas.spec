# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_all, collect_submodules
import os
import PySide6


tf_keras_datas, tf_keras_binaries, tf_keras_hiddenimports = collect_all("tf_keras")
pyside_runtime_dir = os.path.dirname(PySide6.__file__)

# PyInstaller also collects the Python runtime's older VC runtime in the
# _internal root. Put the matching Qt VC runtime copies there so Windows loads
# one consistent runtime before importing the PySide6 extension modules.
qt_runtime_binaries = [
    (os.path.join(pyside_runtime_dir, name), ".")
    for name in (
        "VCRUNTIME140.dll",
        "VCRUNTIME140_1.dll",
        "MSVCP140.dll",
        "MSVCP140_1.dll",
        "MSVCP140_2.dll",
    )
    if os.path.isfile(os.path.join(pyside_runtime_dir, name))
]

backend_hiddenimports = collect_submodules("backend")
controllers_hiddenimports = collect_submodules("controllers")
gui_hiddenimports = collect_submodules("gui")

a = Analysis(
    ["Main.py"],
    pathex=[],
    binaries=[*qt_runtime_binaries, *tf_keras_binaries],
    # Determination keys and operator data are deliberately kept outside the
    # executable, in the adjacent Data folder, so colleagues can update them.
    datas=[
        ("keras_model.h5", "."),
        ("labels.txt", "."),
        *tf_keras_datas,
    ],
    hiddenimports=[
        *tf_keras_hiddenimports,
        *backend_hiddenimports,
        *controllers_hiddenimports,
        *gui_hiddenimports,
    ],
    hookspath=[],
    hooksconfig={},
    # Make the bundled Qt and Shiboken DLL directories explicit for Windows.
    runtime_hooks=["runtime_hooks/qt_dll_paths.py"],
    excludes=[],
    noarchive=False,
)

# The build environment can expose unrelated ICU DLLs (for example from
# Poppler) on PATH. They may be collected as icuuc.dll/icudt78.dll, but their
# exports do not match the ICU API expected by this PySide6/Qt build. Windows
# 11 provides the compatible ICU implementation, so keep these stray copies
# out of the colleague package.
a.binaries = [
    entry for entry in a.binaries
    if entry[0].lower() not in {"icuuc.dll", "icudt78.dll"}
]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="MacroInvertebratenStudio",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="MacroInvertebratenStudio",
)
