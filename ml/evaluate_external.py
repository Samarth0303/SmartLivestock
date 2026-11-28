
from pathlib import Path
from collections import defaultdict
import hashlib
import json

import numpy as np
import tensorflow as tf
from PIL import Image
from sklearn.metrics import classification_report, confusion_matrix

ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parents[1]

MODEL_PATH = ROOT / "saved_model" / "cow_disease_classifier.keras"
LABEL_PATH = ROOT / "saved_model" / "class_names.json"

PRIMARY_ROOT = PROJECT_ROOT / "Dataset" / "Cows datasets"
EXTERNAL_CLASSES = {
    PROJECT_ROOT / "Dataset" / "healthycows": "healthy",
    PROJECT_ROOT / "Dataset" / "lumpycows": "lumpy",
}

EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
IMAGE_SIZE = (224, 224)
BATCH_SIZE = 16


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    if not MODEL_PATH.is_file() or not LABEL_PATH.is_file():
        raise FileNotFoundError("Trained model or class labels not found.")

    with LABEL_PATH.open(encoding="utf-8") as file:
        class_names = json.load(file)

    # Identify exact image files already present in the primary dataset.
    print("Checking for duplicates from the training dataset...")
    primary_hashes = set()

    for path in PRIMARY_ROOT.rglob("*"):
        if path.is_file() and path.suffix.lower() in EXTENSIONS:
            try:
                primary_hashes.add(sha256(path))
            except OSError:
                pass

    # Collect external images and group identical files.
    groups = defaultdict(list)
    missing_folders = []

    for folder, label in EXTERNAL_CLASSES.items():
        if not folder.is_dir():
            missing_folders.append(str(folder))
            continue

        for path in folder.rglob("*"):
            if path.is_file() and path.suffix.lower() in EXTENSIONS:
                try:
                    with Image.open(path) as image:
                        image.verify()

                    digest = sha256(path)
                    groups[digest].append((path, label))
                except Exception:
                    print("Skipping unreadable image:", path)

    if missing_folders:
        raise FileNotFoundError(
            "Missing dataset folders:\n" + "\n".join(missing_folders)
        )

    samples = []
    skipped_primary = 0
    skipped_conflicts = 0
    skipped_repeats = 0

    for digest, occurrences in groups.items():
        if digest in primary_hashes:
            skipped_primary += len(occurrences)
            continue

        # Never evaluate identical images assigned conflicting labels.
        labels = {label for _, label in occurrences}
        if len(labels) > 1:
            skipped_conflicts += len(occurrences)
            continue

        # Use only one copy of an exact duplicate.
        samples.append(occurrences[0])
        skipped_repeats += len(occurrences) - 1

    if not samples:
        raise RuntimeError("No independent external images remain to evaluate.")

    print("Loading trained model...")
    model = tf.keras.models.load_model(MODEL_PATH)

    y_true = []
    y_pred = []
    class_to_index = {name: i for i, name in enumerate(class_names)}

    print(f"Evaluating {len(samples)} independent exact-file samples...")

    for start in range(0, len(samples), BATCH_SIZE):
        batch = samples[start:start + BATCH_SIZE]
        images = []
        labels = []

        for path, label in batch:
            with Image.open(path) as image:
                image = image.convert("RGB").resize(IMAGE_SIZE)
                images.append(np.asarray(image, dtype=np.float32))

            labels.append(class_to_index[label])

        scores = model.predict(np.stack(images), verbose=0)
        predictions = np.argmax(scores, axis=1)

        y_true.extend(labels)
        y_pred.extend(predictions.tolist())

        print(f"Processed {min(start + BATCH_SIZE, len(samples))}/{len(samples)}")

    indices = list(range(len(class_names)))

    print("\nSkipped because they match primary dataset:", skipped_primary)
    print("Skipped conflicting external duplicates:", skipped_conflicts)
    print("Skipped repeated same-class copies:", skipped_repeats)

    print("\nExternal dataset classification report:")
    print(classification_report(
        y_true,
        y_pred,
        labels=indices,
        target_names=class_names,
        digits=4,
        zero_division=0
    ))

    print("Confusion matrix (rows = actual, columns = predicted):")
    print(confusion_matrix(y_true, y_pred, labels=indices))

    accuracy = float(np.mean(np.array(y_true) == np.array(y_pred)))
    print(f"\nExternal evaluation accuracy: {accuracy:.4f} ({accuracy * 100:.2f}%)")

    results_path = ROOT / "saved_model" / "external_evaluation.json"
    with results_path.open("w", encoding="utf-8") as file:
        json.dump({
            "evaluated_images": len(samples),
            "class_names": class_names,
            "external_accuracy": accuracy,
            "skipped_primary_duplicates": skipped_primary,
            "skipped_conflicting_duplicates": skipped_conflicts,
            "skipped_repeated_copies": skipped_repeats,
            "confusion_matrix": confusion_matrix(
                y_true, y_pred, labels=indices
            ).tolist(),
        }, file, indent=2)

    print("\nSaved results to:", results_path)


if __name__ == "__main__":
    main()
