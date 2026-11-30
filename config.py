"""
Macro-Invertebraten Studio v4.0
Configuratiebestand
"""

import os
import sys


# ============================================================
# MAPPEN
# ============================================================

# Map van het Python-project wanneer de applicatie normaal draait.
PROJECT_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

# Bij een PyInstaller-build:
# - sys.executable = de echte EXE
# - _MEIPASS = de interne PyInstaller-map
if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(sys.executable)
    RESOURCE_DIR = getattr(
        sys,
        "_MEIPASS",
        APP_DIR
    )
else:
    APP_DIR = PROJECT_DIR
    RESOURCE_DIR = PROJECT_DIR


# ============================================================
# CAMERA
# ============================================================

# Camera wordt niet langer hier vast ingesteld.
# De gekozen camera wordt per computer opgeslagen in
# Data/settings.json.

CAMERA_WIDTH = 1280
CAMERA_HEIGHT = 720
CAMERA_FPS = 30

if sys.platform == "win32":
    SETTINGS_FOLDER = os.path.join(
        os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
        "MacroInvertebratenStudio"
    )
else:
    SETTINGS_FOLDER = os.path.join(
        os.path.expanduser("~"),
        ".macroinvertebratenstudio"
    )

SETTINGS_FILE = os.path.join(
    SETTINGS_FOLDER,
    "settings.json"
)


# ============================================================
# AI
# ============================================================

# Deze bestanden worden door PyInstaller meegeleverd.
MODEL_PATH = os.path.join(
    RESOURCE_DIR,
    "keras_model.h5"
)

LABELS_PATH = os.path.join(
    RESOURCE_DIR,
    "labels.txt"
)

AI_INPUT_SIZE = 224
AI_SCAN_INTERVAL = 6
AI_MIN_CONFIDENCE = 0.90
# Change this label whenever a new trained model is released.
AI_MODEL_VERSION = "baseline-1"


# ============================================================
# DATA
# ============================================================

# Bij de EXE staat Data naast de executable.
# Bij normaal Python-gebruik staat Data naast het project.
DATA_FOLDER = os.path.join(
    APP_DIR,
    "Data"
)


# ============================================================
# DETERMINATIESLEUTELS
# ============================================================

KEY_PATH = os.path.join(
    DATA_FOLDER,
    "key.csv"
)

DETERMINATION_PATH = os.path.join(
    DATA_FOLDER,
    "Determination"
)


# ============================================================
# OPSLAG
# ============================================================

SCREENSHOT_FOLDER = os.path.join(
    DATA_FOLDER,
    "screenshots"
)

LOG_FOLDER = os.path.join(
    DATA_FOLDER,
    "logs"
)

CSV_FILE = os.path.join(
    DATA_FOLDER,
    "waarnemingen.csv"
)

OBSERVATIONS_XLSX = os.path.join(
    DATA_FOLDER,
    "waarnemingen_overzicht.xlsx"
)

OPERATORS_FILE = os.path.join(
    DATA_FOLDER,
    "operators.json"
)
