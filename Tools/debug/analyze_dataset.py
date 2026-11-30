"""
Macro-Invertebraten Studio - read-only dataset audit
Scans the class folders in Downloads/training AI.
Does not rename, move, edit, or delete images.
Creates CSV reports in training AI/dataset_audit_report.
Requires Pillow only for future visual analysis; this first version uses stdlib.
"""

from collections import defaultdict
from pathlib import Path
import csv
import hashlib

ROOT = Path(r"C:\Users\B.crabbe\Downloads\training AI")
OUTPUT = ROOT / "dataset_audit_report"
IMAGE_EXTS = {
    ".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff",
    ".gif", ".jfif", ".avif"
}
CHUNK_SIZE = 1024 * 1024


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def write_csv(path, headers, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def main():
    if not ROOT.exists():
        print(f"Datasetmap niet gevonden:\n{ROOT}")
        print("Pas ROOT bovenaan dit script aan naar de juiste map.")
        input("Druk op Enter om af te sluiten...")
        return

    OUTPUT.mkdir(exist_ok=True)
    image_files = [
        p for p in ROOT.rglob("*")
        if p.is_file()
        and p.suffix.lower() in IMAGE_EXTS
        and OUTPUT not in p.parents
    ]

    counts = defaultdict(int)
    size_counts = defaultdict(int)
    extension_counts = defaultdict(int)
    hashes = defaultdict(list)
    inventory = []
    errors = []

    print(f"Gevonden afbeeldingsbestanden: {len(image_files)}")
    print("Bestanden controleren en exacte duplicaten zoeken...")

    for i, path in enumerate(image_files, start=1):
        try:
            relative = path.relative_to(ROOT)
            class_name = relative.parts[0] if len(relative.parts) > 1 else "(root)"
            counts[class_name] += 1
            size_counts[class_name] += path.stat().st_size
            extension_counts[path.suffix.lower()] += 1
            digest = sha256_file(path)
            hashes[digest].append(str(relative))
            inventory.append([
                str(relative), class_name, path.suffix.lower(),
                path.stat().st_size, digest
            ])
        except Exception as exc:
            errors.append([str(path), repr(exc)])

        if i % 250 == 0 or i == len(image_files):
            print(f"  {i}/{len(image_files)}")

    write_csv(
        OUTPUT / "class_summary.csv",
        ["dataset_folder", "image_count", "total_size_MB"],
        [
            [name, counts[name], round(size_counts[name] / (1024 * 1024), 2)]
            for name in sorted(counts)
        ]
    )
    write_csv(
        OUTPUT / "image_inventory.csv",
        ["relative_path", "dataset_folder", "extension", "size_bytes", "sha256"],
        inventory
    )

    duplicate_rows = []
    duplicate_groups = 0
    duplicate_files = 0
    for digest, paths in hashes.items():
        if len(paths) > 1:
            duplicate_groups += 1
            duplicate_files += len(paths)
            for path in paths:
                duplicate_rows.append([digest, len(paths), path])

    write_csv(
        OUTPUT / "exact_duplicates.csv",
        ["sha256", "number_of_copies", "relative_path"],
        duplicate_rows
    )
    write_csv(
        OUTPUT / "file_extensions.csv",
        ["extension", "count"],
        [[ext, extension_counts[ext]] for ext in sorted(extension_counts)]
    )
    write_csv(OUTPUT / "errors.csv", ["path", "error"], errors)

    print("\nAnalyse voltooid.")
    print(f"Totaal gevonden afbeeldingen: {len(image_files)}")
    print(f"Exacte duplicaatgroepen: {duplicate_groups}")
    print(f"Bestanden in duplicaatgroepen: {duplicate_files}")
    print(f"Rapportmap: {OUTPUT}")
    print("\nDeze versie vindt exacte kopieën, nog geen bijna-identieke foto's.")
    input("Druk op Enter om af te sluiten...")


if __name__ == "__main__":
    main()
