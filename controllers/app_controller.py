"""
Macro-Invertebraten Studio v4.0
App Controller

Verbindt de GUI met de backend.
"""

from __future__ import annotations

from threading import Lock, Thread

from backend.camera import Camera
from backend.determination import DeterminationEngine
from backend.count_manager import CountManager
from backend.sample_manager import SampleManager
from backend.screenshot import ScreenshotManager
from backend.operators import OperatorManager


class AppController:

    def __init__(self):

        # -------------------------------
        # Backend modules
        # -------------------------------

        self.camera = Camera()
        self.ai = None
        self.ai_loading = False
        self.ai_load_error = None
        self._ai_load_lock = Lock()

        # Determinatiesleutel
        self.key = DeterminationEngine()

        # Tellingen
        self.counter = CountManager()

        # Huidig staal
        self.sample = SampleManager()

        # Screenshots
        self.screenshot = ScreenshotManager()

        # Operators
        self.operators = OperatorManager()

    # ==================================================
    # Camera
    # ==================================================

    def start_camera(self) -> bool:

        return self.camera.connect()

    def stop_camera(self) -> None:

        self.camera.disconnect()

    def get_frame(self):

        return self.camera.read()

    # ==================================================
    # AI
    # ==================================================

    def start_ai(self):
        """Load TensorFlow and the model without blocking the GUI thread."""
        with self._ai_load_lock:
            if self.ai_loading or self.ai_ready:
                return
            self.ai_loading = True
            self.ai_load_error = None

        Thread(
            target=self._load_ai,
            name="MacroStudio-AI-Loader",
            daemon=True
        ).start()

    def _load_ai(self):
        try:
            # Importing TensorFlow itself can take several seconds, so keep
            # this import inside the worker as well as loading the model there.
            from backend.ai_engine import AIEngine

            engine = AIEngine()
            self.ai = engine
            if not engine.loaded:
                self.ai_load_error = engine.load_error or "Onbekende laadfout."
        except Exception as error:
            self.ai_load_error = str(error)
        finally:
            self.ai_loading = False

    @property
    def ai_ready(self):
        return self.ai is not None and self.ai.loaded

    @property
    def ai_status_message(self):
        if self.ai_ready:
            return "AI actief"
        if self.ai_loading:
            return "AI-model wordt geladen…"
        if self.ai_load_error:
            return f"AI niet beschikbaar: {self.ai_load_error}"
        return "AI wordt gestart…"

    def predict(self, frame):

        if frame is None or not self.ai_ready:
            return None, 0.0

        return self.ai.predict_stable(frame)

    def get_ai_frame_error(self):
        if self.ai is None:
            return None
        return self.ai.last_frame_error

    def export_observations(self):
        return self.sample.export_overview()

    def export_total_observations(self):
        return self.sample.export_total_overview()

    # ==================================================
    # Determinatiesleutel
    # ==================================================

    def load_key(self, key_name):

        print(
            f"AppController.load_key({key_name})"
        )

        self.key.load(
            key_name
        )

        return True

    def get_options(self):

        return self.key.get_options()

    def choose(self, option: str):

        finished = self.key.answer(
            option
        )

        if finished:
            return True, self.key.get_result()

        return False, None

    def go_back(self):
        """Ga één stap terug in de determinatiesleutel."""
        return self.key.go_back()

    def reset_key(self):

        self.key.reset()

    def get_result(self):

        return self.key.get_result()

    def is_finished(self):

        return self.key.is_finished()

    # ==================================================
    # Sample
    # ==================================================

    def new_sample(
        self,
        meetpunt,
        operator_id
    ):

        operator = self.operators.get_by_id(
            operator_id
        )

        if operator is None:
            raise ValueError(
                "Operator niet gevonden."
            )

        self.sample.create_sample(
            meetpunt,
            operator_id,
            operator["initials"]
        )

    def open_sample(
        self,
        meetpunt
    ):

        result = self.sample.open_sample(
            meetpunt
        )

        if result and self.sample.operator_id is not None:

            operator = self.operators.get_by_id(
                self.sample.operator_id
            )

            if operator is not None:

                self.sample.operator_initials = (
                    operator["initials"]
                )

                self.sample.save_session()

        return result

    def get_current_sample(self):

        return self.sample

    # ==================================================
    # Waarneming opslaan
    # ==================================================

    def save_observation(
        self,
        frame,
        family,
        genus,
        count=0,
        ai_label=None,
        ai_confidence=None,
        ai_review_status="niet beoordeeld",
        extra_photos=None
    ):
        """
        Sla één volledige waarneming op.

        Er wordt een screenshot gemaakt in de map
        van het actieve staal en daarna wordt de
        waarneming als nieuwe regel toegevoegd aan observations.csv.

        Returns
        -------
        str
            De naam van het opgeslagen screenshot.
        """

        if self.sample.sample_folder is None:
            raise RuntimeError(
                "Er is geen actief staal."
            )

        if frame is None:
            raise RuntimeError(
                "Er is geen camerabeeld beschikbaar."
            )

        if not genus:
            raise RuntimeError(
                "Er is geen determinatieresultaat."
            )

        # ------------------------------------------
        # Screenshot opslaan
        # ------------------------------------------

        screenshot_filename = self.screenshot.save(
            frame,
            self.sample.screenshots_folder,
            prefix=f"{family}_{genus}",
        )

        # ------------------------------------------
        # Waarneming opslaan
        # ------------------------------------------

        self.sample.save_observation(
            family=family,
            genus=genus,
            count=count,
            ai_label=ai_label,
            ai_confidence=ai_confidence,
            ai_review_status=ai_review_status,
            extra_photos=extra_photos,
            screenshot=screenshot_filename
        )

        return screenshot_filename

    def save_extra_photo(self, frame, family, genus):
        """Save an extra, taxon-labelled photo to the active sample folder."""
        if self.sample.sample_folder is None or not self.sample.screenshots_folder:
            raise RuntimeError("Er is geen actief staal.")
        if frame is None:
            raise RuntimeError("Er is geen camerabeeld beschikbaar.")
        if not genus:
            raise RuntimeError("De determinatie is nog niet afgerond.")
        return self.screenshot.save(
            frame,
            self.sample.screenshots_folder,
            prefix=f"{family}_{genus}",
        )

    # ==================================================
    # Teller
    # ==================================================

    def add_count(
        self,
        family,
        genus,
        amount=1
    ):
        self.counter.add(
            family,
            genus,
            amount
        )

    def remove_count(
        self,
        family,
        genus,
        amount=1
    ):
        self.counter.remove(
            family,
            genus,
            amount
        )

    def get_counts(self):

        return self.counter.get_all()

    def get_total_count(self):

        return self.counter.get_total()

    def get_count(self, family, genus):
        """Geef de telling voor de opgegeven determinatie terug."""
        return self.counter.get_count(family, genus)

    # ==================================================
    # Determinatiesleutels
    # ==================================================

    def get_available_keys(self):

        return self.key.available_keys()

    def get_key_variants(
        self,
        key_name
    ):

        return self.key.get_key_variants(
            key_name
        )

    # ==================================================
    # AI labels
    # ==================================================

    def get_ai_labels(self):

        return self.ai.get_labels()
    def reset_count(self, family, genus):
        """Reset de sessietelling na het opslaan van een waarneming."""
        self.counter.reset_count(family, genus)
