"""
screenshot.py

Opslaan van camerabeelden.
"""

from __future__ import annotations

import os
import re
from datetime import datetime

import cv2


class ScreenshotManager:

    def __init__(self):
        pass

    def save(self, frame, folder, prefix=None):
        """
        Sla een camerabeeld op in de opgegeven map.

        Parameters
        ----------
        frame:
            Het OpenCV camerabeeld.

        folder:
            De map waarin de screenshot moet worden opgeslagen.

        Returns
        -------
        str
            Alleen de bestandsnaam van de opgeslagen afbeelding.
        """

        if frame is None:
            raise ValueError(
                "Kan geen screenshot opslaan: "
                "camerabeeld ontbreekt."
            )

        if not folder:
            raise ValueError(
                "Kan geen screenshot opslaan: "
                "geen map opgegeven."
            )

        os.makedirs(
            folder,
            exist_ok=True
        )

        now = datetime.now()

        timestamp = now.strftime("%Y%m%d_%H%M%S_%f")
        if prefix:
            safe_prefix = re.sub(r"[^A-Za-z0-9_-]+", "_", str(prefix)).strip("_")
            safe_prefix = safe_prefix[:80] or "taxon"
            filename = f"{safe_prefix}_{timestamp}.png"
        else:
            filename = f"IMG_{timestamp}.png"

        path = os.path.join(
            folder,
            filename
        )

        success = cv2.imwrite(
            path,
            frame
        )

        if not success:
            raise IOError(
                f"Screenshot kon niet worden opgeslagen: "
                f"{path}"
            )

        return filename
