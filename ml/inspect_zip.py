
from pathlib import Path
from collections import Counter
from zipfile import ZipFile, BadZipFile

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ZIP_PATH = PROJECT_ROOT / "Dataset" / "archive (8).zip"

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

if not ZIP_PATH.is_file():
    raise FileNotFoundError(f"ZIP file not found: {ZIP_PATH}")

print("ZIP file:", ZIP_PATH)
print(f"Compressed size: {ZIP_PATH.stat().st_size / (1024**2):.1f} MB")

try:
    with ZipFile(ZIP_PATH, "r") as archive:
        entries = [
            entry for entry in archive.infolist()
            if not entry.is_dir()
        ]

        print("Total files:", len(entries))
        print(f"Uncompressed size: {sum(e.file_size for e in entries) / (1024**2):.1f} MB")

        image_entries = [
            entry for entry in entries
            if Path(entry.filename).suffix.lower() in IMAGE_EXTENSIONS
        ]

        print("Image files:", len(image_entries))

        # Count image files by their first folder component.
        first_level = Counter()
        second_level = Counter()

        for entry in image_entries:
            parts = Path(entry.filename).parts

            first = parts[0] if len(parts) > 1 else "[root]"
            first_level[first] += 1

            if len(parts) > 2:
                second_level[f"{parts[0]}/{parts[1]}"] += 1

        print("\nImages by top-level folder:")
        for name, count in first_level.most_common(30):
            print(f"  {name}: {count}")

        print("\nImages by second-level folder:")
        for name, count in second_level.most_common(50):
            print(f"  {name}: {count}")

        print("\nSample image paths:")
        for entry in image_entries[:20]:
            print(" ", entry.filename)

except BadZipFile:
    print("ERROR: This file is not a readable ZIP archive.")
