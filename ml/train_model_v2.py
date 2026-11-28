
from pathlib import Path
import json

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import tensorflow as tf

from tensorflow.keras import layers, models
from sklearn.metrics import classification_report, confusion_matrix

# --------------------------------------------------
# Configuration
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data_split_v2"
OUTPUT_DIR = ROOT / "saved_model_v2"

IMAGE_SIZE = (224, 224)
BATCH_SIZE = 16
EPOCHS = 8
SEED = 42

tf.keras.utils.set_random_seed(SEED)

for split in ["train", "validation", "test"]:
    if not (DATA_DIR / split).is_dir():
        raise FileNotFoundError(
            f"Missing {split} folder: {DATA_DIR / split}"
        )

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# Load training, validation, and test images
# --------------------------------------------------

print("Loading combined dataset...")

train_ds = tf.keras.utils.image_dataset_from_directory(
    str(DATA_DIR / "train"),
    image_size=IMAGE_SIZE,
    batch_size=BATCH_SIZE,
    label_mode="int",
    shuffle=True,
    seed=SEED,
)

class_names = train_ds.class_names
print("Class order:", class_names)

val_ds = tf.keras.utils.image_dataset_from_directory(
    str(DATA_DIR / "validation"),
    image_size=IMAGE_SIZE,
    batch_size=BATCH_SIZE,
    label_mode="int",
    shuffle=False,
    class_names=class_names,
)

test_ds = tf.keras.utils.image_dataset_from_directory(
    str(DATA_DIR / "test"),
    image_size=IMAGE_SIZE,
    batch_size=BATCH_SIZE,
    label_mode="int",
    shuffle=False,
    class_names=class_names,
)

autotune = tf.data.AUTOTUNE
train_ds = train_ds.prefetch(autotune)
val_ds = val_ds.prefetch(autotune)
test_ds = test_ds.prefetch(autotune)

# Calculate class weights to account for class imbalance.
counts = [
    sum(1 for p in (DATA_DIR / "train" / name).iterdir()
        if p.is_file())
    for name in class_names
]

total = sum(counts)
num_classes = len(class_names)

class_weights = {
    i: total / (num_classes * counts[i])
    for i in range(num_classes)
}

print("\nTraining class counts:")
for name, count in zip(class_names, counts):
    print(f"  {name}: {count}")

print("Class weights:", class_weights)

# --------------------------------------------------
# Build MobileNetV2 transfer-learning model
# --------------------------------------------------

print("\nLoading pretrained MobileNetV2...")

base_model = tf.keras.applications.MobileNetV2(
    input_shape=(*IMAGE_SIZE, 3),
    include_top=False,
    weights="imagenet",
)

# Train a new classification head first.
base_model.trainable = False

augmentation = models.Sequential([
    layers.RandomFlip("horizontal"),
    layers.RandomRotation(0.04),
    layers.RandomZoom(0.08),
], name="data_augmentation")

inputs = layers.Input(shape=(*IMAGE_SIZE, 3))
x = augmentation(inputs)

# MobileNetV2 input preprocessing: pixels in [-1, 1].
x = layers.Rescaling(1.0 / 127.5, offset=-1)(x)
x = base_model(x, training=False)
x = layers.GlobalAveragePooling2D()(x)
x = layers.Dropout(0.25)(x)
outputs = layers.Dense(num_classes, activation="softmax")(x)

model = models.Model(inputs, outputs)

model.compile(
    optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
    loss="sparse_categorical_crossentropy",
    metrics=["accuracy"],
)

model.summary()

# --------------------------------------------------
# Train and keep the best validation checkpoint
# --------------------------------------------------

model_path = OUTPUT_DIR / "cow_disease_classifier_v2.keras"

callbacks = [
    tf.keras.callbacks.ModelCheckpoint(
        str(model_path),
        monitor="val_loss",
        save_best_only=True,
        verbose=1,
    ),
    tf.keras.callbacks.EarlyStopping(
        monitor="val_loss",
        patience=3,
        restore_best_weights=True,
        verbose=1,
    ),
    tf.keras.callbacks.ReduceLROnPlateau(
        monitor="val_loss",
        factor=0.5,
        patience=2,
        min_lr=1e-6,
        verbose=1,
    ),
]

print("\nStarting Version 2 training...")
history = model.fit(
    train_ds,
    validation_data=val_ds,
    epochs=EPOCHS,
    class_weight=class_weights,
    callbacks=callbacks,
)

# Load the checkpoint with the best validation loss.
model = tf.keras.models.load_model(model_path)

# --------------------------------------------------
# Evaluate once on the held-out test split
# --------------------------------------------------

print("\nEvaluating Version 2 on the test split...")

test_loss, test_accuracy = model.evaluate(test_ds, verbose=1)

y_true = np.concatenate([
    labels.numpy() for _, labels in test_ds
])

scores = model.predict(test_ds, verbose=1)
y_pred = np.argmax(scores, axis=1)

report_text = classification_report(
    y_true,
    y_pred,
    labels=list(range(len(class_names))),
    target_names=class_names,
    digits=4,
    zero_division=0,
)

matrix = confusion_matrix(
    y_true,
    y_pred,
    labels=list(range(len(class_names))),
)

print(f"\nTest accuracy: {test_accuracy:.4f} ({test_accuracy * 100:.2f}%)")
print(f"Test loss: {test_loss:.4f}")
print("\nClassification report:")
print(report_text)
print("Confusion matrix (rows = actual, columns = predicted):")
print(matrix)

# --------------------------------------------------
# Save model labels, metrics, and graph
# --------------------------------------------------

with (OUTPUT_DIR / "class_names.json").open(
    "w", encoding="utf-8"
) as file:
    json.dump(class_names, file, indent=2)

report_dict = classification_report(
    y_true,
    y_pred,
    labels=list(range(len(class_names))),
    target_names=class_names,
    output_dict=True,
    zero_division=0,
)

results = {
    "model": "MobileNetV2 transfer learning",
    "image_size": list(IMAGE_SIZE),
    "batch_size": BATCH_SIZE,
    "epochs_requested": EPOCHS,
    "class_names": class_names,
    "training_counts": dict(zip(class_names, counts)),
    "test_loss": float(test_loss),
    "test_accuracy": float(test_accuracy),
    "confusion_matrix": matrix.tolist(),
    "classification_report": report_dict,
}

with (OUTPUT_DIR / "training_results.json").open(
    "w", encoding="utf-8"
) as file:
    json.dump(results, file, indent=2)

plt.figure(figsize=(10, 4))

plt.subplot(1, 2, 1)
plt.plot(history.history["accuracy"], label="Training")
plt.plot(history.history["val_accuracy"], label="Validation")
plt.title("Version 2 Accuracy")
plt.xlabel("Epoch")
plt.ylabel("Accuracy")
plt.legend()

plt.subplot(1, 2, 2)
plt.plot(history.history["loss"], label="Training")
plt.plot(history.history["val_loss"], label="Validation")
plt.title("Version 2 Loss")
plt.xlabel("Epoch")
plt.ylabel("Loss")
plt.legend()

plt.tight_layout()
plt.savefig(OUTPUT_DIR / "training_history.png", dpi=150)
plt.close()

print("\nVersion 2 training completed.")
print("Saved model:", model_path)
print("Results:", OUTPUT_DIR / "training_results.json")
print("Graph:", OUTPUT_DIR / "training_history.png")
