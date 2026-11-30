"""
camera.py

Beheer van de camera.
De gekozen camera wordt lokaal per computer opgeslagen
in settings.json.
"""

from __future__ import annotations

import json
import os
import time

import cv2

from config import (
    CAMERA_WIDTH,
    CAMERA_HEIGHT,
    CAMERA_FPS,
    SETTINGS_FILE,
)


class Camera:

    def __init__(self):

        self.cap = None
        self.index = None
        self.available_cameras = []

        self.load_settings()

    # ==================================================
    # Instellingen
    # ==================================================

    def load_settings(self):

        self.settings = {}

        if not os.path.exists(SETTINGS_FILE):
            return

        try:

            with open(
                SETTINGS_FILE,
                "r",
                encoding="utf8"
            ) as file:

                self.settings = json.load(file)

        except (
            json.JSONDecodeError,
            OSError
        ):

            self.settings = {}

    def save_settings(self):

        folder = os.path.dirname(
            SETTINGS_FILE
        )

        os.makedirs(
            folder,
            exist_ok=True
        )

        with open(
            SETTINGS_FILE,
            "w",
            encoding="utf8"
        ) as file:

            json.dump(
                self.settings,
                file,
                indent=4
            )

    # ==================================================
    # Camera openen
    # ==================================================

    def _open_camera(self, index):
        # Some Windows cameras open under DirectShow but do not deliver the
        # first frame there. Try each backend completely before giving up.
        backends = (
            cv2.CAP_DSHOW,
            cv2.CAP_MSMF,
            cv2.CAP_ANY,
        )

        for backend in backends:
            cap = cv2.VideoCapture(index, backend)

            if not cap.isOpened():
                cap.release()
                continue

            # USB microscope cameras can need a short warm-up before the first
            # frame is ready. A single failed read should not hide the device.
            for attempt in range(5):
                ok, frame = cap.read()
                if ok and frame is not None:
                    cap.set(
                        cv2.CAP_PROP_FOURCC,
                        cv2.VideoWriter_fourcc(*"MJPG")
                    )
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
                    cap.set(cv2.CAP_PROP_FPS, CAMERA_FPS)
                    return cap

                if attempt < 4:
                    time.sleep(0.1)

            cap.release()

        return None

    # ==================================================
    # Camera's detecteren
    # ==================================================

    def detect_cameras(self):

        self.available_cameras = []

        for index in range(10):

            cap = self._open_camera(index)

            if cap is None:
                continue

            self.available_cameras.append(index)

            cap.release()

        return self.available_cameras

    # ==================================================
    # Camera verbinden
    # ==================================================

    def connect(self, index=None):

        self.disconnect()

        # Handmatig opgegeven camera
        if index is not None:

            cap = self._open_camera(index)

            if cap is None:
                return False

            self.cap = cap
            self.index = index

            self.settings["camera_index"] = index

            self.save_settings()

            print(
                f"Camera geopend op poort {index}"
            )

            return True

        # Eerder gekozen camera proberen
        saved_index = self.settings.get(
            "camera_index"
        )

        if saved_index is not None:

            cap = self._open_camera(
                saved_index
            )

            if cap is not None:

                self.cap = cap
                self.index = saved_index

                print(
                    "Opgeslagen camera geopend "
                    f"op poort {saved_index}"
                )

                return True

            print(
                "Opgeslagen camera niet gevonden."
            )

        # Geen werkende opgeslagen camera
        self.detect_cameras()

        return False

    # ==================================================
    # Camera selecteren
    # ==================================================

    def select_camera(self, index):

        cap = self._open_camera(index)

        if cap is None:
            return False

        self.disconnect()

        self.cap = cap
        self.index = index

        self.settings["camera_index"] = index

        self.save_settings()

        print(
            f"Camera geselecteerd: {index}"
        )

        return True

    # ==================================================
    # Camera testen
    # ==================================================

    def test_camera(self, index):

        cap = self._open_camera(index)

        if cap is None:
            return False

        cap.release()

        return True

    # ==================================================
    # Beeld lezen
    # ==================================================

    def read(self):

        if self.cap is None:
            return None

        ok, frame = self.cap.read()

        if not ok:
            return None

        return frame

    # ==================================================
    # Verbinding verbreken
    # ==================================================

    def disconnect(self):

        if self.cap is not None:

            self.cap.release()

            self.cap = None

        self.index = None

    # ==================================================
    # Opnieuw verbinden
    # ==================================================

    def reconnect(self):

        self.disconnect()

        return self.connect()
