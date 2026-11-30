"""Camera preview widget for OpenCV frames."""

from __future__ import annotations

import cv2

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QWidget


class CameraWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(640, 480)
        self.setStyleSheet("background-color:#172326; border:0; border-radius:8px;")
        self._image = None
        self._mirror = False
        self._brightness = 0

    def set_mirror(self, enabled: bool):
        self._mirror = bool(enabled)
        self.update()

    def set_brightness(self, value: int):
        # -100..100; zero leaves the camera image unchanged.
        self._brightness = max(-100, min(100, int(value)))
        self.update()

    def show_frame(self, frame):
        if frame is None:
            return

        preview = frame
        if self._brightness != 0:
            preview = cv2.convertScaleAbs(frame, alpha=1.0, beta=self._brightness)
        rgb = cv2.cvtColor(preview, cv2.COLOR_BGR2RGB)
        if self._mirror:
            rgb = cv2.flip(rgb, 1)

        h, w, ch = rgb.shape
        self._image = QImage(
            rgb.data, w, h, ch * w, QImage.Format_RGB888
        ).copy()
        self.update()

    def clear_frame(self):
        """Remove a stale preview after the camera stops returning frames."""
        self._image = None
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        if self._image is None:
            painter.setPen(Qt.white)
            painter.drawText(self.rect(), Qt.AlignCenter, "Geen camerabeeld")
            return

        image = self._image.scaled(
            self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        x = (self.width() - image.width()) // 2
        y = (self.height() - image.height()) // 2
        painter.drawImage(x, y, image)
