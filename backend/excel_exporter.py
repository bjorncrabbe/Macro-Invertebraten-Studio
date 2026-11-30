"""Build the user's Excel overview from append-only per-sample CSV logs."""

from __future__ import annotations

import csv
import os
import tempfile
from collections import defaultdict
from datetime import datetime, time
import uuid

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill


DETAIL_HEADERS = [
    "Waarneming-ID",
    "Datum",
    "Tijd",
    "Meetpunt",
    "Operator",
    "Familie / sleutel",
    "Genus / determinatie",
    "Aantal",
    "AI-voorstel",
    "AI-zekerheid (%)",
    "AI-beoordeling",
    "AI-modelversie",
    "Foto's",
]

PHOTO_HEADERS = [
    "Waarneming-ID",
    "Datum",
    "Tijd",
    "Meetpunt",
    "Operator",
    "Familie / sleutel",
    "Genus / determinatie",
    "Type foto",
    "Bestandsnaam",
]

SUMMARY_HEADERS = [
    "Datum",
    "Meetpunt",
    "Operator",
    "Familie / sleutel",
    "Genus / determinatie",
    "Totaal aantal",
    "Registraties",
]

DATE_FORMATS = ("%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y")
HEADER_FILL = PatternFill("solid", fgColor="174A5B")
HEADER_FONT = Font(color="FFFFFF", bold=True)
TITLE_FONT = Font(size=16, bold=True, color="174A5B")
SUBTITLE_FONT = Font(italic=True, color="52636B")
ALTERNATE_ROW_FILL = PatternFill("solid", fgColor="F2F7F6")


class ExcelExporter:
    """Generate one filtered detail sheet and one taxon/meetpunt summary."""

    def __init__(
        self,
        data_folder: str,
        output_path: str,
        sample_name: str | None = None,
        year: int | None = None,
    ):
        self.data_folder = os.path.abspath(data_folder)
        self.output_path = os.path.abspath(output_path)
        self.sample_name = sample_name
        self.year = year

    def export(self) -> str:
        records = self._read_records()
        workbook = Workbook()
        overview = workbook.active
        overview.title = "Overzicht"
        details = workbook.create_sheet("Waarnemingen")
        photos = workbook.create_sheet("Foto's")
        now = datetime.now()
        breakdowns = [
            ("Per meetpunt", ("meetpunt",), ("Meetpunt",), "TotalsBySite"),
            ("Per datum", ("_date",), ("Datum",), "TotalsByDate"),
            ("Per operator", ("operator",), ("Operator",), "TotalsByOperator"),
            (
                "Per taxon",
                ("familie", "genus"),
                ("Familie / sleutel", "Genus / determinatie"),
                "TotalsByTaxon",
            ),
        ]
        for sheet_name, fields, labels, table_name in breakdowns:
            sheet = workbook.create_sheet(sheet_name)
            self._write_dimension_summary(
                sheet, records, fields, labels, table_name, now
            )

        self._write_overview(overview, records, now)
        self._write_details(details, records, now)
        self._write_photos(photos, records, now)

        os.makedirs(os.path.dirname(self.output_path), exist_ok=True)
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix="waarnemingen_",
                suffix=".xlsx",
                dir=os.path.dirname(self.output_path),
                delete=False,
            ) as temp_file:
                temp_path = temp_file.name

            workbook.save(temp_path)
            os.replace(temp_path, self.output_path)
        finally:
            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)

        return self.output_path

    def _read_records(self) -> list[dict]:
        records = []
        ignored_folders = {"determination", "screenshots", "logs"}

        for root, dirs, files in os.walk(self.data_folder):
            relative = os.path.relpath(root, self.data_folder)
            parts = [] if relative == "." else relative.split(os.sep)
            if parts and parts[0].casefold() in ignored_folders:
                dirs[:] = []
                continue
            dirs[:] = [name for name in dirs if name.casefold() not in ignored_folders]

            # Only per-sample observation logs are authoritative. The old
            # top-level Data/observations.csv file is not a sample log.
            if len(parts) != 1 or "observations.csv" not in files:
                continue

            sample_name = parts[0]
            if self.sample_name and sample_name.casefold() != self.sample_name.casefold():
                continue
            csv_path = os.path.join(root, "observations.csv")
            with open(csv_path, "r", newline="", encoding="utf-8-sig") as source:
                reader = csv.DictReader(source, delimiter=";")
                for raw in reader:
                    row = {str(key).strip(): (value or "").strip()
                           for key, value in raw.items() if key is not None}
                    genus = row.get("genus", "")
                    family = row.get("familie", "")
                    if not genus and not family:
                        continue

                    row["meetpunt"] = row.get("meetpunt") or sample_name
                    if not row.get("waarneming_id"):
                        stable_source = "|".join(
                            str(row.get(field, ""))
                            for field in ("datum", "tijd", "meetpunt", "operator", "familie", "genus", "aantal", "screenshot")
                        )
                        row["waarneming_id"] = str(uuid.uuid5(
                            uuid.NAMESPACE_URL,
                            f"{sample_name}|{reader.line_num - 1}|{stable_source}"
                        ))
                    row["_date"] = self._excel_date(row.get("datum", ""))
                    if self.year is not None and (
                        not isinstance(row["_date"], datetime)
                        or row["_date"].year != self.year
                    ):
                        continue
                    row["_time"] = self._excel_time(row.get("tijd", ""))
                    row["_count"] = self._number(row.get("aantal", ""), default=1)
                    row["_confidence"] = self._optional_number(
                        row.get("ai_confidence", "")
                    )
                    row["_photo_path"] = self._photo_path(
                        row["meetpunt"], row.get("screenshot", "")
                    )
                    row["_photo_paths"] = [row["_photo_path"]] if row["_photo_path"] else []
                    for extra_photo in row.get("extra_photos", "").split("|"):
                        extra_photo = extra_photo.strip()
                        if extra_photo:
                            row["_photo_paths"].append(
                                self._photo_path(row["meetpunt"], extra_photo)
                            )
                    records.append(row)

        records.sort(key=lambda row: (
            row.get("_date") if isinstance(row.get("_date"), datetime) else datetime.min,
            row.get("_time") if isinstance(row.get("_time"), time) else time.min,
            row.get("meetpunt", "").casefold(),
        ))
        return records

    def _photo_path(self, meetpunt: str, filename: str) -> str:
        if not filename:
            return ""
        sample_folder = os.path.join(self.data_folder, meetpunt)
        if os.path.isabs(filename):
            target = filename
        else:
            normalized = filename.replace("\\", "/")
            if normalized.casefold().startswith(f"{meetpunt.casefold()}/"):
                target = os.path.join(self.data_folder, *normalized.split("/"))
            elif normalized.casefold().startswith("screenshots/"):
                target = os.path.join(sample_folder, *normalized.split("/"))
            elif "/" in normalized:
                target = os.path.join(sample_folder, *normalized.split("/"))
            else:
                target = os.path.join(sample_folder, "screenshots", normalized)
        try:
            return os.path.relpath(target, os.path.dirname(self.output_path)).replace(os.sep, "/")
        except ValueError:
            return target

    def get_years(self) -> set[int]:
        """Return calendar years present in saved observation logs."""
        return {
            row["_date"].year
            for row in self._read_records()
            if isinstance(row.get("_date"), datetime)
        }

    @staticmethod
    def _excel_date(value: str):
        for date_format in DATE_FORMATS:
            try:
                return datetime.strptime(value, date_format)
            except ValueError:
                continue
        return value

    @staticmethod
    def _excel_time(value: str):
        for time_format in ("%H:%M:%S", "%H:%M"):
            try:
                return datetime.strptime(value, time_format).time()
            except ValueError:
                continue
        return value

    @staticmethod
    def _number(value: str, default=0):
        try:
            number = float(value)
        except (TypeError, ValueError):
            return default
        return int(number) if number.is_integer() else number

    @classmethod
    def _optional_number(cls, value: str):
        if not value:
            return None
        return cls._number(value, default=None)

    def _write_overview(self, sheet, records: list[dict], generated: datetime):
        sheet.merge_cells("A1:G1")
        sheet["A1"] = "Macro-Invertebraten Studio — waarnemingenoverzicht"
        sheet["A1"].font = TITLE_FONT
        sheet.merge_cells("A2:G2")
        sheet["A2"] = f"Bijgewerkt op {generated:%d-%m-%Y %H:%M}"
        sheet["A2"].font = SUBTITLE_FONT
        sheet["A3"] = "Totaal aantal"
        sheet["B3"] = sum(row["_count"] for row in records)
        sheet["C3"] = "Registraties"
        sheet["D3"] = len(records)
        for cell_ref in ("A3", "C3"):
            sheet[cell_ref].font = Font(bold=True, color="174A5B")

        for column, header in enumerate(SUMMARY_HEADERS, start=1):
            cell = sheet.cell(row=5, column=column, value=header)
            self._style_header(cell)

        totals = defaultdict(lambda: {"count": 0, "records": 0})
        for row in records:
            parsed_date = row.get("_date")
            date_key = (
                parsed_date.strftime("%Y-%m-%d")
                if isinstance(parsed_date, datetime)
                else str(parsed_date or "")
            )
            key = (
                date_key,
                row.get("meetpunt", ""),
                row.get("operator", ""),
                row.get("familie", ""),
                row.get("genus", ""),
            )
            totals[key]["count"] += row["_count"]
            totals[key]["records"] += 1

        for index, (key, values) in enumerate(
            sorted(totals.items(), key=lambda item: tuple(v.casefold() for v in item[0])),
            start=6,
        ):
            date_value = key[0]
            try:
                date_value = datetime.strptime(key[0], "%Y-%m-%d")
            except ValueError:
                pass
            summary_values = (date_value, *key[1:], values["count"], values["records"])
            for column, value in enumerate(summary_values, start=1):
                sheet.cell(row=index, column=column, value=value)
            sheet.cell(row=index, column=1).number_format = "dd-mm-yyyy"

        self._add_table(sheet, "SampleTaxaSummary", 5, len(SUMMARY_HEADERS), max(5, 5 + len(totals)))
        sheet.freeze_panes = "A6"
        sheet.sheet_view.showGridLines = False
        for column, width in zip("ABCDEFG", (14, 16, 14, 24, 28, 16, 16)):
            sheet.column_dimensions[column].width = width

    def _write_details(self, sheet, records: list[dict], generated: datetime):
        sheet.merge_cells("A1:M1")
        sheet["A1"] = "Alle opgeslagen waarnemingen"
        sheet["A1"].font = TITLE_FONT
        sheet.merge_cells("A2:M2")
        sheet["A2"] = f"Bijgewerkt op {generated:%d-%m-%Y %H:%M} · {len(records)} registraties"
        sheet["A2"].font = SUBTITLE_FONT

        for column, header in enumerate(DETAIL_HEADERS, start=1):
            cell = sheet.cell(row=5, column=column, value=header)
            self._style_header(cell)

        for index, row in enumerate(records, start=6):
            values = [
                row.get("waarneming_id", ""),
                row.get("_date", ""),
                row.get("_time", ""),
                row.get("meetpunt", ""),
                row.get("operator", ""),
                row.get("familie", ""),
                row.get("genus", ""),
                row.get("_count", 0),
                row.get("ai_label", ""),
                row.get("_confidence"),
                row.get("ai_review_status", ""),
                row.get("ai_model_version", ""),
                f"{len(row.get('_photo_paths', []))} foto's" if row.get("_photo_paths") else "",
            ]
            for column, value in enumerate(values, start=1):
                sheet.cell(row=index, column=column, value=value)

            sheet.cell(row=index, column=2).number_format = "dd-mm-yyyy"
            sheet.cell(row=index, column=3).number_format = "hh:mm:ss"
            sheet.cell(row=index, column=8).number_format = "0.##"
            sheet.cell(row=index, column=10).number_format = '0.0"%"'
            photo_cell = sheet.cell(row=index, column=13)
            photo_path = (row.get("_photo_paths") or [""])[0]
            if photo_path:
                photo_cell.hyperlink = photo_path
                photo_cell.style = "Hyperlink"

        self._add_table(sheet, "ObservationDetails", 5, len(DETAIL_HEADERS), max(5, 5 + len(records)))
        sheet.freeze_panes = "A6"
        sheet.sheet_view.showGridLines = False

        widths = (38, 14, 12, 16, 14, 24, 28, 12, 20, 18, 34, 18, 24)
        for index, width in enumerate(widths, start=1):
            sheet.column_dimensions[sheet.cell(row=5, column=index).column_letter].width = width

    def _write_photos(self, sheet, records: list[dict], generated: datetime):
        sheet.merge_cells("A1:I1")
        sheet["A1"] = "Foto's gekoppeld aan waarnemingen"
        sheet["A1"].font = TITLE_FONT
        sheet.merge_cells("A2:I2")
        photo_count = sum(len(row.get("_photo_paths", [])) for row in records)
        sheet["A2"] = f"Bijgewerkt op {generated:%d-%m-%Y %H:%M} · {photo_count} foto's"
        sheet["A2"].font = SUBTITLE_FONT
        for column, header in enumerate(PHOTO_HEADERS, start=1):
            self._style_header(sheet.cell(row=5, column=column, value=header))

        output_row = 6
        for row in records:
            for photo_index, photo_path in enumerate(row.get("_photo_paths", [])):
                values = [
                    row.get("waarneming_id", ""),
                    row.get("_date", ""),
                    row.get("_time", ""),
                    row.get("meetpunt", ""),
                    row.get("operator", ""),
                    row.get("familie", ""),
                    row.get("genus", ""),
                    "Hoofdfoto" if photo_index == 0 else "Extra foto",
                    os.path.basename(photo_path),
                ]
                for column, value in enumerate(values, start=1):
                    sheet.cell(row=output_row, column=column, value=value)
                sheet.cell(row=output_row, column=2).number_format = "dd-mm-yyyy"
                sheet.cell(row=output_row, column=3).number_format = "hh:mm:ss"
                photo_cell = sheet.cell(row=output_row, column=9)
                photo_cell.hyperlink = photo_path
                photo_cell.style = "Hyperlink"
                output_row += 1

        self._add_table(
            sheet, "ObservationPhotos", 5, len(PHOTO_HEADERS), max(5, output_row - 1)
        )
        sheet.freeze_panes = "A6"
        sheet.sheet_view.showGridLines = False
        for column, width in zip("ABCDEFGHI", (38, 14, 12, 16, 14, 24, 28, 16, 36)):
            sheet.column_dimensions[column].width = width

    def _write_dimension_summary(
        self,
        sheet,
        records: list[dict],
        fields: tuple[str, ...],
        labels: tuple[str, ...],
        table_name: str,
        generated: datetime,
    ):
        """Write one filterable total by date, site, operator, or taxon."""
        total_columns = len(fields) + 2
        last_column = sheet.cell(row=1, column=total_columns).column_letter
        sheet.merge_cells(f"A1:{last_column}1")
        sheet["A1"] = f"Totalen {sheet.title.casefold()}"
        sheet["A1"].font = TITLE_FONT
        sheet.merge_cells(f"A2:{last_column}2")
        sheet["A2"] = f"Bijgewerkt op {generated:%d-%m-%Y %H:%M}"
        sheet["A2"].font = SUBTITLE_FONT

        headers = (*labels, "Totaal aantal", "Registraties")
        for column, header in enumerate(headers, start=1):
            self._style_header(sheet.cell(row=4, column=column, value=header))

        totals = defaultdict(lambda: {"count": 0, "records": 0})
        for row in records:
            key = []
            for field in fields:
                value = row.get(field, "")
                if field == "_date" and isinstance(value, datetime):
                    value = value.strftime("%Y-%m-%d")
                key.append(str(value or ""))
            totals[tuple(key)]["count"] += row["_count"]
            totals[tuple(key)]["records"] += 1

        for index, (key, values) in enumerate(
            sorted(totals.items(), key=lambda item: tuple(v.casefold() for v in item[0])),
            start=5,
        ):
            output_values = list(key)
            if fields == ("_date",):
                try:
                    output_values[0] = datetime.strptime(key[0], "%Y-%m-%d")
                except ValueError:
                    pass
            output_values.extend((values["count"], values["records"]))
            for column, value in enumerate(output_values, start=1):
                sheet.cell(row=index, column=column, value=value)
            if fields == ("_date",):
                sheet.cell(row=index, column=1).number_format = "dd-mm-yyyy"

        self._add_table(
            sheet,
            table_name,
            4,
            total_columns,
            max(4, 4 + len(totals)),
        )
        sheet.freeze_panes = "A5"
        sheet.sheet_view.showGridLines = False
        for column in range(1, total_columns + 1):
            sheet.column_dimensions[
                sheet.cell(row=4, column=column).column_letter
            ].width = 24 if column <= len(fields) else 18

    @staticmethod
    def _style_header(cell):
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(vertical="center", wrap_text=True)

    @staticmethod
    def _add_table(sheet, name: str, header_row: int, columns: int, last_row: int):
        """Add a native worksheet filter without creating an Excel Table part.

        Header-only tables are not handled consistently by Excel, and Excel
        can discard the table/filter relationship during repair. A worksheet
        AutoFilter works for populated ranges and is omitted for empty sheets.
        """
        if last_row <= header_row:
            return

        last_column = sheet.cell(row=header_row, column=columns).column_letter
        sheet.auto_filter.ref = f"A{header_row}:{last_column}{last_row}"
        for row_index in range(header_row + 1, last_row + 1):
            if (row_index - header_row) % 2 == 0:
                for column_index in range(1, columns + 1):
                    sheet.cell(row=row_index, column=column_index).fill = ALTERNATE_ROW_FILL
