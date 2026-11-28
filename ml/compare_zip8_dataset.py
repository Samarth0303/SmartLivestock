
from pathlib import Path
from collections import defaultdict, Counter
from zipfile import ZipFile
import hashlib

ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "Dataset"
ZIP_PATH = DATASET / "archive (8).zip"

FOLDERS = {
    DATASET / "healthycows": "healthy",
    DATASET / "lumpycows": "lumpy",
}

EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def hash_file_stream(stream):
    digest = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(chunk)
    return digest.hexdigest()


print("Indexing extracted images...")

extracted = defaultdict(set)

for folder, label in FOLDERS.items():
    if not folder.is_dir():
        raise FileNotFoundError(f"Folder not found: {folder}")

    for path in folder.rglob("*"):
        if path.is_file() and path.suffix.lower() in EXTENSIONS:
            with path.open("rb") as file:
                digest = hash_file_stream(file)
            extracted[digest].add(label)

print("Unique hashes in extracted folders:", len(extracted))

zip_counts = Counter()
zip_hashes = defaultdict(set)
new_hashes = set()
matching_hashes = set()
conflicts = []

with ZipFile(ZIP_PATH, "r") as archive:
    for entry in archive.infolist():
        if entry.is_dir():
            continue

        path = Path(entry.filename)

        if path.suffix.lower() not in EXTENSIONS:
            continue

        # Expected labels: healthycows and lumpycows.
        parts = path.parts
        if len(parts) < 2 or parts[0] not in {"healthycows", "lumpycows"}:
            print("Unexpected ZIP path:", entry.filename)
            continue

        label = "healthy" if parts[0] == "healthycows" else "lumpy"
        zip_counts[label] += 1

        with archive.open(entry) as file:
            digest = hash_file_stream(file)

        zip_hashes[digest].add(label)

        if digest in extracted:
            matching_hashes.add(digest)

            if label not in extracted[digest]:
                conflicts.append(
                    (entry.filename, label, sorted(extracted[digest]))
                )
        else:
            new_hashes.add(digest)

print("\n" + "=" * 55)
print("ARCHIVE (8) COMPARISON RESULTS")
print("=" * 55)

print("ZIP image entries:", sum(zip_counts.values()))
print("ZIP class counts:", dict(zip_counts))
print("Exact image contents matching extracted folders:", len(matching_hashes))
print("New unique image contents in ZIP:", len(new_hashes))
print("Label conflicts across matching images:", len(conflicts))

if conflicts:
    print("\nFirst label conflicts:")
    for filename, zip_label, extracted_labels in conflicts[:20]:
        print("ZIP:", filename)
        print("ZIP label:", zip_label)
        print("Extracted label(s):", extracted_labels)
        print()

print("\nComparison finished. No files were modified.")
