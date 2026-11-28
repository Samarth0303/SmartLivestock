
from pathlib import Path
from collections import defaultdict, Counter
from PIL import Image
import hashlib

ROOT = Path(__file__).resolve().parents[2]
PRIMARY = ROOT / "Dataset" / "Cows datasets"

EXTERNAL = {
    ROOT / "Dataset" / "healthycows": "healthy",
    ROOT / "Dataset" / "lumpycows": "lumpy",
}

EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def image_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    # Map each exact image hash to all labels in the primary dataset.
    primary_labels = defaultdict(set)
    primary_paths = defaultdict(list)

    print("Indexing the original three-class dataset...")

    for folder in PRIMARY.iterdir():
        if not folder.is_dir():
            continue

        label = folder.name

        for path in folder.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in EXTENSIONS:
                continue

            try:
                with Image.open(path) as image:
                    image.verify()

                digest = image_hash(path)
                primary_labels[digest].add(label)
                primary_paths[digest].append(path)

            except Exception:
                print("Skipping unreadable primary image:", path)

    counts = Counter()
    examples = []

    # Check whether external labels agree with the primary dataset.
    print("\nChecking external dataset labels...")

    external_seen = set()

    for folder, external_label in EXTERNAL.items():
        if not folder.is_dir():
            print("Missing external folder:", folder)
            continue

        for path in folder.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in EXTENSIONS:
                continue

            try:
                with Image.open(path) as image:
                    image.verify()

                digest = image_hash(path)

            except Exception:
                counts["unreadable_external"] += 1
                continue

            if digest in external_seen:
                counts["external_duplicate"] += 1
                continue

            external_seen.add(digest)

            if digest not in primary_labels:
                counts[f"unique_{external_label}"] += 1
                continue

            existing_labels = primary_labels[digest]

            if len(existing_labels) > 1:
                counts["primary_ambiguous_duplicate"] += 1
            elif external_label in existing_labels:
                counts["same_label_duplicate"] += 1
            else:
                counts["conflicting_label_duplicate"] += 1

                if len(examples) < 20:
                    examples.append(
                        (path, external_label, existing_labels,
                         primary_paths[digest])
                    )

    print("\n" + "=" * 55)
    print("CROSS-DATASET AUDIT RESULTS")
    print("=" * 55)

    for name, count in sorted(counts.items()):
        print(f"{name}: {count}")

    if examples:
        print("\nExamples of identical images with conflicting labels:")
        for external_path, external_label, labels, original_paths in examples:
            print("\nExternal:", external_path)
            print("External label:", external_label)
            print("Original label(s):", sorted(labels))

            for original_path in original_paths:
                print("Original file:", original_path)

    print("\nAudit complete. No images were modified or deleted.")


if __name__ == "__main__":
    main()
