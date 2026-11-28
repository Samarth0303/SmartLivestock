"""
SmartLivestock Multi-Species Disease Image Inference Service & CLI Runner
Supports:
  1. Cows (v1 Livestock_Models_V1 or v2 saved_model_v2 fallback)
  2. Buffaloes (Livestock_Models_V1/Buffaloes)
  3. Goats (Livestock_Models_V1/Goats)
  4. Poultry (Livestock_Models_V1/Poultry)

Preprocessing rules:
  - Cow, Buffalo, Goat: MobileNetV2 preprocess_input on [0, 255] float32 pixels -> [-1, 1]
  - Poultry: Raw [0, 255] float32 pixels (model has internal Rescaling layer)
  - All models target 224x224 RGB images

Verification:
  - Cows: Two-stage with YOLOv8n (COCO class 19 = cow)
  - Other species / close-ups: Species-conditioned disease classification (unverified species)
"""

import sys
import os
import io
import json
import argparse
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse
from PIL import Image
import numpy as np

# Suppress noisy TF logs
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"

import tensorflow as tf
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input as mobilenet_preprocess

ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent.parent if ROOT.name == "ml" and ROOT.parent.name == "dbms cp" else ROOT.parent
MODELS_ROOT = Path(os.getenv("LIVESTOCK_MODELS_DIR", PROJECT_ROOT / "Livestock_Models_V1"))

LEGACY_COW_MODEL_PATH = ROOT / "saved_model_v2" / "cow_disease_classifier_v2.keras"
LEGACY_COW_LABELS_PATH = ROOT / "saved_model_v2" / "class_names.json"

IMAGE_SIZE = (224, 224)
YOLO_COW_CLASS_ID = 19
YOLO_COW_CONFIDENCE_THRESHOLD = 0.25

SUPPORTED_SPECIES = ["cow", "buffalo", "goat", "poultry"]

_YOLO_MODEL = None
_MODEL_REGISTRY = {}
_LABELS_REGISTRY = {}


def load_yolo_model():
    """Load YOLOv8n (COCO pretrained) for cow detection."""
    global _YOLO_MODEL
    if _YOLO_MODEL is None:
        from ultralytics import YOLO
        _YOLO_MODEL = YOLO("yolov8n.pt")
        print("[ML Service] YOLOv8n cow detector loaded.")
    return _YOLO_MODEL


def get_model_and_labels_paths(species: str, use_legacy_cow: bool = False):
    """Resolve model file and class_names.json for a given species."""
    norm_species = species.strip().lower()
    
    if norm_species == "cow":
        if use_legacy_cow or not (MODELS_ROOT / "Cows" / "model.keras").is_file():
            if LEGACY_COW_MODEL_PATH.is_file() and LEGACY_COW_LABELS_PATH.is_file():
                return LEGACY_COW_MODEL_PATH, LEGACY_COW_LABELS_PATH, "v2.0-MobileNetV2"
        # New model path
        m_path = MODELS_ROOT / "Cows" / "model.keras"
        l_path = MODELS_ROOT / "Cows" / "class_names.json"
        return m_path, l_path, "v1.0-LivestockModels-Cows"
        
    elif norm_species == "buffalo":
        m_path = MODELS_ROOT / "Buffaloes" / "model.keras"
        l_path = MODELS_ROOT / "Buffaloes" / "class_names.json"
        return m_path, l_path, "v1.0-LivestockModels-Buffaloes"
        
    elif norm_species == "goat":
        m_path = MODELS_ROOT / "Goats" / "model.keras"
        l_path = MODELS_ROOT / "Goats" / "class_names.json"
        return m_path, l_path, "v1.0-LivestockModels-Goats"
        
    elif norm_species == "poultry":
        m_path = MODELS_ROOT / "Poultry" / "model.keras"
        l_path = MODELS_ROOT / "Poultry" / "class_names.json"
        return m_path, l_path, "v1.0-LivestockModels-Poultry"
        
    else:
        raise ValueError(f"Unsupported species '{species}'. Supported: {SUPPORTED_SPECIES}")


def load_species_model_and_labels(species: str = "cow", use_legacy_cow: bool = False):
    """Load and cache the TensorFlow/Keras model and class names for a species."""
    global _MODEL_REGISTRY, _LABELS_REGISTRY
    norm_species = species.strip().lower()
    cache_key = f"{norm_species}_legacy" if (norm_species == "cow" and use_legacy_cow) else norm_species

    if cache_key in _MODEL_REGISTRY and cache_key in _LABELS_REGISTRY:
        return _MODEL_REGISTRY[cache_key], _LABELS_REGISTRY[cache_key], getattr(_MODEL_REGISTRY[cache_key], "_version_str", "v1.0")

    model_path, labels_path, version_str = get_model_and_labels_paths(norm_species, use_legacy_cow)

    if not model_path.is_file():
        raise FileNotFoundError(f"Model file not found at: {model_path}")
    if not labels_path.is_file():
        raise FileNotFoundError(f"Class names file not found at: {labels_path}")

    with labels_path.open("r", encoding="utf-8") as f:
        class_names = json.load(f)

    model = tf.keras.models.load_model(str(model_path))
    model._version_str = version_str

    _MODEL_REGISTRY[cache_key] = model
    _LABELS_REGISTRY[cache_key] = class_names
    print(f"[ML Service] Loaded model for '{species}' ({version_str}) with {len(class_names)} classes.")
    return model, class_names, version_str


# Keep backwards-compatible aliases for cow
def load_disease_model_and_labels():
    model, classes, _ = load_species_model_and_labels("cow", use_legacy_cow=True)
    return model, classes

def load_model_and_labels():
    return load_disease_model_and_labels()


def open_image(image_input):
    """Open image from file path, bytes, or PIL Image. Returns PIL.Image in RGB."""
    if isinstance(image_input, (str, Path)):
        img = Image.open(image_input)
    elif isinstance(image_input, bytes):
        img = Image.open(io.BytesIO(image_input))
    elif isinstance(image_input, Image.Image):
        img = image_input
    else:
        raise ValueError(f"Unsupported image input type: {type(image_input)}")
    if img.mode != "RGB":
        img = img.convert("RGB")
    return img


def preprocess_image_for_species(image_input, species: str = "cow", use_legacy_cow: bool = False):
    """
    Load and preprocess image based on species-specific model requirements:
    1. RGB format
    2. Resize to 224x224
    3. Convert to float32 numpy array
    4. Normalization contract:
       - Cows (legacy): Model contains internal Rescaling, float32 [0, 255] passed directly.
       - Cows (new), Buffaloes, Goats: Apply mobilenet_preprocess on float32 [0, 255] -> [-1, 1].
       - Poultry: Model contains internal Rescaling, raw float32 [0, 255] passed directly.
    """
    norm_species = species.strip().lower()
    img = open_image(image_input)
    img = img.resize(IMAGE_SIZE, Image.Resampling.BILINEAR)
    arr = np.array(img, dtype=np.float32)

    if norm_species == "cow" and use_legacy_cow:
        # Legacy cow classifier has built-in Rescaling
        pass
    elif norm_species == "poultry":
        # Poultry model has built-in Rescaling layer (scale=1/127.5, offset=-1)
        pass
    elif norm_species in ["cow", "buffalo", "goat"]:
        # MobileNetV2 preprocess_input
        arr = mobilenet_preprocess(arr)
    else:
        raise ValueError(f"Unsupported species '{species}' for preprocessing")

    arr = np.expand_dims(arr, axis=0)
    return arr


def preprocess_image(image_input):
    """Legacy helper for cow image preprocessing."""
    return preprocess_image_for_species(image_input, species="cow", use_legacy_cow=True)


def detect_cow(image_input):
    """
    Stage 1: Run YOLOv8n to detect whether the image contains a cow.
    Returns dict with detection details.
    """
    yolo = load_yolo_model()
    img = open_image(image_input)

    results = yolo.predict(source=img, conf=0.20, verbose=False)

    cow_detections = []
    all_detections = []

    for result in results:
        for box in result.boxes:
            cls_id = int(box.cls[0])
            conf = float(box.conf[0])
            cls_name = result.names.get(cls_id, f"class_{cls_id}")
            all_detections.append({
                "class_name": cls_name,
                "confidence": round(conf * 100.0, 2)
            })
            if cls_id == YOLO_COW_CLASS_ID and conf >= YOLO_COW_CONFIDENCE_THRESHOLD:
                cow_detections.append(conf)

    cow_detected = len(cow_detections) > 0
    best_cow_conf = round(max(cow_detections) * 100.0, 2) if cow_detections else 0.0

    return {
        "cow_detected": cow_detected,
        "cow_confidence": best_cow_conf,
        "cow_count": len(cow_detections),
        "all_detections": all_detections
    }


def run_disease_classification(image_input, species: str = "cow", use_legacy_cow: bool = False):
    """Run disease classification using the designated species model."""
    norm_species = species.strip().lower()
    model, class_names, version_str = load_species_model_and_labels(norm_species, use_legacy_cow)
    image_array = preprocess_image_for_species(image_input, norm_species, use_legacy_cow)

    raw_scores = model.predict(image_array, verbose=0)[0]
    predicted_idx = int(np.argmax(raw_scores))
    predicted_class = class_names[predicted_idx]
    confidence = round(float(raw_scores[predicted_idx]) * 100.0, 2)

    scores_dict = {}
    scores_pct = {}
    for name, score in zip(class_names, raw_scores):
        scores_dict[name] = round(float(score), 4)
        scores_pct[name] = round(float(score) * 100.0, 2)

    return {
        "predicted_class": predicted_class,
        "confidence": confidence,
        "scores": scores_dict,
        "scores_percentage": scores_pct,
        "model_version": version_str,
        "species": norm_species.capitalize()
    }


def run_inference(image_input, species: str = "cow", skip_cow_check: bool = False, use_legacy_cow: bool = False, image_mode: str = "whole_animal"):
    """
    Main multi-species inference pipeline.
    - If species is 'cow':
      - If image_mode == 'lesion_closeup' or skip_cow_check=True: Run disease classifier directly
        without requiring whole-cow detection. Set species_verified=False and cow_detected=False.
      - If image_mode == 'whole_animal': Run YOLO cow verification, then disease classifier.
    - If species is 'buffalo', 'goat', or 'poultry': YOLO cow verification does not apply.
      Run species-conditioned disease classification and flag species_verified as False.
    """
    norm_species = species.strip().lower()
    norm_mode = (image_mode or "whole_animal").strip().lower()
    if norm_species not in SUPPORTED_SPECIES:
        return {
            "status": "error",
            "message": f"Unsupported species '{species}'. Supported species are: Cow, Buffalo, Goat, Poultry."
        }

    is_closeup = (norm_mode == "lesion_closeup") or skip_cow_check
    cow_result = None

    if norm_species == "cow" and not is_closeup:
        try:
            cow_result = detect_cow(image_input)
        except Exception as e:
            sys.stderr.write(f"[ML Service] Cow detection failed: {e}\n")
            return {
                "status": "verification_unavailable",
                "cow_detected": False,
                "cow_confidence": 0.0,
                "cow_count": 0,
                "all_detections": [],
                "predicted_class": None,
                "confidence": 0.0,
                "scores": {},
                "scores_percentage": {},
                "model_version": "v2.0-MobileNetV2" if use_legacy_cow else "v1.0-LivestockModels-Cows",
                "species": "Cow",
                "image_mode": norm_mode,
                "message": "Livestock verification is temporarily unavailable. Unable to verify animal species in image."
            }

        if not cow_result.get("cow_detected", False):
            return {
                "status": "rejected",
                "cow_detected": False,
                "cow_confidence": 0.0,
                "cow_count": 0,
                "all_detections": cow_result.get("all_detections", []),
                "predicted_class": None,
                "confidence": 0.0,
                "scores": {},
                "scores_percentage": {},
                "model_version": "v2.0-MobileNetV2" if use_legacy_cow else "v1.0-LivestockModels-Cows",
                "species": "Cow",
                "image_mode": norm_mode,
                "message": "No cow detected in the uploaded image. Please upload a clear photo of a cow for disease screening, or select 'Skin / Lesion Close-up' mode if submitting a lesion photo."
            }

    # Run species disease classification
    try:
        disease_result = run_disease_classification(image_input, species=norm_species, use_legacy_cow=use_legacy_cow)
    except FileNotFoundError as fnf:
        return {
            "status": "error",
            "message": f"Model or class labels missing for species '{norm_species}': {fnf}"
        }
    except Exception as exc:
        return {
            "status": "error",
            "message": f"Classification failed for species '{norm_species}': {str(exc)}"
        }

    result = {
        "status": "success",
        "image_mode": norm_mode,
        **disease_result
    }

    if cow_result:
        result["cow_detected"] = True
        result["cow_confidence"] = cow_result.get("cow_confidence", 0.0)
        result["cow_count"] = cow_result.get("cow_count", 0)
        result["all_detections"] = cow_result.get("all_detections", [])
        result["species_verified"] = True
    else:
        # Non-cow, close-up lesion, or skipped verification
        result["cow_detected"] = False
        result["species_verified"] = False

    return result


class InferenceHTTPHandler(BaseHTTPRequestHandler):
    def _send_json(self, status_code, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path in ["/health", "/"]:
            # Check legacy cow model availability
            _, class_names, _ = load_species_model_and_labels("cow", use_legacy_cow=True)
            self._send_json(200, {
                "status": "ok",
                "service": "SmartLivestock Multi-Species ML Inference Service",
                "supported_species": SUPPORTED_SPECIES,
                "legacy_cow_classes": class_names,
                "input_size": list(IMAGE_SIZE),
                "pipeline": "multi-species: cow (two-stage) | buffalo, goat, poultry (species-conditioned)"
            })
        else:
            self._send_json(404, {"error": "Not Found"})

    def _extract_image_bytes(self, body):
        content_type = self.headers.get("Content-Type", "")
        if "multipart/form-data" in content_type and b"name=\"file\"" in body:
            parts = body.split(b"\r\n\r\n", 1)
            if len(parts) > 1:
                raw_data = parts[1]
                boundary_marker = body.split(b"\r\n")[0]
                raw_data = raw_data.split(boundary_marker)[0].rstrip(b"\r\n--")
                return raw_data
        return body

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        query_params = urllib.parse.parse_qs(parsed.query)

        valid_endpoints = ["/predict", "/api/predict", "/detect"]
        if parsed.path not in valid_endpoints:
            self._send_json(404, {"error": "Endpoint not found"})
            return

        try:
            content_length = int(self.headers.get("Content-Length", 0))
            if content_length <= 0:
                self._send_json(400, {"error": "Empty request body"})
                return

            body = self.rfile.read(content_length)
            image_bytes = self._extract_image_bytes(body)

            if parsed.path == "/detect":
                # Cow detection only
                result = detect_cow(image_bytes)
                self._send_json(200, result)
            else:
                species = query_params.get("species", ["cow"])[0]
                image_mode = query_params.get("image_mode", ["whole_animal"])[0]
                skip_cow_check = "skip_cow_check" in query_params or (image_mode.lower() == "lesion_closeup")
                use_legacy_cow = "use_legacy_cow" in query_params or (species.lower() == "cow" and "v2" in query_params)
                result = run_inference(image_bytes, species=species, skip_cow_check=skip_cow_check, use_legacy_cow=use_legacy_cow, image_mode=image_mode)
                self._send_json(200, result)
        except Exception as e:
            self._send_json(500, {"error": f"Inference failed: {str(e)}"})

    def log_message(self, format, *args):
        sys.stderr.write(f"[ML Service] {self.address_string()} - {format % args}\n")


def serve(host="127.0.0.1", port=8001):
    server_address = (host, port)
    httpd = HTTPServer(server_address, InferenceHTTPHandler)
    print(f"ML Inference Service listening on http://{host}:{port}")
    print("  Models will be lazy-loaded on first inference request.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down ML Inference Service...")
        httpd.server_close()


def main():
    parser = argparse.ArgumentParser(description="SmartLivestock Multi-Species ML Inference")
    parser.add_argument("--serve", action="store_true", help="Start HTTP server")
    parser.add_argument("--host", default="127.0.0.1", help="Host address for HTTP server")
    parser.add_argument("--port", type=int, default=8001, help="Port for HTTP server")
    parser.add_argument("--image", type=str, help="Path to image file for CLI inference")
    parser.add_argument("--species", default="cow", help="Target animal species (cow, buffalo, goat, poultry)")
    parser.add_argument("--image-mode", default="whole_animal", help="Image mode: whole_animal or lesion_closeup")
    parser.add_argument("--detect-only", action="store_true", help="Only run cow detection (Stage 1)")
    parser.add_argument("--skip-cow-check", action="store_true", help="Skip cow detection, run disease model only")
    parser.add_argument("--legacy-cow", action="store_true", help="Use legacy cow disease model v2")

    args = parser.parse_args()

    if args.serve:
        serve(host=args.host, port=args.port)
    elif args.image:
        image_path = Path(args.image)
        if not image_path.is_file():
            print(json.dumps({"status": "error", "message": f"File not found: {image_path}"}))
            sys.exit(1)
        try:
            if args.detect_only:
                res = detect_cow(image_path)
            else:
                skip_cow = args.skip_cow_check or (args.image_mode.lower() == "lesion_closeup")
                res = run_inference(
                    image_path,
                    species=args.species,
                    skip_cow_check=skip_cow,
                    use_legacy_cow=args.legacy_cow,
                    image_mode=args.image_mode
                )
            print(json.dumps(res, indent=2))
        except Exception as err:
            print(json.dumps({"status": "error", "message": str(err)}))
            sys.exit(1)
        else:
            if res.get("status") == "error":
                sys.exit(1)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()

