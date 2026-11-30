
from pathlib import Path
from collections import defaultdict
import csv

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "Tools" / "analysis" / "project_size_report.csv"

# Mappen die we afzonderlijk willen herkennen.
SKIP_DIRS = {".git", ".venv", "__pycache__", "dist_collegas_release_v4"}

sizes = defaultdict(int)
file_counts = defaultdict(int)
largest_files = []

for path in ROOT.rglob("*"):
    if not path.is_file():
        continue

    relative = path.relative_to(ROOT)

    # Negeer Git-inhoud, maar raak niets aan op schijf.
    if any(part in SKIP_DIRS for part in relative.parts):
        continue

    try:
        size = path.stat().st_size
    except OSError:
        continue

    category = relative.parts[0] if len(relative.parts) > 1 else "(root)"
    sizes[category] += size
    file_counts[category] += 1
    largest_files.append((size, str(relative)))

with REPORT.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f, delimiter=";")
    writer.writerow(["Categorie", "Aantal bestanden", "Grootte (MB)"])

    for category, size in sorted(
        sizes.items(), key=lambda item: item[1], reverse=True
    ):
        writer.writerow([
            category,
            file_counts[category],
            round(size / (1024 ** 2), 2)
        ])

print("\nGROOTSTE MAPPEN")
for category, size in sorted(
    sizes.items(), key=lambda item: item[1], reverse=True
):
    print(f"{size / (1024 ** 3):8.2f} GB  {category}")

print("\nGROOTSTE BESTANDEN")
for size, name in sorted(largest_files, reverse=True)[:30]:
    print(f"{size / (1024 ** 2):8.2f} MB  {name}")

print(f"\nRapport opgeslagen: {REPORT}")
