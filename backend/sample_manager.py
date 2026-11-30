"""
sample_manager.py

Beheer van het huidige staal.
"""

from __future__ import annotations

import csv
import json
import os
import uuid
from datetime import datetime

from config import AI_MODEL_VERSION, DATA_FOLDER, OBSERVATIONS_XLSX


class SampleManager:

    def __init__(self):
        self.meetpunt = None
        self.locatie = None

        # Interne operator-ID
        self.operator_id = None

        # Weergave van de operator in de waarnemingen
        # Bijvoorbeeld: BC, TJ, SP
        self.operator_initials = None

        self.sample_folder = None
        self.csv_file = None
        self.session_file = None
        self.screenshots_folder = None

        self.observation_count = 0

        self.started = None
        self.status = "closed"
        self.last_export_error = None

    # --------------------------------------------------
    # Nieuw staal
    # --------------------------------------------------

    def create_sample(
        self,
        meetpunt,
        operator_id,
        operator_initials=None
    ):

        self.meetpunt = str(meetpunt).strip()
        self.operator_id = operator_id
        self.operator_initials = operator_initials

        self.sample_folder = os.path.join(
            DATA_FOLDER,
            self.meetpunt
        )

        self.csv_file = os.path.join(
            self.sample_folder,
            "observations.csv"
        )

        self.session_file = os.path.join(
            self.sample_folder,
            "session.json"
        )

        self.screenshots_folder = os.path.join(
            self.sample_folder,
            "screenshots"
        )

        # Hoofdmap van het staal
        os.makedirs(
            self.sample_folder,
            exist_ok=True
        )

        # Map voor screenshots
        os.makedirs(
            self.screenshots_folder,
            exist_ok=True
        )

        # Starttijd
        self.started = datetime.now()

        self.observation_count = 0

        self.status = "open"

        # Maak observations.csv aan
        self._create_observations_file()

        # Sessie opslaan
        self.save_session()

    # --------------------------------------------------
    # Bestaand staal openen
    # --------------------------------------------------

    def open_sample(self, meetpunt):

        self.meetpunt = str(meetpunt).strip()

        self.sample_folder = os.path.join(
            DATA_FOLDER,
            self.meetpunt
        )

        self.csv_file = os.path.join(
            self.sample_folder,
            "observations.csv"
        )

        self.session_file = os.path.join(
            self.sample_folder,
            "session.json"
        )

        self.screenshots_folder = os.path.join(
            self.sample_folder,
            "screenshots"
        )

        if not os.path.exists(self.session_file):
            return False

        # Zorg ervoor dat de screenshotmap bestaat
        os.makedirs(
            self.screenshots_folder,
            exist_ok=True
        )

        with open(
            self.session_file,
            "r",
            encoding="utf8"
        ) as file:

            data = json.load(file)

        self.meetpunt = data.get(
            "meetpunt",
            self.meetpunt
        )

        self.locatie = data.get(
            "locatie"
        )

        self.operator_id = data.get(
            "operator_id"
        )

        self.operator_initials = data.get(
            "operator_initials"
        )

        self.observation_count = data.get(
            "observation_count",
            0
        )

        self.status = data.get(
            "status",
            "open"
        )

        started = data.get(
            "started"
        )

        if started:
            self.started = datetime.fromisoformat(
                started
            )
        else:
            self.started = None

        # Oude stalen kunnen nog geen observations.csv hebben
        self._create_observations_file()

        return True

    # --------------------------------------------------
    # observations.csv aanmaken
    # --------------------------------------------------

    def _create_observations_file(self):

        if self.csv_file is None:
            return

        if os.path.exists(self.csv_file):
            return

        headers = [
            "datum",
            "tijd",
            "meetpunt",
            "operator",
            "familie",
            "genus",
            "aantal",
            "ai_label",
            "ai_confidence",
            "screenshot"
        ]

        with open(
            self.csv_file,
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as file:

            writer = csv.writer(
                file,
                delimiter=";"
            )

            writer.writerow(headers)

    # --------------------------------------------------
    # Bestaande CSV uitbreiden met telling
    # --------------------------------------------------

    def _ensure_count_column(self):
        """Voeg de kolom 'aantal' toe aan oudere CSV-bestanden."""
        if not self.csv_file or not os.path.exists(self.csv_file):
            return

        with open(self.csv_file, "r", newline="", encoding="utf-8-sig") as file:
            rows = list(csv.reader(file, delimiter=";"))

        if not rows:
            return

        headers = rows[0]
        if "aantal" in headers:
            return

        # Plaats 'aantal' direct na 'genus', zoals in de nieuwe bestandsindeling.
        try:
            insert_at = headers.index("genus") + 1
        except ValueError:
            insert_at = len(headers)
        headers.insert(insert_at, "aantal")

        for row in rows[1:]:
            row.insert(insert_at, "")

        temp_file = self.csv_file + ".tmp"
        with open(temp_file, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file, delimiter=";")
            writer.writerows(rows)
        os.replace(temp_file, self.csv_file)

    # --------------------------------------------------
    # Waarneming opslaan
    # --------------------------------------------------

    def save_observation(
        self,
        family,
        genus,
        count=0,
        ai_label=None,
        ai_confidence=None,
        ai_review_status="niet beoordeeld",
        extra_photos=None,
        screenshot=None
    ):
        """Append one observation event and refresh the consolidated workbook."""
        if self.sample_folder is None:
            raise RuntimeError("Er is geen actief staal.")
        if self.csv_file is None:
            raise RuntimeError("Geen CSV-bestand beschikbaar.")
        if not self.operator_initials:
            raise RuntimeError("Geen operatorinitialen beschikbaar.")

        self._ensure_count_column()
        now = datetime.now()
        headers = [
            "datum", "tijd", "meetpunt", "operator", "familie",
            "genus", "aantal", "waarneming_id", "ai_label", "ai_confidence",
            "ai_review_status", "ai_model_version", "screenshot", "extra_photos"
        ]
        existing_rows = []
        if os.path.exists(self.csv_file):
            with open(self.csv_file, "r", newline="", encoding="utf-8-sig") as file:
                reader = csv.DictReader(file, delimiter=";")
                if reader.fieldnames:
                    for row_index, raw in enumerate(reader, start=1):
                        row = {key: (value or "") for key, value in raw.items() if key is not None}
                        for header in headers:
                            row.setdefault(header, "")
                        row["meetpunt"] = row.get("meetpunt") or str(self.meetpunt)
                        if not row["waarneming_id"]:
                            stable_source = "|".join(
                                str(row.get(field, ""))
                                for field in ("datum", "tijd", "meetpunt", "operator", "familie", "genus", "aantal", "screenshot")
                            )
                            row["waarneming_id"] = str(uuid.uuid5(
                                uuid.NAMESPACE_URL,
                                f"{self.meetpunt}|{row_index}|{stable_source}"
                            ))
                        # Normaliseer herkenbare datums uit oudere CSV-bestanden.
                        date_value = row.get("datum", "").strip()
                        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y"):
                            try:
                                row["datum"] = datetime.strptime(date_value, fmt).strftime("%d-%m-%Y")
                                break
                            except ValueError:
                                continue
                        existing_rows.append(row)

        incoming_count = max(0, int(count or 0))
        # Keep one row per save event. The Excel overview groups these rows
        # for totals, while this log preserves date, operator and photo history.
        existing_rows.append({
            "datum": now.strftime("%d-%m-%Y"),
            "tijd": now.strftime("%H:%M:%S"),
            "meetpunt": str(self.meetpunt),
            "operator": str(self.operator_initials),
            "familie": str(family or ""),
            "genus": str(genus or ""),
            "aantal": str(incoming_count),
            "waarneming_id": str(uuid.uuid4()),
            "ai_label": str(ai_label or ""),
            "ai_confidence": "" if ai_confidence is None else str(ai_confidence),
            "ai_review_status": str(ai_review_status or "niet beoordeeld"),
            "ai_model_version": AI_MODEL_VERSION if ai_label else "",
            "screenshot": str(screenshot or ""),
            "extra_photos": "|".join(str(path) for path in (extra_photos or []))
        })

        # CSV heeft geen celopmaak zoals XLSX; dd-mm-jjjj is doorgaans herkenbaar
        # in Belgische Excel-instellingen. De gebruiker kan bij import ook datum DMY kiezen.
        temp_file = self.csv_file + ".tmp"
        with open(temp_file, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=headers, delimiter=";", extrasaction="ignore")
            writer.writeheader()
            writer.writerows(existing_rows)
        os.replace(temp_file, self.csv_file)
        self.increment_counter()

        # CSV is the durable sample log. If Excel is open or its refresh fails,
        # keep the saved observation and surface the report refresh problem.
        self.last_export_error = None
        try:
            self.export_overview()
        except Exception as error:
            self.last_export_error = str(error)

    def export_overview(self):
        """Refresh this meetpunt workbook and all annual total workbooks."""
        from backend.excel_exporter import ExcelExporter

        sample_path = os.path.join(
            self.sample_folder,
            f"waarnemingen_{self.meetpunt}.xlsx"
        )
        errors = []
        try:
            ExcelExporter(
                DATA_FOLDER, sample_path, sample_name=self.meetpunt
            ).export()
        except Exception as error:
            errors.append(f"Meetpuntbestand: {error}")

        try:
            self.export_yearly_overviews()
        except Exception as error:
            errors.append(f"Jaaroverzicht: {error}")

        if errors:
            raise RuntimeError("; ".join(errors))
        return sample_path

    def export_yearly_overviews(self):
        """Refresh one aggregate workbook for every calendar year in the logs."""
        from backend.excel_exporter import ExcelExporter

        source = ExcelExporter(DATA_FOLDER, OBSERVATIONS_XLSX)
        years = source.get_years()
        current_year = datetime.now().year
        years.add(current_year)
        current_year_path = None
        errors = []
        for year in sorted(years):
            output_path = os.path.join(
                DATA_FOLDER,
                f"waarnemingen_totaal_{year}.xlsx"
            )
            if year == current_year:
                current_year_path = output_path
            try:
                ExcelExporter(DATA_FOLDER, output_path, year=year).export()
            except Exception as error:
                errors.append(f"{year}: {error}")

        if errors:
            raise RuntimeError(" | ".join(errors))
        return current_year_path

    def export_total_overview(self):
        """Return the current year's total workbook after refreshing all years."""
        return self.export_yearly_overviews()

    # --------------------------------------------------
    # Sessie opslaan
    # --------------------------------------------------

    def save_session(self):

        if self.session_file is None:
            return

        data = {
            "meetpunt": self.meetpunt,
            "locatie": self.locatie,
            "operator_id": self.operator_id,
            "operator_initials": self.operator_initials,
            "started": (
                self.started.isoformat()
                if self.started
                else None
            ),
            "observation_count": self.observation_count,
            "status": self.status
        }

        with open(
            self.session_file,
            "w",
            encoding="utf8"
        ) as file:

            json.dump(
                data,
                file,
                indent=4,
                ensure_ascii=False
            )

    # --------------------------------------------------
    # Teller
    # --------------------------------------------------

    def increment_counter(self):

        self.observation_count += 1

        self.save_session()

    # --------------------------------------------------
    # Afsluiten
    # --------------------------------------------------

    def close_sample(self):

        self.status = "closed"

        self.save_session()
