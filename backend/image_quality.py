"""Small, dependency-light checks for unusable camera frames."""

from __future__ import annotations

import numpy as np


def frame_quality_issue(frame) -> str | None:
    """Return a short reason when a frame contains too little image signal.

    This detects missing, almost-black, overexposed, or nearly uniform frames.
    It does not detect whether an organism is present; the classifier cannot
    make that claim reliably without a separate object-detection model.
    """
    if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0:
        return "Geen camerabeeld ontvangen."

    if frame.ndim == 2:
        gray = frame
    elif frame.ndim == 3 and frame.shape[2] >= 3:
        # Approximate luminance without importing OpenCV in the GUI process.
        pixels = frame[..., :3].astype(np.float32, copy=False)
        gray = pixels.mean(axis=2)
    else:
        return "Het camerabeeld heeft een ongeldig formaat."

    mean_brightness = float(np.mean(gray))
    contrast = float(np.std(gray))

    if mean_brightness <= 5 and contrast <= 3:
        return "Camerabeeld is vrijwel zwart; controleer licht en microscoop."
    if mean_brightness >= 250 and contrast <= 3:
        return "Camerabeeld is overbelicht; verlaag de verlichting."
    if contrast < 0.5:
        return "Camerabeeld bevat vrijwel geen detail."

    return None
