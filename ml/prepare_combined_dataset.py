
from pathlib import Path
from collections import defaultdict, Counter
from sklearn.model_selection import train_test_split
from PIL import Image
import hashlib
import shutil

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_ROOT = PROJECT_ROOT / "Dataset"
OUTPUT_ROOT = Path(__file__).resolve().parent / "data_split_v2"

EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
CLASSES = ["foot-and-mouth", "healthy", "lumpy"]
SEED = 42

SOURCES = [
    (DATASET_ROOT / "Cows datasets" / "foot-and-mouth", "foot-and-mouth"),
    (DATASET_ROOT / "Cows datasets" / "healthy", "healthy"),
    (DATASET_ROOT / "Cows datasets" / "lumpy", "lumpy"),
    (DATASET_ROOT / "healthycows", "healthy"),
    (DATASET_ROOT / "lumpycows", "lumpy"),
]

if OUTPUT_ROOT.exists():
    raise FileExistsError(
        f"{OUTPUT_ROOT} already exists. "
        "Inspect it before choosing another output folder."
    )


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


# Collect files by exact image content.
groups = defaultdict(list)
unreadable = 0

print("Scanning all image sources...")

for folder, label in SOURCES:
    if not folder.is_dir():
        raise FileNotFoundError(f"Missing source folder: {folder}")

    paths = [
        p for p in folder.rglob("*")
        if p.is_file() and p.suffix.lower() in EXTENSIONS
    ]

    print(f"{label}: scanning {len(paths)} files in {folder.name}")

    for path in paths:
        try:
            with Image.open(path) as image:
                image.verify()

            digest = sha256(path)
            groups[digest].append((label, path))

        except Exception as error:
            unreadable += 1
            print(f"Skipping unreadable image: {path} ({error})")


# Remove conflicting labels completely.
# Keep only one copy when identical images share the same label.
items = []
conflict_groups = 0
conflict_files = 0
duplicate_copies = 0

for occurrences in groups.values():
    labels = {label for label, _ in occurrences}

    if len(labels) > 1:
        conflict_groups += 1
        conflict_files += len(occurrences)

        print("\nConflicting image labels; excluding all copies:")
        for label, path in occurrences:
            print(f"  [{label}] {path}")
        continue

    # SOURCES lists the main dataset first, so prefer its copy.
    items.append(occurrences[0])
    duplicate_copies += len(occurrences) - 1


if not items:
    raise RuntimeError("No usable images remain after deduplication.")

counts = Counter(label for label, _ in items)

print("\nClean, unique image counts:")
for label in CLASSES:
    print(f"  {label}: {counts[label]}")

print("Total unique labelled images:", len(items))
print("Conflicting groups excluded:", conflict_groups)
print("Files excluded from conflicting groups:", conflict_files)
print("Extra same-label duplicate copies removed:", duplicate_copies)
print("Unreadable images skipped:", unreadable)


# Create stratified 70/15/15 splits.
# These splits are new; the original data_split remains untouched.
labels = [label for label, _ in items]

train_items, holdout_items = train_test_split(
    items,
    test_size=0.30,
    random_state=SEED,
    stratify=labels,
)

holdout_labels = [label for label, _ in holdout_items]

val_items, test_items = train_test_split(
    holdout_items,
    test_size=0.50,
    random_state=SEED,
    stratify=holdout_labels,
)

splits = {
    "train": train_items,
    "validation": val_items,
    "test": test_items,
}

print("\nCreating new split folders...")

try:
    for split_name, split_items in splits.items():
        for label in CLASSES:
            (OUTPUT_ROOT / split_name / label).mkdir(
                parents=True,
                exist_ok=True,
            )

        for index, (label, source) in enumerate(split_items):
            destination = (
                OUTPUT_ROOT
                / split_name
                / label
                / f"{index:05d}_{source.name}"
            )
            shutil.copy2(source, destination)

except Exception:
    print(
        "Preparation did not finish. Inspect partial output:",
        OUTPUT_ROOT,
    )
    raise


print("\n" + "=" * 55)
print("COMBINED DATASET PREPARED")
print("=" * 55)

for split_name, split_items in splits.items():
    split_counts = Counter(label for label, _ in split_items)
    print(f"\n{split_name.upper()}: {len(split_items)} images")
    for label in CLASSES:
        print(f"  {label}: {split_counts[label]}")

print("\nOutput:", OUTPUT_ROOT)
print("All original datasets remain unchanged.")
