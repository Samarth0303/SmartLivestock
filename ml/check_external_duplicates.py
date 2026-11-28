
from pathlib import Path
from collections import defaultdict
import hashlib

ROOT = Path(__file__).resolve().parents[2]

FOLDERS = {
    ROOT / "Dataset" / "healthycows": "healthy",
    ROOT / "Dataset" / "lumpycows": "lumpy",
}

EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


groups = defaultdict(list)

for folder, label in FOLDERS.items():
    for path in folder.rglob("*"):
        if path.is_file() and path.suffix.lower() in EXTENSIONS:
            try:
                groups[file_hash(path)].append((label, path))
            except OSError as error:
                print("Could not read:", path, error)

print("EXACT DUPLICATES IN THE TWO EXTERNAL FOLDERS")

found = False

for entries in groups.values():
    if len(entries) > 1:
        found = True
        labels = {label for label, _ in entries}

        print("\nLabels:", sorted(labels))
        print("Conflicting labels:", len(labels) > 1)

        for label, path in entries:
            print(f"  [{label}] {path}")

if not found:
    print("No exact duplicates found.")
