import sys

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from gui.app import MacroStudio


def main():

    app = QApplication(sys.argv)

    # Keep the app consistently light even when Windows uses dark mode.
    app.setStyle("Fusion")
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#f2f6f5"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#20343a"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#edf3f2"))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#20343a"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#20343a"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#edf3f2"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#20343a"))
    palette.setColor(QPalette.ColorRole.BrightText, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#167568"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    palette.setColor(
        QPalette.ColorGroup.Disabled,
        QPalette.ColorRole.Text,
        QColor("#98a8a6"),
    )
    palette.setColor(
        QPalette.ColorGroup.Disabled,
        QPalette.ColorRole.ButtonText,
        QColor("#98a8a6"),
    )
    app.setPalette(palette)

    window = MacroStudio()

    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":

    main()
