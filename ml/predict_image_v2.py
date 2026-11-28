
from pathlib import Path
import json
import sys

import numpy as np
import tensorflow as tf
from tensorflow.keras.utils import load_img, img_to_array

ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "saved_model_v2" / "cow_disease_classifier_v2.keras"
LABELS_PATH = ROOT / "saved_model_v2" / "class_names.json"

IMAGE_SIZE = (224, 224)

def main():
    if len(sys.argv) != 2:
        print(
            'Usage: python predict_image.py "full_path_to_image.jpg"'
        )
        raise SystemExit(1)

    image_path = Path(sys.argv[1])

    if not image_path.is_file():
        raise FileNotFoundError(
            f"Image not found: {image_path}"
        )

    if not MODEL_PATH.is_file() or not LABELS_PATH.is_file():
        raise FileNotFoundError(
            "Trained model or class_names.json is missing. "
            "Run train_model.py first."
        )

    with LABELS_PATH.open("r", encoding="utf-8") as file:
        class_names = json.load(file)

    print("Loading trained model...")
    model = tf.keras.models.load_model(MODEL_PATH)

    print("Preparing image...")
    image = load_img(
        image_path,
        target_size=IMAGE_SIZE,
        color_mode="rgb"
    )

    image_array = img_to_array(image)
    image_array = np.expand_dims(image_array, axis=0)

    print("Predicting...")
    scores = model.predict(image_array, verbose=0)[0]

    predicted_index = int(np.argmax(scores))
    predicted_class = class_names[predicted_index]

    print("\n" + "=" * 42)
    print("SMARTLIVESTOCK IMAGE SCREENING")
    print("=" * 42)
    print("Image:", image_path.name)
    print("Predicted category:", predicted_class)
    print("\nModel scores:")

    for name, score in zip(class_names, scores):
        print(f"  {name}: {score * 100:.2f}%")

    print("\nImportant:")
    print(
        "These scores are not calibrated probabilities or "
        "a veterinary diagnosis. Seek veterinary assessment "
        "if disease is suspected."
    )

if __name__ == "__main__":
    main()
