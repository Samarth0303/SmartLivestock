
from pathlib import Path
from collections import Counter
from zipfile import ZipFile
import hashlib

ROOT = Path(__file__).resolve().parents[2]
DATASET_ROOT = ROOT / "Dataset"
EXTRACTED = DATASET_ROOT / "Cows datasets"
ZIP_PATH = DATASET_ROOT / "archive (9).zip"

EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def hash_stream(stream):
    digest = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(chunk)
    return digest.hexdigest()


print("Hashing the extracted dataset...")
extracted_hashes = set()

for path in EXTRACTED.rglob("*"):
    if path.is_file() and path.suffix.lower() in EXTENSIONS:
        with path.open("rb") as file:
            extracted_hashes.add(hash_stream(file))

print("Unique extracted image hashes:", len(extracted_hashes))
print("\nComparing ZIP image contents...")

total = 0
matches = 0
new_hashes = set()
class_counts = Counter()
class_matches = Counter()

with ZipFile(ZIP_PATH, "r") as archive:
    for entry in archive.infolist():
        if entry.is_dir():
            continue

        path = Path(entry.filename)
        if path.suffix.lower() not in EXTENSIONS:
            continue

        total += 1
        label = path.parent.name
        class_counts[label] += 1

        with archive.open(entry) as file:
            digest = hash_stream(file)

        if digest in extracted_hashes:
            matches += 1
            class_matches[label] += 1
        else:
            new_hashes.add(digest)

print("\nRESULTS")
print("ZIP image entries:", total)
print("Exact matches in extracted dataset:", matches)
print("ZIP images with new, unique contents:", len(new_hashes))

print("\nClass counts:")
for label, count in sorted(class_counts.items()):
    print(f"  {label}: {count}")

print("\nExact matches by class:")
for label, count in sorted(class_matches.items()):
    print(f"  {label}: {count}")

print("\nNo source images were modified.")
