"""Rechter bedieningspaneel van Macro-Invertebraten Studio."""

from functools import partial
import html
from PySide6.QtCore import Qt, QSize
from PySide6.QtWidgets import (
    QWidget, QLabel, QPushButton, QVBoxLayout, QGroupBox,
    QProgressBar, QSpinBox, QHBoxLayout, QScrollArea,
    QCheckBox, QSlider, QSizePolicy, QStyle, QStyleOptionButton,
    QDialog, QFrame, QAbstractSpinBox,
)
from PySide6.QtGui import QPainter, QTextDocument, QPixmap


class WrappedPushButton(QPushButton):
    """QPushButton die lange tekst echt over meerdere regels tekent."""

    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        policy = QSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)
        self.setMinimumWidth(0)
        self.setStyleSheet("QPushButton { text-align: left; padding: 8px; } ")

    def hasHeightForWidth(self):
        return True

    def _document(self, width):
        document = QTextDocument(self)
        document.setDefaultFont(self.font())
        document.setPlainText(self.text())
        document.setDocumentMargin(0)
        document.setTextWidth(max(40, width - 24))
        return document

    def heightForWidth(self, width):
        document = self._document(width)
        return max(54, int(document.size().height() + 24))

    def sizeHint(self):
        # Laat de layout de beschikbare breedte bepalen; de hoogte volgt de tekst.
        width = self.width()
        if width <= 0 and self.parentWidget() is not None:
            width = self.parentWidget().width()
        if width <= 0:
            width = 240
        return QSize(0, self.heightForWidth(width))

    def minimumSizeHint(self):
        # Voorkom dat de natuurlijke (eenregelige) tekstbreedte
        # de sidepanel breder maakt dan het venster.
        return QSize(0, 54)

    def paintEvent(self, event):
        option = QStyleOptionButton()
        self.initStyleOption(option)
        label = option.text
        option.text = ""
        painter = QPainter(self)
        self.style().drawControl(QStyle.CE_PushButton, option, painter, self)

        content_rect = self.style().subElementRect(
            QStyle.SE_PushButtonContents, option, self
        ).adjusted(8, 3, -8, -3)
        document = QTextDocument(self)
        document.setDefaultFont(self.font())
        document.setPlainText(label)
        document.setDocumentMargin(0)
        document.setTextWidth(max(20, content_rect.width()))
        y = content_rect.top() + max(0, (content_rect.height() - document.size().height()) / 2)
        painter.save()
        painter.translate(content_rect.left(), y)
        document.drawContents(painter)
        painter.restore()


class SidePanel(QWidget):
    def __init__(self):
        super().__init__()
        self.option_buttons = []
        self.option_rows = []
        self.build_ui()

    def build_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(8)
        self.setMinimumWidth(340)
        self.setMaximumWidth(440)

        self.content_widget = QWidget()
        self.content_widget.setMinimumWidth(0)
        self.content_widget.setMinimumSize(0, 0)
        layout = QVBoxLayout(self.content_widget)
        layout.setContentsMargins(2, 2, 8, 2)
        layout.setSpacing(8)

        ai_box = QGroupBox("AI-voorstel")
        ai_layout = QVBoxLayout(ai_box)
        self.family_label = QLabel("Geen voorspelling")
        self.family_label.setAlignment(Qt.AlignCenter)
        self.family_label.setObjectName("aiFamilyLabel")
        self.confidence_label = QLabel("0.0 %")
        self.confidence_label.setAlignment(Qt.AlignCenter)
        self.confidence_label.setToolTip(
            "Dit is de score van het beeldclassificatiemodel, geen gekalibreerde kans dat de determinatie juist is."
        )
        self.confidence_bar = QProgressBar()
        self.confidence_bar.setRange(0, 100)
        self.confidence_bar.setValue(0)
        self.confidence_bar.setTextVisible(False)
        self.status_label = QLabel("AI wordt gestart")
        self.status_label.setObjectName("aiStatusLabel")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setWordWrap(True)
        self.ai_explanation_label = QLabel(
            "Voorstel op basis van het camerabeeld. Controleer met de determinatiesleutel."
        )
        self.ai_explanation_label.setObjectName("aiExplanationLabel")
        self.ai_explanation_label.setWordWrap(True)
        self.ai_explanation_label.setAlignment(Qt.AlignCenter)
        for widget in (self.family_label, self.confidence_label, self.confidence_bar, self.status_label):
            ai_layout.addWidget(widget)
        ai_layout.addWidget(self.ai_explanation_label)
        layout.addWidget(ai_box)

        self.conflict_box = QGroupBox("AI wijkt af")
        conflict_layout = QVBoxLayout(self.conflict_box)
        self.conflict_label = QLabel("")
        self.conflict_label.setAlignment(Qt.AlignCenter)
        self.conflict_label.setWordWrap(True)
        self.use_ai_button = QPushButton("AI voorspelling gebruiken")
        self.keep_key_button = QPushButton("Huidige sleutel behouden")
        self.use_ai_button.setMinimumHeight(40)
        self.keep_key_button.setMinimumHeight(40)
        conflict_layout.addWidget(self.conflict_label)
        conflict_layout.addWidget(self.use_ai_button)
        conflict_layout.addWidget(self.keep_key_button)
        layout.addWidget(self.conflict_box)
        self.conflict_box.hide()

        key_box = QGroupBox("Determinatiesleutel")
        key_layout = QVBoxLayout(key_box)
        self.key_layout = key_layout
        self.choose_key_button = QPushButton("Andere determinatiesleutel kiezen")
        self.choose_key_button.setMinimumHeight(45)
        key_layout.addWidget(self.choose_key_button)
        self.active_key_label = QLabel("Actieve sleutel: geen")
        self.active_key_label.setAlignment(Qt.AlignCenter)
        self.active_key_label.setWordWrap(True)
        key_layout.addWidget(self.active_key_label)
        self.back_button = QPushButton("← Eén stap terug")
        self.back_button.setMinimumHeight(40)
        self.back_button.setToolTip("Ga één keuze terug in de determinatiesleutel.")
        key_layout.addWidget(self.back_button)
        layout.addWidget(key_box)

        result_box = QGroupBox("Resultaat")
        result_layout = QVBoxLayout(result_box)
        self.result_label = QLabel("Nog geen resultaat")
        self.result_label.setAlignment(Qt.AlignCenter)
        self.result_label.setWordWrap(True)
        self.count_label = QLabel("0")
        self.count_label.setAlignment(Qt.AlignCenter)
        self.count_label.setObjectName("pendingCountValue")
        self.pending_count_label = QLabel("Tel exemplaren om klaar te zetten")
        self.pending_count_label.setObjectName("pendingCountStatus")
        self.pending_count_label.setAlignment(Qt.AlignCenter)
        self.pending_count_label.setWordWrap(True)
        amount_layout = QHBoxLayout()
        amount_layout.addWidget(QLabel("Hoeveelheid:"))
        self.amount_spinbox = QSpinBox()
        self.amount_spinbox.setRange(1, 9999)
        self.amount_spinbox.setValue(1)
        self.amount_spinbox.setButtonSymbols(
            QAbstractSpinBox.ButtonSymbols.NoButtons
        )
        self.amount_spinbox.setToolTip("Kies hoeveel exemplaren je wilt toevoegen of aftrekken.")
        self.amount_spinbox.setMinimumHeight(38)
        amount_control = QWidget()
        amount_control_layout = QHBoxLayout(amount_control)
        amount_control_layout.setContentsMargins(0, 0, 0, 0)
        amount_control_layout.setSpacing(0)
        amount_control_layout.addWidget(self.amount_spinbox, 1)

        amount_step_layout = QVBoxLayout()
        amount_step_layout.setContentsMargins(0, 0, 0, 0)
        amount_step_layout.setSpacing(1)
        self.amount_up_button = QPushButton("+")
        self.amount_down_button = QPushButton("−")
        self.amount_up_button.setObjectName("amountUpButton")
        self.amount_down_button.setObjectName("amountDownButton")
        for button in (self.amount_up_button, self.amount_down_button):
            button.setFixedSize(30, 18)
            button.setFocusPolicy(Qt.NoFocus)
        self.amount_up_button.clicked.connect(self.amount_spinbox.stepUp)
        self.amount_down_button.clicked.connect(self.amount_spinbox.stepDown)
        amount_step_layout.addWidget(self.amount_up_button)
        amount_step_layout.addWidget(self.amount_down_button)
        amount_control_layout.addLayout(amount_step_layout)
        amount_layout.addWidget(amount_control, 1)
        self.plus_button = QPushButton("+  Toevoegen")
        self.minus_button = QPushButton("−  Aftrekken")
        self.plus_button.setObjectName("incrementButton")
        self.minus_button.setObjectName("decrementButton")
        self.plus_button.setMinimumHeight(48)
        self.minus_button.setMinimumHeight(48)
        count_buttons = QHBoxLayout()
        count_buttons.addWidget(self.plus_button)
        count_buttons.addWidget(self.minus_button)
        result_layout.addWidget(self.result_label)
        result_layout.addWidget(self.count_label)
        result_layout.addWidget(self.pending_count_label)
        result_layout.addLayout(amount_layout)
        result_layout.addLayout(count_buttons)
        self.extra_photo_status_label = QLabel("Geen extra foto's klaar")
        self.extra_photo_status_label.setObjectName("pendingCountStatus")
        self.extra_photo_status_label.setAlignment(Qt.AlignCenter)
        result_layout.addWidget(self.extra_photo_status_label)
        layout.addWidget(result_box)

        camera_box = QGroupBox("Camerabeeld")
        camera_layout = QVBoxLayout(camera_box)
        self.mirror_checkbox = QCheckBox("Camerabeeld horizontaal spiegelen")
        self.brightness_label = QLabel("Helderheid: 0")
        self.brightness_slider = QSlider(Qt.Horizontal)
        self.brightness_slider.setRange(-100, 100)
        self.brightness_slider.setValue(0)
        self.brightness_slider.setToolTip("Pas alleen de voorvertoning aan; AI en opgeslagen beelden blijven ongewijzigd.")
        camera_layout.addWidget(self.mirror_checkbox)
        camera_layout.addWidget(self.brightness_label)
        camera_layout.addWidget(self.brightness_slider)
        layout.addWidget(camera_box)
        layout.addStretch(1)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QScrollArea.NoFrame)
        # Alleen verticaal scrollen; horizontaal scrollen is expliciet uitgeschakeld.
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.scroll_area.setMinimumWidth(0)
        self.scroll_area.setWidget(self.content_widget)
        root_layout.addWidget(self.scroll_area, 1)

        # These actions remain visible even when the content above is scrolled.
        self.save_button = QPushButton("💾 Waarneming opslaan")
        self.extra_photo_button = QPushButton("📷 Extra foto maken")
        self.open_report_button = QPushButton("📄 Excel meetpunt openen")
        self.open_total_report_button = QPushButton("📊 Jaaroverzicht openen")
        self.reset_button = QPushButton("🔄 Reset sleutel")
        self.save_button.setObjectName("saveButton")
        self.extra_photo_button.setObjectName("extraPhotoButton")
        self.open_report_button.setObjectName("reportButton")
        self.open_total_report_button.setObjectName("reportButton")
        self.reset_button.setObjectName("resetButton")
        self.save_button.setMinimumHeight(45)
        self.extra_photo_button.setMinimumHeight(42)
        self.open_report_button.setMinimumHeight(40)
        self.open_total_report_button.setMinimumHeight(40)
        self.reset_button.setMinimumHeight(45)
        root_layout.addWidget(self.open_report_button)
        root_layout.addWidget(self.open_total_report_button)
        root_layout.addWidget(self.extra_photo_button)
        root_layout.addWidget(self.save_button)
        root_layout.addWidget(self.reset_button)
        self._has_result = False
        self._pending_count = 0
        self.extra_photo_button.setEnabled(False)
        self._update_save_state()

    def set_ai_prediction(self, family, confidence):
        self.family_label.setText(family)
        self.confidence_label.setText(f"{confidence:.1f}% modelscore")
        self.confidence_bar.setValue(max(0, min(100, int(confidence))))
        if confidence >= 90:
            self.status_label.setText("Sterk modelvoorstel · controleer met de sleutel")
            self.status_label.setProperty("tone", "good")
        elif confidence >= 70:
            self.status_label.setText("Vergelijk het voorstel met de kenmerken")
            self.status_label.setProperty("tone", "warning")
        else:
            self.status_label.setText("Lage modelscore · handmatige controle aanbevolen")
            self.status_label.setProperty("tone", "danger")
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)

    def set_ai_loading(self, message):
        self.family_label.setText("AI wordt geladen…")
        self.confidence_label.setText("—")
        self.confidence_bar.setValue(0)
        self.status_label.setText(str(message))
        self.status_label.setProperty("tone", "neutral")
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)

    def set_ai_unavailable(self, message):
        self.family_label.setText("Geen voorspelling")
        self.confidence_label.setText("—")
        self.confidence_bar.setValue(0)
        self.status_label.setText(str(message))
        self.status_label.setProperty("tone", "danger")
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)

    def set_active_key(self, key_name):
        if not key_name:
            self.active_key_label.setText("Actieve sleutel: geen")
            return
        display_name = key_name.replace("_", " ").title()
        self.active_key_label.setText(f"Actieve sleutel: {display_name}")

    def show_key_conflict(self, current_key, ai_label, confidence):
        current_name = current_key.replace("_", " ").title()
        self.conflict_label.setText(
            f"AI voorspelt <b>{html.escape(str(ai_label))}</b> ({confidence:.1f}%), "
            f"maar de actieve sleutel is <b>{html.escape(current_name)}</b>."
        )
        self.conflict_box.show()

    def clear_key_conflict(self):
        self.conflict_box.hide()

    def _show_enlarged_image(self, image_path):
        """Open de gekozen determinatiefoto groter in een apart venster."""
        pixmap = QPixmap(image_path)
        if pixmap.isNull():
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Determinatiefoto")
        dialog.setModal(True)
        dialog.resize(900, 700)

        layout = QVBoxLayout(dialog)
        image_label = QLabel()
        image_label.setAlignment(Qt.AlignCenter)
        image_label.setMinimumSize(200, 150)
        image_label.setPixmap(
            pixmap.scaled(
                860, 610,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
        )
        layout.addWidget(image_label)

        close_button = QPushButton("Sluiten")
        close_button.setMinimumHeight(36)
        close_button.clicked.connect(dialog.accept)
        layout.addWidget(close_button)
        dialog.exec()

    def set_options(self, options, callback):
        # Verwijder de volledige antwoordrijen van de vorige determinatiestap.
        for row_widget in self.option_rows:
            self.key_layout.removeWidget(row_widget)
            row_widget.setParent(None)
            row_widget.deleteLater()
        self.option_rows.clear()
        self.option_buttons.clear()

        if not options:
            return

        for key, value in options.items():
            label = str(value.get("tekst", "")).strip()

            # Eén antwoordkaart: tekst bovenaan, thumbnails eronder.
            row_widget = QFrame()
            row_layout = QVBoxLayout(row_widget)
            row_layout.setContentsMargins(0, 4, 0, 4)
            row_layout.setSpacing(5)

            button = WrappedPushButton(label)
            button.setMinimumHeight(54)
            button.clicked.connect(partial(callback, key))
            row_layout.addWidget(button)
            self.option_buttons.append(button)

            # Toon alle geldige foto's in een rij onder de antwoordtekst.
            image_paths = value.get("afbeeldingen", [])
            if isinstance(image_paths, str):
                image_paths = [image_paths] if image_paths else []

            if image_paths:
                thumbnails_widget = QWidget()
                thumbnails_layout = QHBoxLayout(thumbnails_widget)
                thumbnails_layout.setContentsMargins(0, 0, 0, 0)
                thumbnails_layout.setSpacing(6)

                for image_path in image_paths:
                    pixmap = QPixmap(image_path)
                    if pixmap.isNull():
                        continue
                    image_button = QPushButton()
                    image_button.setToolTip("Klik om deze afbeelding te vergroten")
                    image_button.setFixedSize(88, 74)
                    image_button.setIconSize(QSize(80, 66))
                    image_button.setIcon(pixmap)
                    image_button.clicked.connect(
                        partial(self._show_enlarged_image, image_path)
                    )
                    thumbnails_layout.addWidget(image_button)

                if thumbnails_layout.count() > 0:
                    thumbnails_layout.addStretch(1)
                    row_layout.addWidget(thumbnails_widget)

            self.key_layout.addWidget(row_widget)
            self.option_rows.append(row_widget)

    def set_result(self, text):
        self.result_label.setText(str(text))
        self._has_result = bool(text) and not str(text).startswith("⚠") and "Nog geen resultaat" not in str(text)
        self._update_save_state()

    def set_count(self, count):
        self.count_label.setText(str(count))
        self._pending_count = max(0, int(count))
        if self._pending_count:
            self.pending_count_label.setText(
                f"{self._pending_count} exemplaar{'en' if self._pending_count != 1 else ''} klaar om op te slaan"
            )
        else:
            self.pending_count_label.setText("Tel exemplaren om klaar te zetten")
        self._update_save_state()

    def _update_save_state(self):
        if not hasattr(self, "save_button"):
            return
        ready = self._has_result and self._pending_count > 0
        self.save_button.setEnabled(ready)
        self.extra_photo_button.setEnabled(self._has_result)
        self.save_button.setText(
            f"💾 Waarneming opslaan · {self._pending_count}"
            if ready else "💾 Waarneming opslaan"
        )

    def set_extra_photo_count(self, count):
        count = max(0, int(count))
        if count:
            photo_word = "extra foto" if count == 1 else "extra foto's"
            self.extra_photo_status_label.setText(
                f"{count} {photo_word} klaar voor deze waarneming"
            )
        else:
            self.extra_photo_status_label.setText("Geen extra foto's klaar")
