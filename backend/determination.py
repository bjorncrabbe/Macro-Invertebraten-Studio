import csv
import os

from config import DETERMINATION_PATH

class DeterminationEngine:

    def __init__(self):

        self.database = {}

        self.current_step = "stap_1"

        self.result = None
        # Bewaar de stap vóór elke geldige keuze, zodat teruggaan mogelijk is.
        self.history = []
        self.image_base_path = None

        print(self.database)

    def load(self, key_name):

        path = None

        # Zoek de sleutel in de determination-map
        for root, dirs, files in os.walk(DETERMINATION_PATH):

            for file in files:

                if file.lower() == f"{key_name.lower()}.csv":
                    path = os.path.join(root, file)
                    break

            if path is not None:
                break

        if path is None:
            raise FileNotFoundError(
                f"Sleutelbestand niet gevonden: {key_name}.csv"
            )

        self.database.clear()
        self.image_base_path = os.path.dirname(path)
        self.current_step = "stap_1"
        self.result = None
        self.history = []

        with open(
                path,
                newline="",
                encoding="utf-8-sig"
        ) as file:

            reader = csv.DictReader(
                file,
                delimiter=";"
            )

            for row in reader:

                step = row["ID"]
                option = row["OPTIE"]

                if step not in self.database:
                    self.database[step] = {}

                self.database[step][option] = {

                    "tekst": row["TEKST"],
                    # Optionele fotoverwijzing, relatief aan de map van de CSV.
                    "afbeeldingen": self._resolve_image_paths(row.get("AFBEELDING", "")),

                    "next": (
                        None
                        if row["VOLGENDE"] == ""
                        else row["VOLGENDE"]
                    ),

                    "result": (
                        None
                        if row["RESULTAAT"] == ""
                        else row["RESULTAAT"]
                    )
                }
    def _resolve_image_paths(self, image_paths):
        """Lees één of meer bestaande afbeeldingspaden uit een CSV-cel."""
        if not image_paths or not self.image_base_path:
            return []

        resolved_paths = []
        # Meerdere paden in AFBEELDING worden gescheiden door |.
        for image_path in str(image_paths).split("|"):
            image_path = image_path.strip()
            if not image_path:
                continue
            # Zowel / als \\ in CSV-verwijzingen ondersteunen.
            image_path = image_path.replace("\\\\", os.sep).replace("/", os.sep)
            resolved = os.path.normpath(
                os.path.join(self.image_base_path, image_path)
            )
            if os.path.isfile(resolved):
                resolved_paths.append(resolved)
        return resolved_paths

    def get_options(self):



        if self.current_step not in self.database:

            return None

        return self.database[self.current_step]

    def answer(self, option):

        options = self.get_options()

        if options is None:
            return False

        if option not in options:
            return False

        keuze = options[option]

        # Ook een keuze die meteen een resultaat oplevert, moet ongedaan
        # gemaakt kunnen worden. Daarom bewaren we de huidige stap altijd.
        self.history.append(self.current_step)

        if keuze["result"] is not None:

            self.result = keuze["result"]

            return True

        self.current_step = keuze["next"]

        return False

    def go_back(self):
        """Ga één stap terug in de actieve determinatiesleutel."""
        if not self.history:
            return False

        self.current_step = self.history.pop()
        self.result = None
        return True

    def reset(self):
        """Reset de determinatiesleutel."""

        self.current_step = "stap_1"
        self.result = None
        self.history = []

    def get_result(self):
        """Geef het huidige resultaat terug."""

        return self.result

    def is_finished(self):
        """Controleer of de determinatie voltooid is."""

        return self.result is not None

    def available_keys(self):
        """Geeft alle beschikbare determinatiesleutels terug."""

        keys = []

        for root, dirs, files in os.walk(DETERMINATION_PATH):

            for file in files:

                if file.lower().endswith(".csv"):
                    key_name = os.path.splitext(file)[0]

                    keys.append(key_name)

        return sorted(keys)

    def get_key_variants(self, key_name):
        """Geeft de beschikbare varianten van een determinatiesleutel terug."""

        variants = []

        prefix = key_name.lower() + "_"

        for key in self.available_keys():

            if key.lower().startswith(prefix):
                variant = key[len(key_name) + 1:]

                variants.append({
                    "key": key,
                    "stage": variant
                })

        return sorted(
            variants,
            key=lambda x: x["stage"].lower()
        )
if __name__ == "__main__":

    engine = DeterminationEngine()

    while not engine.is_finished():

        print(f"\n--- {engine.current_step} ---")

        opties = engine.get_options()

        for optie, gegevens in opties.items():
            print(f"{optie}: {gegevens['tekst']}")

        keuze = input("Maak een keuze (A/B): ").upper()

        if keuze not in opties:
            print("Ongeldige keuze.")
            continue

        engine.answer(keuze)

    print("\nResultaat:")
    print(engine.get_result())