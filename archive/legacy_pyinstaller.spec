# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_all, collect_submodules


# ============================================================
# TensorFlow / tf_keras
# ============================================================

tf_keras_datas, tf_keras_binaries, tf_keras_hiddenimports = (
    collect_all("tf_keras")
)


# ============================================================
# Applicatiepackages
# ============================================================

backend_hiddenimports = collect_submodules("backend")
controllers_hiddenimports = collect_submodules("controllers")
gui_hiddenimports = collect_submodules("gui")


# ============================================================
# Analyse
# ============================================================

a = Analysis(
    ["Main.py"],

    pathex=[],

    binaries=[
        *tf_keras_binaries,
    ],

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
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)


# ============================================================
# PYZ
# ============================================================

pyz = PYZ(
    a.pure
)


# ============================================================
# EXE
# ============================================================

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
    console=True,
)


# ============================================================
# COLLECT
# ============================================================

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="MacroInvertebratenStudio",
)