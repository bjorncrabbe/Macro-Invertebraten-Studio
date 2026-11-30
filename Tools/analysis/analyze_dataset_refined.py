"""Macro-Invertebraten Studio - refined dataset audit.
No original images are changed or deleted.
Requires: python -m pip install Pillow
"""
from pathlib import Path
from collections import defaultdict
from itertools import combinations
import csv
from PIL import Image, ImageOps, ImageDraw

ROOT = Path(r"C:\Users\B.crabbe\Downloads\training AI")
OUT = ROOT / "dataset_refined_report"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
DHASH_MAX_DISTANCE = 4
THUMB_SIZE = (180, 150)


def sha256_file(path):
    import hashlib
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def dhash(path):
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im).convert("L").resize((9, 8), Image.Resampling.LANCZOS)
        px = list(im.getdata())
    bits = 0
    for y in range(8):
        row = y * 9
        for x in range(8):
            bits = (bits << 1) | (1 if px[row + x] > px[row + x + 1] else 0)
    return bits


def class_name(path):
    try:
        return path.relative_to(ROOT).parts[0]
    except Exception:
        return ""


def write_csv(path, headers, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=headers, delimiter=";")
        w.writeheader()
        w.writerows(rows)


def make_pair_sheets(pairs, out_dir):
    if not pairs:
        return
    pair_dir = out_dir / "contact_sheets"
    pair_dir.mkdir(parents=True, exist_ok=True)
    chunk_size = 20
    for start in range(0, len(pairs), chunk_size):
        batch = pairs[start:start + chunk_size]
        cell_w, cell_h = 380, 220
        sheet = Image.new("RGB", (cell_w * 2, cell_h * len(batch)), "white")
        draw = ImageDraw.Draw(sheet)
        for i, row in enumerate(batch):
            y = i * cell_h
            for col, key in enumerate(("path_a", "path_b")):
                p = Path(row[key])
                try:
                    with Image.open(p) as im:
                        im = ImageOps.exif_transpose(im).convert("RGB")
                        im.thumbnail(THUMB_SIZE)
                    x = col * cell_w
                    sheet.paste(im, (x, y + 24))
                    label = row["class_a"] if col == 0 else row["class_b"]
                    draw.text((x + 4, y + 4), f"afstand {row['distance']} | {label[:42]}", fill="black")
                    draw.text((x + 4, y + 178), p.name[:58], fill="black")
                    draw.text((x + 4, y + 195), str(p.parent)[-58:], fill="black")
                except Exception as e:
                    draw.text((col * cell_w + 4, y + 40), f"Kon afbeelding niet openen: {e}", fill="red")
        sheet.save(pair_dir / f"cross_class_pairs_{start+1:04d}_{start+len(batch):04d}.jpg", quality=88)


def main():
    if not ROOT.exists():
        print(f"FOUT: datasetmap niet gevonden: {ROOT}")
        print("Pas ROOT bovenaan het script aan naar de juiste map.")
        input("Druk op Enter om af te sluiten...")
        return

    OUT.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in ROOT.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTS and OUT not in p.parents)
    print(f"Afbeeldingen gevonden: {len(files)}")
    inventory, errors = [], []
    hashes, d_hashes = defaultdict(list), {}
    for n, p in enumerate(files, 1):
        try:
            digest = sha256_file(p)
            hashes[digest].append(p)
            dh = dhash(p)
            d_hashes[p] = dh
            inventory.append({"class": class_name(p), "path": str(p), "sha256": digest, "dhash_hex": f"{dh:016x}"})
        except Exception as e:
            errors.append({"path": str(p), "error": str(e)})
        if n % 500 == 0 or n == len(files):
            print(f"Verwerkt: {n}/{len(files)}")

    exact_rows = []
    for digest, paths in hashes.items():
        if len(paths) > 1:
            for a, b in combinations(paths, 2):
                exact_rows.append({"sha256": digest, "class_a": class_name(a), "class_b": class_name(b),
                                   "path_a": str(a), "path_b": str(b),
                                   "cross_class": class_name(a) != class_name(b)})

    # Index all 8-bit chunks. If two 64-bit hashes differ in <=4 bits,
    # at least one of the eight chunks must match exactly.
    buckets = defaultdict(set)
    for p, h in d_hashes.items():
        for shift in range(0, 64, 8):
            buckets[(shift, (h >> shift) & 0xff)].add(p)

    candidates = set()
    for p, h in d_hashes.items():
        nearby = set()
        for shift in range(0, 64, 8):
            nearby.update(buckets[(shift, (h >> shift) & 0xff)])
        for q in nearby:
            if str(p) < str(q):
                candidates.add((p, q))

    similar_rows = []
    for i, (a, b) in enumerate(candidates, 1):
        dist = (d_hashes[a] ^ d_hashes[b]).bit_count()
        if 0 < dist <= DHASH_MAX_DISTANCE:
            similar_rows.append({"distance": dist, "class_a": class_name(a), "class_b": class_name(b),
                                 "cross_class": class_name(a) != class_name(b),
                                 "path_a": str(a), "path_b": str(b)})
        if i % 100000 == 0:
            print(f"Kandidaatparen gecontroleerd: {i}/{len(candidates)}")

    similar_rows.sort(key=lambda r: (not r["cross_class"], r["distance"], r["class_a"], r["path_a"]))
    write_csv(OUT / "exact_duplicates_sha256.csv",
              ["sha256", "class_a", "class_b", "path_a", "path_b", "cross_class"], exact_rows)
    write_csv(OUT / "near_duplicate_candidates_dhash.csv",
              ["distance", "class_a", "class_b", "cross_class", "path_a", "path_b"], similar_rows)
    write_csv(OUT / "image_inventory.csv", ["class", "path", "sha256", "dhash_hex"], inventory)
    write_csv(OUT / "errors.csv", ["path", "error"], errors)

    cross = [r for r in similar_rows if r["cross_class"]]
    print("\nAnalyse voltooid.")
    print(f"Afbeeldingen verwerkt: {len(inventory)}")
    print(f"Leesfouten: {len(errors)}")
    print(f"Exacte duplicaatparen (SHA-256): {len(exact_rows)}")
    print(f"Bijna-identieke kandidaatparen (dHash-afstand 1-{DHASH_MAX_DISTANCE}): {len(similar_rows)}")
    print(f"Daarvan over verschillende datasets: {len(cross)}")
    print(f"Rapportmap: {OUT}")
    print("Contact sheets voor paren uit verschillende datasets worden gemaakt (maximaal 500 paren).")
    make_pair_sheets(cross[:500], OUT)
    print("Klaar. Er zijn geen originele afbeeldingen gewijzigd of verwijderd.")
    input("Druk op Enter om af te sluiten...")


if __name__ == "__main__":
    main()
