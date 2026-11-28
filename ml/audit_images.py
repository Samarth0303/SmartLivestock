
from pathlib import Path
from collections import Counter, defaultdict
from PIL import Image
import hashlib

# This script is inside dbms cp/ml/.
# Go up to VIT CODE APEX, then enter Dataset.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_ROOT = PROJECT_ROOT / "Dataset" / "Cows datasets"

CLASSES = ["foot-and-mouth", "healthy", "lumpy"]
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

if not DATASET_ROOT.is_dir():
    raise FileNotFoundError(
        f"Dataset folder not found: {DATASET_ROOT}"
    )

hash_locations = defaultdict(list)
valid_counts = Counter()
invalid_images = []

print("=" * 55)
print("SMARTLIVESTOCK IMAGE DATASET AUDIT")
print("=" * 55)
print("Dataset:", DATASET_ROOT)

for class_name in CLASSES:
    folder = DATASET_ROOT / class_name

    if not folder.is_dir():
        raise FileNotFoundError(
            f"Missing class folder: {folder}"
        )

    images = [
        p for p in folder.rglob("*")
        if p.is_file()
        and p.suffix.lower() in IMAGE_EXTENSIONS
    ]

    print(f"\nChecking {class_name}: {len(images)} images")

    for index, path in enumerate(images, 1):
        try:
            # Check whether the image can be opened.
            with Image.open(path) as img:
                img.verify()

            # Calculate a hash to find exact duplicate files.
            digest = hashlib.sha256()

            with path.open("rb") as file:
                for chunk in iter(
                    lambda: file.read(1024 * 1024), b""
                ):
                    digest.update(chunk)

            hash_locations[digest.hexdigest()].append(
                (class_name, path)
            )
            valid_counts[class_name] += 1

        except Exception as error:
            invalid_images.append(
                (class_name, path, str(error))
            )

        if index % 200 == 0:
            print(f"  Checked {index}/{len(images)}")

duplicate_groups = [
    locations
    for locations in hash_locations.values()
    if len(locations) > 1
]

same_class_duplicates = 0
cross_class_duplicates = 0

for locations in duplicate_groups:
    labels = {label for label, _ in locations}

    if len(labels) > 1:
        cross_class_duplicates += 1
    else:
        same_class_duplicates += 1

print("\n" + "=" * 55)
print("AUDIT RESULTS")
print("=" * 55)

print("\nReadable images:")
for class_name in CLASSES:
    print(f"  {class_name}: {valid_counts[class_name]}")

print(f"\nUnreadable images: {len(invalid_images)}")
print(f"Exact duplicate groups: {len(duplicate_groups)}")
print(f"Duplicates within one class: {same_class_duplicates}")
print(f"Duplicates across classes: {cross_class_duplicates}")

if invalid_images:
    print("\nFirst 10 unreadable images:")
    for label, path, error in invalid_images[:10]:
        print(f"  [{label}] {path} — {error}")

if cross_class_duplicates:
    print("\nWARNING: Identical files exist in different classes.")
    shown = 0

    for locations in duplicate_groups:
        if len({label for label, _ in locations}) > 1:
            for label, path in locations:
                print(f"  [{label}] {path}")

            shown += 1
            if shown >= 10:
                break

print("\nAudit complete. No files were modified or deleted.")
