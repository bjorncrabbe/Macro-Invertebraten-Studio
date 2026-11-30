"""
Macro-Invertebraten Studio - near-duplicate photo audit
=======================================================
Scans the 13 dataset folders under:
C:\\Users\\B.crabbe\\Downloads\\training AI

This script is READ-ONLY for your image collection:
- does not rename, move, edit, or delete photos
- creates a report folder named dataset_near_duplicate_report
- groups visually similar images using perceptual hashes
- produces CSV reports and contact sheets for manual review

Install dependency in PowerShell:
    python -m pip install Pillow

Run:
    python .\analyze_near_duplicates.py

Notes:
- Similarity is only a candidate signal, not proof that two images are duplicates.
- Contact sheets should be reviewed before deciding whether to keep/remove anything.
"""

from collections import defaultdict
from pathlib import Path
import csv
import hashlib
import math
import re
import sys

try:
    from PIL import Image, ImageOps, ImageDraw
except ImportError:
    print("Pillow ontbreekt. Installeer het met:")
    print("python -m pip install Pillow")
    input("Druk op Enter om af te sluiten...")
    raise SystemExit(1)

ROOT = Path(r"C:\Users\B.crabbe\Downloads\training AI")
OUTPUT = ROOT / "dataset_near_duplicate_report"
IMAGE_EXTS = {
    ".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff",
    ".gif", ".jfif", ".avif"
}
HASH_SIZE = 8
# 0 = exact same perceptual hash; 5 = fairly similar; 8 = broader candidate net.
# Use a moderate threshold to avoid overwhelming false positives.
MAX_HAMMING_DISTANCE = 6
THUMB_SIZE = (180, 140)
SHEET_COLS = 5
SHEET_ROWS = 5
MAX_SHEETS_PER_GROUP = 2


def perceptual_hash(image):
    """Small DCT-free average hash. Robust to mild resizing/compression."""
    image = ImageOps.exif_transpose(image).convert("L").resize(
        (HASH_SIZE, HASH_SIZE), Image.Resampling.LANCZOS
    )
    pixels = list(image.getdata())
    avg = sum(pixels) / len(pixels)
    bits = 0
    for value in pixels:
        bits = (bits << 1) | (1 if value >= avg else 0)
    return bits


def hamming(a, b):
    return (a ^ b).bit_count()


def safe_name(text):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", text)[:80]


def write_csv(path, headers, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def get_class_name(path):
    relative = path.relative_to(ROOT)
    # Dataset names are the first-level folders; the repeated same-name inner
    # folder does not become a separate class.
    return relative.parts[0] if len(relative.parts) > 1 else "(root)"


def make_contact_sheet(group_id, paths, hash_map, out_dir):
    sheet_dir = out_dir / "contact_sheets"
    sheet_dir.mkdir(exist_ok=True)
    paths = paths[:SHEET_COLS * SHEET_ROWS * MAX_SHEETS_PER_GROUP]
    sheet_index = 0

    for start in range(0, len(paths), SHEET_COLS * SHEET_ROWS):
        batch = paths[start:start + SHEET_COLS * SHEET_ROWS]
        sheet_index += 1
        cell_w, cell_h = 220, 190
        sheet = Image.new(
            "RGB",
            (SHEET_COLS * cell_w, math.ceil(len(batch) / SHEET_COLS) * cell_h),
            "white"
        )
        draw = ImageDraw.Draw(sheet)

        for i, path in enumerate(batch):
            x = (i % SHEET_COLS) * cell_w
            y = (i // SHEET_COLS) * cell_h
            try:
                with Image.open(path) as im:
                    im = ImageOps.exif_transpose(im).convert("RGB")
                    im.thumbnail(THUMB_SIZE)
                    ix = x + (cell_w - im.width) // 2
                    iy = y + 4
                    sheet.paste(im, (ix, iy))
                rel = str(path.relative_to(ROOT))
                label = rel
                if len(label) > 35:
                    label = "..." + label[-32:]
                draw.text((x + 5, y + 148), label, fill="black")
                draw.text((x + 5, y + 165), f"class: {get_class_name(path)}", fill="black")
            except Exception as exc:
                draw.text((x + 5, y + 10), f"Could not open: {path.name}", fill="red")
        out_path = sheet_dir / f"group_{group_id:04d}_{sheet_index}.jpg"
        sheet.save(out_path, quality=90)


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

    records = []
    errors = []
    print(f"Gevonden afbeeldingen: {len(image_files)}")
    print("Perceptuele hashes berekenen...")

    for i, path in enumerate(image_files, start=1):
        try:
            with Image.open(path) as im:
                phash = perceptual_hash(im)
                width, height = im.size
            records.append({
                "path": path,
                "relative": str(path.relative_to(ROOT)),
                "class": get_class_name(path),
                "phash": phash,
                "width": width,
                "height": height,
                "sha256": None,
            })
        except Exception as exc:
            errors.append([str(path), repr(exc)])
        if i % 250 == 0 or i == len(image_files):
            print(f"  {i}/{len(image_files)}")

    # Exact duplicate hash values and near-similarity candidate pairs.
    print("Vergelijkbare beelden groeperen...")
    n = len(records)
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    # Compare only candidates with similar hash prefixes to avoid all-pairs O(n^2).
    # 16-bit buckets are used; neighbor buckets are also searched.
    buckets = defaultdict(list)
    pairs = []
    for i, rec in enumerate(records):
        h = rec["phash"]
        key = h >> 48
        candidates = []
        for k in (key, key - 1, key + 1):
            candidates.extend(buckets.get(k, []))
        for j in candidates:
            dist = hamming(h, records[j]["phash"])
            if dist <= MAX_HAMMING_DISTANCE:
                pairs.append((j, i, dist))
                union(j, i)
        buckets[key].append(i)
        if (i + 1) % 1000 == 0 or i + 1 == n:
            print(f"  Vergelijken: {i + 1}/{n}")

    groups = defaultdict(list)
    for i in range(n):
        groups[find(i)].append(i)
    candidate_groups = [members for members in groups.values() if len(members) > 1]
    candidate_groups.sort(key=lambda members: len(members), reverse=True)

    pair_rows = []
    for a, b, dist in pairs:
        ra, rb = records[a], records[b]
        pair_rows.append([
            dist,
            ra["class"],
            rb["class"],
            ra["relative"],
            rb["relative"],
        ])

    group_rows = []
    for gid, members in enumerate(candidate_groups, start=1):
        classes = sorted({records[i]["class"] for i in members})
        group_rows.append([
            gid,
            len(members),
            " | ".join(classes),
            "YES" if len(classes) > 1 else "NO",
            " | ".join(records[i]["relative"] for i in members),
        ])
        make_contact_sheet(
            gid, [records[i]["path"] for i in members], None, OUTPUT
        )

    write_csv(
        OUTPUT / "similar_image_pairs.csv",
        ["hamming_distance_0_exact_to_6_similar", "class_a", "class_b", "image_a", "image_b"],
        sorted(pair_rows, key=lambda row: row[0])
    )
    write_csv(
        OUTPUT / "similar_image_groups.csv",
        ["group_id", "number_of_images", "classes", "cross_class_group", "relative_paths"],
        group_rows
    )
    write_csv(
        OUTPUT / "image_inventory.csv",
        ["relative_path", "class", "width", "height", "average_hash_hex"],
        [
            [r["relative"], r["class"], r["width"], r["height"], f'{r["phash"]:016x}']
            for r in records
        ]
    )
    write_csv(OUTPUT / "errors.csv", ["path", "error"], errors)

    cross_class = sum(1 for members in candidate_groups if len({records[i]["class"] for i in members}) > 1)
    print("\nAnalyse voltooid.")
    print(f"Afbeeldingen verwerkt: {len(records)}")
    print(f"Afbeeldingen met leesfouten: {len(errors)}")
    print(f"Groepen met vergelijkbare beelden: {len(candidate_groups)}")
    print(f"Groepen die meerdere datasets raken: {cross_class}")
    print(f"Rapportmap: {OUTPUT}")
    print("\nBekijk de contact sheets handmatig; gelijkenis betekent niet automatisch dat een foto overbodig is.")
    input("Druk op Enter om af te sluiten...")


if __name__ == "__main__":
    main()
