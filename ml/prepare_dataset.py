
from pathlib import Path
from collections import defaultdict, Counter
from sklearn.model_selection import train_test_split
from PIL import Image
import hashlib
import shutil

# Automatically locate your project and dataset.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = PROJECT_ROOT / "Dataset" / "Cows datasets"
OUTPUT_ROOT = Path(__file__).resolve().parent / "data_split"

CLASSES = ["foot-and-mouth", "healthy", "lumpy"]
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
RANDOM_STATE = 42

if not SOURCE_ROOT.is_dir():
    raise FileNotFoundError(f"Dataset not found: {SOURCE_ROOT}")

# Never overwrite existing prepared data automatically.
if OUTPUT_ROOT.exists():
    raise FileExistsError(
        f"\nOutput already exists: {OUTPUT_ROOT}\n"
        "Inspect it before deciding whether to remove or rename it."
    )

# 1. Collect readable images and calculate file hashes.
hash_groups = defaultdict(list)

print("Scanning dataset and checking image files...")

for label in CLASSES:
    folder = SOURCE_ROOT / label

    if not folder.is_dir():
        raise FileNotFoundError(f"Missing class folder: {folder}")

    for path in folder.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in IMAGE_EXTENSIONS:
            continue

        try:
            with Image.open(path) as image:
                image.verify()

            digest = hashlib.sha256()
            with path.open("rb") as file:
                for chunk in iter(lambda: file.read(1024 * 1024), b""):
                    digest.update(chunk)

            hash_groups[digest.hexdigest()].append((path, label))

        except Exception as error:
            print(f"WARNING: Skipping unreadable image: {path}")
            print(f"         {error}")

# 2. Exclude all exact duplicate groups.
# If copies have different labels, exclude every copy.
# Same-label exact duplicates are also reduced to one copy.
items = []
excluded_conflicts = 0
excluded_repeats = 0

for occurrences in hash_groups.values():
    labels = {label for _, label in occurrences}

    if len(labels) > 1:
        excluded_conflicts += len(occurrences)
        print("\nConflicting duplicate excluded:")
        for path, label in occurrences:
            print(f"  {label}: {path}")
        continue

    # Retain only one copy of each exact image.
    items.append(occurrences[0])

    if len(occurrences) > 1:
        excluded_repeats += len(occurrences) - 1

if not items:
    raise RuntimeError("No usable images found.")

labels = [label for _, label in items]

# 3. Split: 70% train, 15% validation, 15% test.
train_items, holdout_items = train_test_split(
    items,
    test_size=0.30,
    random_state=RANDOM_STATE,
    stratify=labels,
)

holdout_labels = [label for _, label in holdout_items]

validation_items, test_items = train_test_split(
    holdout_items,
    test_size=0.50,
    random_state=RANDOM_STATE,
    stratify=holdout_labels,
)

splits = {
    "train": train_items,
    "validation": validation_items,
    "test": test_items,
}

# 4. Copy images into class-labelled folders.
# Source images are not moved, changed, or deleted.
print("\nCreating split folders...")

try:
    for split_name, split_items in splits.items():
        for label in CLASSES:
            (OUTPUT_ROOT / split_name / label).mkdir(
                parents=True, exist_ok=True
            )

        for index, (source, label) in enumerate(split_items):
            destination = (
                OUTPUT_ROOT
                / split_name
                / label
                / f"{index:05d}_{source.name}"
            )
            shutil.copy2(source, destination)

except Exception:
    print(
        "\nPreparation did not finish. Partial output remains at:",
        OUTPUT_ROOT,
    )
    print("Inspect the folder before retrying.")
    raise

# 5. Print counts.
print("\n" + "=" * 55)
print("DATASET PREPARATION COMPLETE")
print("=" * 55)
print("Excluded conflicting duplicate files:", excluded_conflicts)
print("Extra same-class duplicate copies excluded:", excluded_repeats)
print("Random seed:", RANDOM_STATE)

for split_name, split_items in splits.items():
    counts = Counter(label for _, label in split_items)
    print(f"\n{split_name.upper()}: {len(split_items)} images")
    for label in CLASSES:
        print(f"  {label}: {counts[label]}")

print("\nOutput directory:", OUTPUT_ROOT)
print("Original images were left unchanged.")
