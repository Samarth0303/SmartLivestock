
from pathlib import Path
import json
import numpy as np
import matplotlib.pyplot as plt
import tensorflow as tf

from tensorflow.keras import layers, models
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.utils.class_weight import compute_class_weight

# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data_split"
OUTPUT_DIR = ROOT / "saved_model"

IMAGE_SIZE = (224, 224)
BATCH_SIZE = 16
EPOCHS = 8
SEED = 42

tf.keras.utils.set_random_seed(SEED)

if not all((DATA_DIR / split).is_dir()
           for split in ["train", "validation", "test"]):
    raise FileNotFoundError(
        f"Dataset splits not found in {DATA_DIR}. "
        "Run prepare_dataset.py first."
    )

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# 2. LOAD DATASETS
# --------------------------------------------------

print("\nLoading image datasets...")

train_ds = tf.keras.utils.image_dataset_from_directory(
    str(DATA_DIR / "train"),
    image_size=IMAGE_SIZE,
    batch_size=BATCH_SIZE,
    label_mode="int",
    shuffle=True,
    seed=SEED
)

class_names = train_ds.class_names
print("\nClass order:", class_names)

val_ds = tf.keras.utils.image_dataset_from_directory(
    str(DATA_DIR / "validation"),
    image_size=IMAGE_SIZE,
    batch_size=BATCH_SIZE,
    label_mode="int",
    shuffle=False,
    class_names=class_names
)

test_ds = tf.keras.utils.image_dataset_from_directory(
    str(DATA_DIR / "test"),
    image_size=IMAGE_SIZE,
    batch_size=BATCH_SIZE,
    label_mode="int",
    shuffle=False,
    class_names=class_names
)

# Keep the pipeline memory-efficient for a CPU computer.
AUTOTUNE = tf.data.AUTOTUNE
train_ds = train_ds.prefetch(AUTOTUNE)
val_ds = val_ds.prefetch(AUTOTUNE)
test_ds = test_ds.prefetch(AUTOTUNE)

# Give less frequent classes additional weight during training.
train_counts = [
    sum(
        1 for p in (DATA_DIR / "train" / name).iterdir()
        if p.is_file()
    )
    for name in class_names
]

class_weights = compute_class_weight(
    class_weight="balanced",
    classes=np.arange(len(class_names)),
    y=np.concatenate([
        labels.numpy() for _, labels in train_ds
    ])
)

class_weight_dict = {
    i: float(class_weights[i])
    for i in range(len(class_names))
}

print("\nTraining image counts:")
for name, count in zip(class_names, train_counts):
    print(f"  {name}: {count}")

# --------------------------------------------------
# 3. CREATE THE MODEL
# --------------------------------------------------

print("\nLoading pretrained MobileNetV2...")

# ImageNet weights require an internet connection the first time.
base_model = tf.keras.applications.MobileNetV2(
    input_shape=(*IMAGE_SIZE, 3),
    include_top=False,
    weights="imagenet"
)

# Initially train only our new classification layers.
base_model.trainable = False

# Mild augmentation for training images only.
augmentation = models.Sequential([
    layers.RandomFlip("horizontal"),
    layers.RandomRotation(0.04),
    layers.RandomZoom(0.08),
], name="data_augmentation")

inputs = layers.Input(shape=(*IMAGE_SIZE, 3))

x = augmentation(inputs)

# MobileNetV2 expects pixels scaled to approximately [-1, 1].
x = layers.Rescaling(1.0 / 127.5, offset=-1)(x)

x = base_model(x, training=False)
x = layers.GlobalAveragePooling2D()(x)
x = layers.Dropout(0.25)(x)

outputs = layers.Dense(
    len(class_names),
    activation="softmax"
)(x)

model = models.Model(inputs, outputs)

model.compile(
    optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
    loss="sparse_categorical_crossentropy",
    metrics=["accuracy"]
)

model.summary()

# --------------------------------------------------
# 4. TRAIN AND SAVE THE BEST MODEL
# --------------------------------------------------

MODEL_PATH = OUTPUT_DIR / "cow_disease_classifier.keras"

callbacks = [
    tf.keras.callbacks.ModelCheckpoint(
        filepath=str(MODEL_PATH),
        monitor="val_loss",
        save_best_only=True,
        verbose=1
    ),
    tf.keras.callbacks.EarlyStopping(
        monitor="val_loss",
        patience=3,
        restore_best_weights=True,
        verbose=1
    ),
    tf.keras.callbacks.ReduceLROnPlateau(
        monitor="val_loss",
        factor=0.5,
        patience=2,
        min_lr=1e-6,
        verbose=1
    )
]

print("\nStarting training...")
print("Training may take some time on a CPU.")

history = model.fit(
    train_ds,
    validation_data=val_ds,
    epochs=EPOCHS,
    class_weight=class_weight_dict,
    callbacks=callbacks
)

# Load the best checkpoint based on validation loss.
model = tf.keras.models.load_model(MODEL_PATH)

# --------------------------------------------------
# 5. EVALUATE ON THE UNSEEN TEST SET
# --------------------------------------------------

print("\nEvaluating on the held-out test dataset...")

test_loss, test_accuracy = model.evaluate(
    test_ds,
    verbose=1
)

print(f"\nTest loss: {test_loss:.4f}")
print(f"Test accuracy: {test_accuracy:.4f}")

y_true = np.concatenate([
    labels.numpy() for _, labels in test_ds
])

probabilities = model.predict(test_ds, verbose=1)
y_pred = np.argmax(probabilities, axis=1)

print("\nClassification Report:")
report = classification_report(
    y_true,
    y_pred,
    labels=np.arange(len(class_names)),
    target_names=class_names,
    digits=4,
    zero_division=0
)

print(report)

print("Confusion Matrix:")
matrix = confusion_matrix(
    y_true,
    y_pred,
    labels=np.arange(len(class_names))
)
print(matrix)

# --------------------------------------------------
# 6. SAVE MODEL DETAILS AND RESULTS
# --------------------------------------------------

with (OUTPUT_DIR / "class_names.json").open(
    "w", encoding="utf-8"
) as file:
    json.dump(class_names, file, indent=2)

with (OUTPUT_DIR / "training_results.json").open(
    "w", encoding="utf-8"
) as file:
    json.dump({
        "test_loss": float(test_loss),
        "test_accuracy": float(test_accuracy),
        "class_names": class_names,
        "train_counts": dict(zip(class_names, train_counts)),
        "confusion_matrix": matrix.tolist(),
        "classification_report": classification_report(
            y_true,
            y_pred,
            labels=np.arange(len(class_names)),
            target_names=class_names,
            output_dict=True,
            zero_division=0
        )
    }, file, indent=2)

# Save a training graph.
plt.figure(figsize=(10, 4))

plt.subplot(1, 2, 1)
plt.plot(history.history["accuracy"], label="Training")
plt.plot(history.history["val_accuracy"], label="Validation")
plt.title("Model Accuracy")
plt.xlabel("Epoch")
plt.ylabel("Accuracy")
plt.legend()

plt.subplot(1, 2, 2)
plt.plot(history.history["loss"], label="Training")
plt.plot(history.history["val_loss"], label="Validation")
plt.title("Model Loss")
plt.xlabel("Epoch")
plt.ylabel("Loss")
plt.legend()

plt.tight_layout()
plt.savefig(OUTPUT_DIR / "training_history.png", dpi=150)
plt.close()

print("\nTraining complete.")
print("Saved model:", MODEL_PATH)
print("Class labels:", OUTPUT_DIR / "class_names.json")
print("Evaluation results:", OUTPUT_DIR / "training_results.json")
print("Training graph:", OUTPUT_DIR / "training_history.png")
