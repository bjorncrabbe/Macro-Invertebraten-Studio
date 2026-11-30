"""
app.py

Hoofdvenster van Macro-Invertebraten Studio.
"""

from PySide6.QtCore import QTimer, Qt, QUrl, QSettings
from PySide6.QtGui import QAction, QColor, QDesktopServices, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QMenu,
    QPushButton,
    QVBoxLayout,
    QLabel,
    QFrame,
    QWidget,
)

from controllers.app_controller import AppController

from gui.camera_widget import CameraWidget
from gui.dialogs.new_sample_dialog import NewSampleDialog
from gui.side_panel import SidePanel
from backend.image_quality import frame_quality_issue
from config import AI_MIN_CONFIDENCE, AI_SCAN_INTERVAL


class CameraSelectionDialog(QDialog):
    """Dialoog voor het kiezen en testen van een camera."""

    def __init__(
        self,
        cameras,
        camera_manager,
        parent=None,
        auto_detected=True,
    ):

        super().__init__(parent)

        self.camera_manager = camera_manager
        self.selected_index = None

        self.setWindowTitle("Camera selecteren")
        self.setMinimumWidth(420)

        layout = QVBoxLayout(self)

        title = QLabel(
            "Kies de camera die op deze computer met de microscoop wordt gebruikt:"
        )
        title.setWordWrap(True)
        layout.addWidget(title)

        self.camera_combo = QComboBox()
        self.populate_cameras(cameras, auto_detected)
        layout.addWidget(self.camera_combo)

        self.search_button = QPushButton("Opnieuw zoeken")
        self.search_button.clicked.connect(self.refresh_cameras)
        layout.addWidget(self.search_button)

        if auto_detected:
            initial_status = "Test de camera voordat je deze gebruikt."
        else:
            initial_status = (
                "Er is geen camera automatisch gevonden. Kies een camera-index "
                "en test die handmatig. Controleer ook de USB-aansluiting en "
                "de cameratoestemming van Windows."
            )
        self.status_label = QLabel(initial_status)
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        button_layout = QHBoxLayout()

        self.test_button = QPushButton(
            "Test camera"
        )

        self.use_button = QPushButton(
            "Deze camera gebruiken"
        )

        self.cancel_button = QPushButton(
            "Annuleren"
        )

        button_layout.addWidget(
            self.test_button
        )

        button_layout.addWidget(
            self.use_button
        )

        button_layout.addWidget(
            self.cancel_button
        )

        layout.addLayout(button_layout)

        self.test_button.clicked.connect(
            self.test_camera
        )

        self.use_button.clicked.connect(
            self.use_camera
        )

        self.cancel_button.clicked.connect(
            self.reject
        )

    def populate_cameras(self, cameras, auto_detected):
        self.camera_combo.clear()
        labels = (
            [
                (index, f"Camera {index}")
                for index in cameras
            ]
            if auto_detected
            else [
                (index, f"Camera {index} (handmatig proberen)")
                for index in cameras
            ]
        )
        for index, label in labels:
            self.camera_combo.addItem(label, index)

    def refresh_cameras(self):
        cameras = self.camera_manager.detect_cameras()
        if cameras:
            self.populate_cameras(cameras, auto_detected=True)
            self.status_label.setText(
                f"{len(cameras)} camera('s) gevonden. Test de gewenste camera."
            )
            return

        # Keep a manual route available when OpenCV cannot enumerate a camera.
        self.populate_cameras(range(10), auto_detected=False)
        self.status_label.setText(
            "Geen camera automatisch gevonden. Je kunt nog steeds een index "
            "handmatig testen."
        )

    def current_index(self):

        return self.camera_combo.currentData()

    def test_camera(self):

        index = self.current_index()

        if index is None:
            self.status_label.setText(
                "⚠ Geen camera geselecteerd."
            )
            return

        if self.camera_manager.test_camera(index):

            self.status_label.setText(
                f"✅ Camera {index} werkt en kan worden geopend."
            )

        else:

            self.status_label.setText(
                f"❌ Camera {index} kon niet worden geopend."
            )

    def use_camera(self):

        index = self.current_index()

        if index is None:
            self.status_label.setText(
                "⚠ Geen camera geselecteerd."
            )
            return

        if not self.camera_manager.select_camera(index):

            self.status_label.setText(
                f"❌ Camera {index} kon niet worden geopend."
            )
            return

        self.selected_index = index
        self.accept()


class MacroStudio(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle(
            "Macro-Invertebraten Studio"
        )

        self.setStyleSheet("""
            QWidget {
                color: #20343a;
                font-family: "Segoe UI", "Arial";
                font-size: 10pt;
            }
            QMainWindow, QWidget#centralWidget { background: #f2f6f5; }
            QFrame#cameraCard, QGroupBox {
                background: #ffffff;
                border: 1px solid #d9e4e2;
                border-radius: 12px;
            }
            QGroupBox {
                margin-top: 12px;
                padding: 12px 10px 10px 10px;
                font-weight: 600;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 5px;
                color: #31565d;
            }
            QPushButton {
                background: #edf3f2;
                border: 1px solid #d5e1df;
                border-radius: 8px;
                padding: 8px 12px;
                min-height: 24px;
            }
            QPushButton:hover { background: #e0ece9; border-color: #9ebbb5; }
            QPushButton:pressed { background: #d2e3df; }
            QPushButton:disabled { color: #98a8a6; background: #f1f4f3; }
            QPushButton#saveButton {
                color: white; background: #167568; border: 1px solid #12685d;
                font-weight: 700; min-height: 30px;
            }
            QPushButton#saveButton:hover { background: #0f665b; }
            QPushButton#reportButton { color: #17675f; font-weight: 600; }
            QPushButton#cameraMenuButton { color: #17675f; font-weight: 600; }
            QPushButton#extraPhotoButton { color: #31565d; font-weight: 600; }
            QPushButton#resetButton { color: #5a6b70; }
            QPushButton#incrementButton {
                color: #12685d; background: #e2f2ed;
                border: 1px solid #b8dcd1; font-weight: 700;
            }
            QPushButton#incrementButton:hover { background: #d3ebe3; }
            QPushButton#decrementButton {
                color: #9b5148; background: #f8ece9;
                border: 1px solid #ead1cb; font-weight: 700;
            }
            QPushButton#decrementButton:hover { background: #f1dfda; }
            QPushButton#amountUpButton {
                color: #12685d; background: #e2f2ed;
                border: 1px solid #b8dcd1; border-top-right-radius: 6px;
                font-size: 10pt; font-weight: 700; padding: 0;
            }
            QPushButton#amountDownButton {
                color: #9b5148; background: #f8ece9;
                border: 1px solid #ead1cb; border-bottom-right-radius: 6px;
                font-size: 10pt; font-weight: 700; padding: 0;
            }
            QPushButton#amountUpButton:hover { background: #d3ebe3; }
            QPushButton#amountDownButton:hover { background: #f1dfda; }
            QLineEdit, QComboBox, QSpinBox {
                background: white; border: 1px solid #cbd9d6;
                border-radius: 7px; padding: 7px;
                selection-background-color: #167568;
            }
            QSpinBox {
                min-width: 92px;
            }
            QProgressBar {
                background: #e6eeec; border: 0; border-radius: 4px;
                min-height: 8px; max-height: 8px;
            }
            QProgressBar::chunk { background: #188879; border-radius: 4px; }
            QScrollArea { background: transparent; }
            QScrollBar:vertical { width: 10px; background: transparent; margin: 2px; }
            QScrollBar::handle:vertical { background: #c5d5d2; border-radius: 5px; min-height: 24px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QCheckBox { spacing: 8px; }
        """)
        self._light_stylesheet = self.styleSheet()
        self._dark_mode = QSettings(
            "VMM", "MacroInvertebratenStudio"
        ).value("dark_mode", False, type=bool)
        self.apply_theme(self._dark_mode)

        # Keep the controls inside the available display from first launch.
        self.setWindowState(Qt.WindowMaximized)

        # Controller
        self.controller = AppController()

        # Welke determinatiesleutel is momenteel actief?
        self.current_key = None

        # Laatste AI-label
        self.ai_label = None
        self.ai_confidence = 0.0
        self.ai_decision_label = None
        self.ai_decision_confidence = None

        # Voorkom dat latere AI-voorspellingen het eindresultaat overschrijven.
        self.determination_finished = False
        self.manual_key_selected = False
        self.ai_review_status = "niet beoordeeld"

        # Laatste camerabeeld
        self.current_frame = None
        self.pending_extra_photos = []
        self.pending_photo_identity = None

        # AI slechts enkele keren per seconde
        self.ai_counter = 0

        # Eerst een staal kiezen
        if not self.start_sample():

            self.close()

            return

        # GUI opbouwen
        self.build_ui()

        # Camera starten
        if not self.start_camera():

            self.close()

            return

        # Timer starten
        self.start_timer()
        self.controller.start_ai()

        # Eerste sleutel tonen
        self.update_key_panel()

        self.side_panel.plus_button.clicked.connect(
            self.add_observation
        )

        self.side_panel.minus_button.clicked.connect(
            self.remove_observation
        )

        self.side_panel.keep_key_button.clicked.connect(
            self.keep_current_key
        )

        self.side_panel.use_ai_button.clicked.connect(
            self.use_ai_key
        )

        # Handmatig een determinatiesleutel kiezen
        self.side_panel.choose_key_button.clicked.connect(
            self.choose_manual_key
        )

        # Waarneming opslaan
        self.side_panel.save_button.clicked.connect(
            self.save_observation
        )
        self.side_panel.extra_photo_button.clicked.connect(
            self.capture_extra_photo
        )
        self.side_panel.open_report_button.clicked.connect(
            self.open_excel_overview
        )
        self.side_panel.open_total_report_button.clicked.connect(
            self.open_total_excel_overview
        )

        # Camerabediening wijzigt alleen de preview; current_frame blijft origineel.
        self.side_panel.mirror_checkbox.toggled.connect(
            self.camera_widget.set_mirror
        )
        self.side_panel.brightness_slider.valueChanged.connect(
            self.camera_widget.set_brightness
        )
        self.side_panel.brightness_slider.valueChanged.connect(
            self.update_brightness_label
        )

    # =====================================================
    # Staal
    # =====================================================

    def start_sample(self):

        operators = (
            self.controller.operators.get_active()
        )

        dialog = NewSampleDialog(
            operators,
            self
        )

        if dialog.exec() != QDialog.Accepted:

            return False

        meetpunt = (
            dialog.meetpunt_edit.text()
        )

        operator_id = (
            dialog.operator_combo.currentData()
        )

        if dialog.new_radio.isChecked():

            self.controller.new_sample(
                meetpunt,
                operator_id
            )

        else:

            if not self.controller.open_sample(
                meetpunt
            ):

                raise RuntimeError(
                    "Staal niet gevonden."
                )

        return True

    # =====================================================
    # GUI
    # =====================================================

    def build_ui(self):

        central = QWidget()
        central.setObjectName("centralWidget")

        self.setCentralWidget(
            central
        )

        page_layout = QVBoxLayout(central)
        page_layout.setContentsMargins(18, 14, 18, 18)
        page_layout.setSpacing(12)

        header = QHBoxLayout()
        brand = QVBoxLayout()
        title = QLabel("Macro-Invertebraten Studio")
        title.setObjectName("appTitle")
        subtitle = QLabel("AI-ondersteunde determinatie en registratie")
        subtitle.setObjectName("appSubtitle")
        brand.addWidget(title)
        brand.addWidget(subtitle)
        header.addLayout(brand, 1)
        self.theme_toggle_button = QPushButton()
        self.theme_toggle_button.setObjectName("themeButton")
        self.theme_toggle_button.setText(
            "☀ Licht" if self._dark_mode else "☾ Donker"
        )
        self.theme_toggle_button.clicked.connect(self.toggle_theme)
        header.addWidget(self.theme_toggle_button, 0, Qt.AlignTop)
        page_layout.addLayout(header)

        workspace = QHBoxLayout()
        workspace.setContentsMargins(0, 0, 0, 0)
        workspace.setSpacing(14)

        camera_card = QFrame()
        camera_card.setObjectName("cameraCard")
        camera_layout = QVBoxLayout(camera_card)
        camera_layout.setContentsMargins(12, 10, 12, 12)
        camera_layout.setSpacing(8)

        camera_heading = QLabel("MICROSCOOPBEELD")
        camera_heading.setObjectName("cameraHeading")
        camera_header = QHBoxLayout()
        camera_header.addWidget(camera_heading)
        camera_header.addStretch(1)

        self.camera_menu_button = QPushButton("Camera ▾")
        self.camera_menu_button.setObjectName("cameraMenuButton")
        self.camera_menu = QMenu(self.camera_menu_button)
        self.camera_status_action = QAction("Geen camera verbonden", self)
        self.camera_status_action.setEnabled(False)
        self.camera_menu.addAction(self.camera_status_action)
        self.camera_menu.addSeparator()
        self.camera_menu.addAction("Camera kiezen…", self.choose_camera)
        self.camera_menu.addAction("Opnieuw verbinden", self.reconnect_camera)
        self.camera_menu_button.setMenu(self.camera_menu)
        camera_header.addWidget(self.camera_menu_button)
        camera_layout.addLayout(camera_header)

        self.camera_widget = CameraWidget()
        camera_layout.addWidget(self.camera_widget, 1)

        workspace.addWidget(camera_card, stretch=3)

        self.side_panel = SidePanel()

        self.side_panel.reset_button.clicked.connect(
            self.reset_key
        )

        self.side_panel.back_button.clicked.connect(
            self.go_back_one_step
        )

        workspace.addWidget(self.side_panel, stretch=1)
        page_layout.addLayout(workspace, 1)

    def apply_theme(self, dark: bool):
        """Apply an app-local palette, independent of the Windows theme."""
        self._dark_mode = bool(dark)
        app = QApplication.instance()
        if self._dark_mode:
            dark_style = self._light_stylesheet + """
                QWidget { color: #e3ecea; }
                QMainWindow, QWidget#centralWidget { background: #172326; }
                QFrame#cameraCard, QGroupBox {
                    background: #202e32; border-color: #35474b;
                }
                QGroupBox::title { color: #b8d3ce; }
                QPushButton { color: #e3ecea; background: #2a3a3e; border-color: #42565a; }
                QPushButton:hover { background: #34494d; border-color: #63817c; }
                QPushButton:pressed { background: #3a5558; }
                QPushButton:disabled { color: #81918f; background: #253236; }
                QPushButton#saveButton { color: white; background: #167568; border-color: #268a7e; }
                QPushButton#reportButton { color: #8dd1c4; }
                QPushButton#cameraMenuButton { color: #b8d3ce; }
                QPushButton#extraPhotoButton { color: #b8d3ce; background: #2a3a3e; }
                QPushButton#resetButton { color: #b8c5c3; }
                QPushButton#incrementButton, QPushButton#amountUpButton {
                    color: #a9e0d1; background: #29433e; border-color: #41685e;
                }
                QPushButton#decrementButton, QPushButton#amountDownButton {
                    color: #f0b9ae; background: #483432; border-color: #71514b;
                }
                QLineEdit, QComboBox, QSpinBox {
                    color: #e3ecea; background: #1c2a2e; border-color: #42565a;
                }
                QProgressBar { background: #314247; }
                QScrollBar::handle:vertical { background: #52696b; }
                QLabel#appTitle { color: #a8d5ca; font-size: 20pt; font-weight: 700; }
                QLabel#appSubtitle { color: #a7b9b8; }
                QLabel#cameraHeading { color: #b8d3ce; font-size: 9pt; font-weight: 700; }
                QLabel#aiFamilyLabel { color: #a8d5ca; font-size: 21px; font-weight: 700; }
                QLabel#pendingCountValue { color: #83d0bc; font-size: 34px; font-weight: 700; }
                QLabel#pendingCountStatus, QLabel#aiExplanationLabel { color: #a7b9b8; }
                QLabel#aiStatusLabel[tone="good"] { color: #83d0bc; font-weight: 600; }
                QLabel#aiStatusLabel[tone="warning"] { color: #f0c778; font-weight: 600; }
                QLabel#aiStatusLabel[tone="danger"] { color: #f0a99e; font-weight: 600; }
                QLabel#aiStatusLabel[tone="neutral"] { color: #a7b9b8; }
                QPushButton#themeButton { color: #e3ecea; background: #2a3a3e; }
            """
            palette = QPalette()
            palette.setColor(QPalette.ColorRole.Window, QColor("#172326"))
            palette.setColor(QPalette.ColorRole.WindowText, QColor("#e3ecea"))
            palette.setColor(QPalette.ColorRole.Base, QColor("#1c2a2e"))
            palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#202e32"))
            palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#202e32"))
            palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#e3ecea"))
            palette.setColor(QPalette.ColorRole.Text, QColor("#e3ecea"))
            palette.setColor(QPalette.ColorRole.Button, QColor("#2a3a3e"))
            palette.setColor(QPalette.ColorRole.ButtonText, QColor("#e3ecea"))
            palette.setColor(QPalette.ColorRole.Highlight, QColor("#167568"))
            palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
            self.theme_toggle_button.setText("☀ Licht") if hasattr(self, "theme_toggle_button") else None
        else:
            dark_style = self._light_stylesheet + """
                QLabel#appTitle { color: #174a50; font-size: 20pt; font-weight: 700; }
                QLabel#appSubtitle { color: #6b7d80; }
                QLabel#cameraHeading { color: #527077; font-size: 9pt; font-weight: 700; }
                QLabel#aiFamilyLabel { color: #174a50; font-size: 21px; font-weight: 700; }
                QLabel#pendingCountValue { color: #167568; font-size: 34px; font-weight: 700; }
                QLabel#pendingCountStatus, QLabel#aiExplanationLabel { color: #6b7d80; }
                QLabel#aiStatusLabel[tone="good"] { color: #167568; font-weight: 600; }
                QLabel#aiStatusLabel[tone="warning"] { color: #a66a12; font-weight: 600; }
                QLabel#aiStatusLabel[tone="danger"] { color: #a54c42; font-weight: 600; }
                QLabel#aiStatusLabel[tone="neutral"] { color: #718287; }
                QPushButton#themeButton { color: #31565d; }
            """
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
            palette.setColor(QPalette.ColorRole.Highlight, QColor("#167568"))
            palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
            if hasattr(self, "theme_toggle_button"):
                self.theme_toggle_button.setText("☾ Donker")

        self.setStyleSheet(dark_style)
        if app is not None:
            app.setPalette(palette)
        QSettings("VMM", "MacroInvertebratenStudio").setValue(
            "dark_mode", self._dark_mode
        )

    def toggle_theme(self):
        self.apply_theme(not self._dark_mode)

    # =====================================================
    # Camera
    # =====================================================

    def update_camera_menu_status(self):
        camera = self.controller.camera
        if camera.cap is not None and camera.index is not None:
            self.camera_status_action.setText(
                f"Verbonden met Camera {camera.index}"
            )
            self.camera_menu_button.setText(
                f"Camera {camera.index} ▾"
            )
        else:
            self.camera_status_action.setText("Geen camera verbonden")
            self.camera_menu_button.setText("Camera ▾")

    def show_camera_selection(self, cameras=None, restore_index=None):
        camera = self.controller.camera
        if camera.cap is not None:
            restore_index = camera.index
            self.controller.stop_camera()
        elif restore_index is None:
            restore_index = camera.settings.get("camera_index")

        if cameras is None:
            cameras = camera.detect_cameras()

        auto_detected = bool(cameras)
        if not cameras:
            # Keep manual camera-index selection available if Windows/OpenCV
            # cannot enumerate the connected device automatically.
            cameras = range(10)

        dialog = CameraSelectionDialog(
            cameras,
            camera,
            self,
            auto_detected=auto_detected,
        )
        selected = (
            dialog.exec() == QDialog.Accepted
            and camera.cap is not None
        )

        if not selected and restore_index is not None:
            camera.connect(restore_index)

        if selected:
            self.current_frame = None
            self.camera_widget.clear_frame()

        self.update_camera_menu_status()
        return selected

    def choose_camera(self):
        return self.show_camera_selection()

    def reconnect_camera(self):
        if self.controller.camera.reconnect():
            self.current_frame = None
            self.camera_widget.clear_frame()
            self.update_camera_menu_status()
            return True

        return self.show_camera_selection(
            cameras=self.controller.camera.available_cameras,
            restore_index=self.controller.camera.settings.get("camera_index"),
        )

    def start_camera(self):

        # Eerst proberen we de opgeslagen camera te openen.
        # Als die niet beschikbaar is, detecteert Camera alle
        # beschikbare camera's en laten we de gebruiker kiezen.
        if self.controller.start_camera():
            self.update_camera_menu_status()
            return True

        cameras = self.controller.camera.available_cameras
        return self.show_camera_selection(cameras=cameras)

    def start_timer(self):

        self.timer = QTimer()

        self.timer.timeout.connect(
            self.update_camera
        )

        self.timer.start(
            33
        )

    def update_brightness_label(self, value):
        self.side_panel.brightness_label.setText(
            f"Helderheid: {value:+d}" if value else "Helderheid: 0"
        )

    def update_camera(self):

        frame = self.controller.get_frame()

        if frame is None:
            self.current_frame = None
            self.camera_widget.clear_frame()
            self.ai_label = None
            self.ai_confidence = 0.0
            self.side_panel.set_ai_unavailable("Geen camerabeeld ontvangen.")
            self.side_panel.clear_key_conflict()
            return

        # Laatste camerabeeld bewaren
        # Dit beeld wordt gebruikt wanneer
        # de gebruiker op "Waarneming opslaan" drukt.
        self.current_frame = frame.copy()

        # Camerabeeld tonen
        self.camera_widget.show_frame(
            frame
        )

        # AI niet op elk frame uitvoeren
        self.ai_counter += 1

        if self.ai_counter < AI_SCAN_INTERVAL:

            return

        self.ai_counter = 0

        if not self.controller.ai_ready:
            self.side_panel.set_ai_loading(
                self.controller.ai_status_message
            )
            return

        # AI voorspelling
        label, confidence = (
            self.controller.predict(
                frame
            )
        )

        if label is None:
            self.ai_label = None
            self.ai_confidence = 0.0
            self.side_panel.set_ai_unavailable(
                self.controller.get_ai_frame_error()
                or "AI kon geen bruikbare voorspelling maken."
            )
            self.side_panel.clear_key_conflict()
            return

        # Laatste AI-waarneming bewaren
        self.ai_label = label
        self.ai_confidence = confidence

        # AI altijd tonen
        self.side_panel.set_ai_prediction(
            label,
            confidence
        )

        # De camera mag blijven lopen, maar mag een afgerond resultaat
        # niet vervangen door bijvoorbeeld "Geen determinatiesleutel beschikbaar".
        if self.determination_finished:
            return

        # Alleen verder bij voldoende zekerheid
        if confidence < AI_MIN_CONFIDENCE * 100:

            return

        key_name = label.lower()

        print(
            f"AI={label} | "
            f"key={key_name} | "
            f"current={self.current_key}"
        )

        # Controleer of er een determinatiesleutel bestaat
        available = [
            key.lower()
            for key in (
                self.controller.get_available_keys()
            )
        ]

        if key_name not in available:

            self.side_panel.clear_key_conflict()

            self.side_panel.set_result(
                "⚠ Geen determinatiesleutel beschikbaar."
            )

            return

        # --------------------------------------------------
        # GEEN actieve sleutel:
        # de eerste betrouwbare AI-predictie mag de
        # determinatiesleutel openen.
        # --------------------------------------------------

        if self.current_key is None:

            print(
                "Nog geen actieve sleutel."
            )

            print(
                "Nieuwe sleutel laden:",
                key_name
            )

            if not self.controller.load_key(
                key_name
            ):

                self.side_panel.set_result(
                    "⚠ Geen determinatiesleutel beschikbaar."
                )

                return

            self.current_key = key_name
            self.ai_review_status = "AI-sleutel automatisch voorgesteld"
            self.ai_decision_label = label
            self.ai_decision_confidence = confidence

            self.side_panel.set_active_key(
                self.current_key
            )

            self.side_panel.clear_key_conflict()

            self.update_key_panel()

            print(
                "Actieve sleutel:",
                self.current_key
            )

            return

        # --------------------------------------------------
        # Er is al een actieve sleutel.
        #
        # Een afwijkende AI-predictie mag de sleutel NIET
        # automatisch vervangen.
        # --------------------------------------------------

        if key_name != self.current_key:

            if self.manual_key_selected:
                self.side_panel.clear_key_conflict()
                return

            print(
                "AI voorspelling wijkt af van "
                "de actieve determinatiesleutel."
            )

            print(
                f"Actieve sleutel: {self.current_key}"
            )

            print(
                f"Nieuwe AI voorspelling: {key_name}"
            )

            self.side_panel.show_key_conflict(
                self.current_key,
                label,
                confidence
            )

            return

        # AI en huidige sleutel komen overeen.
        self.side_panel.clear_key_conflict()

    # =====================================================
    # Handmatig determinatiesleutel kiezen
    # =====================================================

    def choose_manual_key(self):

        if self._block_navigation_for_extra_photos():
            return

        available_keys = (
            self.controller.get_available_keys()
        )

        if not available_keys:

            self.side_panel.set_result(
                "⚠ Geen determinatiesleutels gevonden."
            )

            return

        dialog = QDialog(
            self
        )

        dialog.setWindowTitle(
            "Kies determinatiesleutel"
        )

        dialog.setMinimumWidth(
            350
        )

        dialog.setMinimumHeight(
            450
        )

        layout = QVBoxLayout(
            dialog
        )

        title = QPushButton(
            "Kies de determinatiesleutel:"
        )

        title.setEnabled(
            False
        )

        title.setMinimumHeight(
            40
        )

        layout.addWidget(
            title
        )

        for key_name in available_keys:

            display_name = (
                key_name
                .replace(
                    "_",
                    " "
                )
                .title()
            )

            button = QPushButton(
                display_name
            )

            button.setMinimumHeight(
                45
            )

            button.clicked.connect(
                lambda checked=False,
                selected_key=key_name: (
                    self.select_manual_key(
                        selected_key,
                        dialog
                    )
                )
            )

            layout.addWidget(
                button
            )

        cancel_button = QPushButton(
            "Annuleren"
        )

        cancel_button.setMinimumHeight(
            40
        )

        cancel_button.clicked.connect(
            dialog.reject
        )

        layout.addWidget(
            cancel_button
        )

        dialog.exec()

    def select_manual_key(
        self,
        key_name,
        dialog
    ):

        key_name = key_name.lower()

        print(
            "Gebruiker kiest handmatig "
            "determinatiesleutel:",
            key_name
        )

        if not self.controller.load_key(
            key_name
        ):

            self.side_panel.set_result(
                "⚠ Determinatiesleutel kon niet worden geladen."
            )

            return

        # De handmatige keuze wordt nu de actieve sleutel.
        # AI mag deze vanaf nu niet automatisch vervangen.
        self.determination_finished = False
        self.manual_key_selected = True
        self.ai_review_status = (
            "sleutel handmatig gekozen" if self.ai_label
            else "geen AI-voorstel beschikbaar"
        )
        self.ai_decision_label = self.ai_label
        self.ai_decision_confidence = self.ai_confidence if self.ai_label else None
        self.current_key = key_name

        self.side_panel.set_active_key(
            self.current_key
        )

        self.side_panel.clear_key_conflict()

        self.side_panel.set_result(
            "Nog geen resultaat."
        )
        self.side_panel.set_count(0)

        self.update_key_panel()

        dialog.accept()

    # =====================================================
    # Determinatiesleutel conflict
    # =====================================================

    def keep_current_key(self):

        if self._block_navigation_for_extra_photos():
            return

        if self.current_key is None:

            return

        print(
            "Huidige determinatiesleutel behouden:",
            self.current_key
        )

        self.side_panel.clear_key_conflict()
        self.manual_key_selected = True
        self.ai_review_status = "afwijkend AI-voorstel niet gevolgd"
        self.ai_decision_label = self.ai_label
        self.ai_decision_confidence = self.ai_confidence

        # Zorg dat de huidige opties zichtbaar blijven.
        self.update_key_panel()

    def use_ai_key(self):

        if self._block_navigation_for_extra_photos():
            return

        if self.ai_label is None:

            return

        key_name = (
            self.ai_label.lower()
        )

        available = [
            key.lower()
            for key in (
                self.controller.get_available_keys()
            )
        ]

        if key_name not in available:

            self.side_panel.set_result(
                "⚠ Geen determinatiesleutel beschikbaar."
            )

            return

        print(
            "Gebruiker kiest AI-determinatiesleutel:",
            key_name
        )

        if not self.controller.load_key(
            key_name
        ):

            self.side_panel.set_result(
                "⚠ Geen determinatiesleutel beschikbaar."
            )

            return

        self.current_key = key_name
        self.manual_key_selected = False
        self.determination_finished = False
        self.ai_review_status = "AI-voorstel door medewerker geaccepteerd"
        self.ai_decision_label = self.ai_label
        self.ai_decision_confidence = self.ai_confidence

        self.side_panel.set_active_key(
            self.current_key
        )

        self.side_panel.clear_key_conflict()

        self.side_panel.set_result(
            "Nog geen resultaat."
        )
        self.side_panel.set_count(0)

        self.update_key_panel()

    # =====================================================
    # Determinatiesleutel tonen
    # =====================================================

    def update_key_panel(self):
        options = (
            self.controller.get_options()
        )

        if options is None:
            self.side_panel.set_options(None, self.handle_choice)
            return

        self.side_panel.set_options(
            options,
            self.handle_choice
        )

    def handle_choice(
        self,
        option
    ):

        finished, result = (
            self.controller.choose(
                option
            )
        )

        if finished:

            self.determination_finished = True
            if self.ai_review_status == "AI-sleutel automatisch voorgesteld":
                self.ai_review_status = "AI-sleutel gebruikt; determinatie afgerond"
            self.side_panel.set_options(None, self.handle_choice)
            self.side_panel.set_result(
                result
            )
            self.refresh_current_count()

        else:

            self.determination_finished = False
            self.update_key_panel()

    # =====================================================
    # Eén stap terug in de determinatiesleutel
    # =====================================================

    def go_back_one_step(self):
        """Maak de laatste keuze ongedaan en toon de vorige stap opnieuw."""
        if self._block_navigation_for_extra_photos():
            return
        if not self.controller.go_back():
            QMessageBox.information(
                self,
                "Eerste stap",
                "Je zit al bij de eerste stap van deze determinatiesleutel."
            )
            return

        self.determination_finished = False
        self.side_panel.set_result("Nog geen resultaat.")
        self.refresh_current_count()
        self.update_key_panel()

    # =====================================================
    # Reset determinatiesleutel
    # =====================================================

    def reset_key(self):

        if self._block_navigation_for_extra_photos():
            return

        self.controller.reset_key()

        # Na reset mag de volgende betrouwbare AI-predictie
        # opnieuw een sleutel openen.
        self.determination_finished = False
        self.manual_key_selected = False
        self.ai_review_status = "niet beoordeeld"
        self.current_key = None

        self.ai_label = None
        self.ai_confidence = 0.0
        self.ai_decision_label = None
        self.ai_decision_confidence = None

        self.side_panel.set_active_key(
            None
        )

        self.side_panel.clear_key_conflict()

        self.side_panel.set_result(
            "Nog geen resultaat."
        )
        self.side_panel.set_count(0)

        self.update_key_panel()

    # =====================================================
    # Telling
    # =====================================================

    def refresh_current_count(self):
        """Toon de telling van de huidige determinatie, niet het totaal."""
        family = self.current_key
        genus = self.controller.get_result()

        if not family or not genus:
            self.side_panel.set_count(0)
            return

        self.side_panel.set_count(
            self.controller.get_count(family, genus)
        )

    def add_observation(self):
        """Voeg het gekozen aantal toe aan de huidige determinatie."""
        family = self.current_key
        genus = self.controller.get_result()
        amount = self.side_panel.amount_spinbox.value()

        if not genus:
            self.side_panel.set_result(
                "⚠ Maak eerst een determinatie voordat je telt."
            )
            return

        self.controller.add_count(
            family,
            genus,
            amount
        )

        self.refresh_current_count()

    def remove_observation(self):
        """Trek het gekozen aantal af van de huidige determinatie."""
        family = self.current_key
        genus = self.controller.get_result()
        amount = self.side_panel.amount_spinbox.value()

        if not genus:
            self.side_panel.set_result(
                "⚠ Maak eerst een determinatie voordat je telt."
            )
            return

        self.controller.remove_count(
            family,
            genus,
            amount
        )

        self.refresh_current_count()

    # =====================================================
    # Waarneming opslaan
    # =====================================================

    def _block_navigation_for_extra_photos(self):
        if not self.pending_extra_photos:
            return False
        QMessageBox.information(
            self,
            "Extra foto's klaar",
            "Sla eerst deze waarneming op. De extra foto's zijn aan deze determinatie gekoppeld."
        )
        return True

    def capture_extra_photo(self):
        """Capture an extra image and stage it for the completed determination."""
        genus = self.controller.get_result()
        if not genus or not self.current_key:
            QMessageBox.information(
                self,
                "Extra foto maken",
                "Rond eerst de determinatie af voordat je extra foto's maakt."
            )
            return
        if self.current_frame is None:
            QMessageBox.warning(
                self,
                "Extra foto maken",
                "Er is geen camerabeeld beschikbaar."
            )
            return

        quality_issue = frame_quality_issue(self.current_frame)
        if quality_issue:
            QMessageBox.warning(
                self,
                "Extra foto maken",
                f"Het camerabeeld is niet bruikbaar: {quality_issue}"
            )
            return

        identity = (self.current_key, genus)
        if self.pending_photo_identity and self.pending_photo_identity != identity:
            QMessageBox.warning(
                self,
                "Extra foto's klaar",
                "Sla eerst de determinatie op waaraan de eerdere extra foto's gekoppeld zijn."
            )
            return

        try:
            filename = self.controller.save_extra_photo(
                self.current_frame.copy(), self.current_key, genus
            )
        except Exception as error:
            QMessageBox.critical(
                self,
                "Extra foto maken",
                f"De extra foto kon niet worden opgeslagen.\n\n{error}"
            )
            return

        self.pending_photo_identity = identity
        self.pending_extra_photos.append(filename)
        self.side_panel.set_extra_photo_count(len(self.pending_extra_photos))

    def save_observation(self):

        print(
            "WAARNEMING OPSLAAN"
        )

        # ------------------------------------------
        # Controle camerabeeld
        # ------------------------------------------

        if self.current_frame is None:

            QMessageBox.warning(
                self,
                "Waarneming opslaan",
                "Er is geen camerabeeld beschikbaar."
            )

            return

        quality_issue = frame_quality_issue(self.current_frame)
        if quality_issue:
            QMessageBox.warning(
                self,
                "Waarneming opslaan",
                f"Het camerabeeld is niet bruikbaar: {quality_issue}\n"
                "Controleer de microscoop en probeer opnieuw."
            )
            return

        # ------------------------------------------
        # Determinatieresultaat
        # ------------------------------------------

        genus = (
            self.controller.get_result()
        )

        if not genus:

            QMessageBox.warning(
                self,
                "Waarneming opslaan",
                "Er is nog geen determinatieresultaat."
            )

            return

        # ------------------------------------------
        # Familie
        # ------------------------------------------

        # De familie komt uit de actieve determinatiesleutel.
        # De AI-voorspelling wordt apart bewaard in ai_label.
        family = self.current_key or ""
        if (
            self.pending_photo_identity
            and self.pending_photo_identity != (family, genus)
        ):
            QMessageBox.warning(
                self,
                "Waarneming opslaan",
                "De extra foto's horen bij een andere determinatie. Herstel die determinatie en sla ze eerst op."
            )
            return
        count = self.controller.get_count(family, genus)
        if count < 1:
            QMessageBox.warning(
                self,
                "Waarneming opslaan",
                "Voeg eerst minstens één exemplaar toe aan de telling."
            )
            return

        try:

            screenshot = (
                self.controller.save_observation(
                    frame=self.current_frame,
                    family=family,
                    genus=genus,
                    count=count,
                    ai_label=self.ai_decision_label or self.ai_label,
                    ai_confidence=(
                        self.ai_decision_confidence
                        if self.ai_decision_confidence is not None
                        else self.ai_confidence
                    ),
                    ai_review_status=self.ai_review_status,
                    extra_photos=list(self.pending_extra_photos)
                )
            )

        except Exception as error:

            print(
                "Fout bij opslaan:",
                error
            )

            QMessageBox.critical(
                self,
                "Waarneming opslaan",
                (
                    "De waarneming kon niet worden "
                    "opgeslagen.\n\n"
                    f"Fout: {error}"
                )
            )

            return

        # ------------------------------------------
        # Succes
        # ------------------------------------------

        print(
            "Waarneming opgeslagen:",
            screenshot
        )

        # Vanaf nu telt de teller alleen nieuwe exemplaren sinds deze opslag.
        self.controller.reset_count(family, genus)
        self.refresh_current_count()
        extra_photo_count = len(self.pending_extra_photos)
        self.pending_extra_photos.clear()
        self.pending_photo_identity = None
        self.side_panel.set_extra_photo_count(0)

        sample = self.controller.get_current_sample()
        export_note = (
            "\n\nHet meetpuntbestand of een jaaroverzicht kon niet worden vernieuwd. "
            "De waarneming staat wel veilig in de CSV. "
            "Sluit het betreffende Excel-bestand en vernieuw opnieuw.\n"
            f"Details: {sample.last_export_error}"
            if sample.last_export_error else
            "\n\nHet Excelbestand voor dit meetpunt en de jaaroverzichten zijn bijgewerkt."
        )
        QMessageBox.information(
            self,
            "Waarneming opgeslagen",
            (
                "De waarneming is opgeslagen.\n\n"
                f"Hoofdfoto: {screenshot}\n"
                f"Extra foto's: {extra_photo_count}{export_note}"
            )
        )

    def open_excel_overview(self):
        """Refresh and open the workbook saved with the current meetpunt."""
        try:
            path = self.controller.export_observations()
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(path)):
                raise RuntimeError("Windows kon het meetpuntbestand niet openen.")
        except Exception as error:
            QMessageBox.critical(
                self,
                "Excel meetpunt",
                f"Het Excelbestand voor dit meetpunt kon niet worden geopend.\n\n{error}"
            )

    def open_total_excel_overview(self):
        """Refresh and open the aggregate workbook for the current year."""
        try:
            path = self.controller.export_total_observations()
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(path)):
                raise RuntimeError("Windows kon het jaaroverzicht niet openen.")
        except Exception as error:
            QMessageBox.critical(
                self,
                "Jaaroverzicht",
                f"Het jaaroverzicht kon niet worden geopend.\n\n{error}"
            )

    # =====================================================
    # Afsluiten
    # =====================================================

    def closeEvent(
        self,
        event
    ):

        if self.pending_extra_photos:
            reply = QMessageBox.question(
                self,
                "Extra foto's nog niet gekoppeld",
                "Er staan extra foto's klaar die nog niet aan een waarneming zijn gekoppeld. "
                "Toch afsluiten? De fotobestanden blijven in de meetpuntmap staan.",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                event.ignore()
                return

        if hasattr(
            self,
            "timer"
        ):

            self.timer.stop()

        self.controller.stop_camera()

        event.accept()
