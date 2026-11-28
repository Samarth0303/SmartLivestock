"""
Unit Test Suite for Multi-Species Preprocessing, Model Registry, and Routing
Validates:
1. Model loading for Cow, Buffalo, Goat, Poultry
2. Label indices and exact class ordering matching class_names.json
3. Model-specific preprocessing contracts (MobileNetV2 preprocess_input vs raw float32 for poultry)
4. Detection and rejection of unsupported species (e.g. Sheep)
5. Missing model/label file handling
6. Protection against wrong-species fallbacks
"""

import os
import sys
import json
import unittest
from pathlib import Path
import numpy as np
from PIL import Image

# Ensure dbms cp is on path
WORKSPACE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORKSPACE_ROOT))

from ml.inference_service import (
    load_species_model_and_labels,
    preprocess_image_for_species,
    run_inference,
    SUPPORTED_SPECIES,
    MODELS_ROOT,
    LEGACY_COW_MODEL_PATH
)


class TestMultiSpeciesMLIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Create a synthetic 224x224 RGB image
        cls.test_image = Image.new("RGB", (224, 224), color=(128, 64, 32))

    def test_01_all_models_and_labels_exist(self):
        """All 4 species models and class_names.json must exist in Livestock_Models_V1."""
        for sp in ["Cows", "Buffaloes", "Goats", "Poultry"]:
            sp_dir = MODELS_ROOT / sp
            m_path = sp_dir / "model.keras"
            l_path = sp_dir / "class_names.json"
            self.assertTrue(m_path.is_file(), f"Missing model: {m_path}")
            self.assertTrue(l_path.is_file(), f"Missing class_names: {l_path}")

    def test_02_class_label_order(self):
        """Class names must preserve exact alphabetical/indexed order matching training."""
        expected_classes = {
            "cow": ["foot-and-mouth", "healthy", "lumpy"],
            "buffalo": ["lumpy-skin", "normal-skin"],
            "goat": ["healthy", "unhealthy"],
            "poultry": ["Coccidiosis", "Healthy", "New Castle Disease", "Salmonella"]
        }
        for sp, expected in expected_classes.items():
            _, class_names, _ = load_species_model_and_labels(sp)
            self.assertEqual(class_names, expected, f"Label mismatch for {sp}")

    def test_03_preprocessing_mobilenet_v2_for_cow_buffalo_goat(self):
        """Cow, Buffalo, Goat inputs must be scaled to [-1, 1] range via MobileNetV2 preprocess_input."""
        for sp in ["cow", "buffalo", "goat"]:
            arr = preprocess_image_for_species(self.test_image, species=sp, use_legacy_cow=False)
            self.assertEqual(arr.shape, (1, 224, 224, 3))
            self.assertEqual(arr.dtype, np.float32)
            # 128 / 127.5 - 1.0 approx 0.0039; range must be [-1.0, 1.0]
            self.assertGreaterEqual(float(arr.min()), -1.0)
            self.assertLessEqual(float(arr.max()), 1.0)

    def test_04_preprocessing_poultry_raw_pixels(self):
        """Poultry inputs must remain in raw [0, 255] float32 range without duplicate preprocessing."""
        arr = preprocess_image_for_species(self.test_image, species="poultry")
        self.assertEqual(arr.shape, (1, 224, 224, 3))
        self.assertEqual(arr.dtype, np.float32)
        # Raw pixel values: red was 128, green was 64, blue was 32
        self.assertAlmostEqual(float(arr[0, 0, 0, 0]), 128.0, delta=1.0)
        self.assertAlmostEqual(float(arr[0, 0, 0, 1]), 64.0, delta=1.0)
        self.assertAlmostEqual(float(arr[0, 0, 0, 2]), 32.0, delta=1.0)

    def test_05_legacy_cow_model_preservation(self):
        """Legacy cow classifier must remain available and separately accessible."""
        self.assertTrue(LEGACY_COW_MODEL_PATH.is_file(), f"Legacy model missing at {LEGACY_COW_MODEL_PATH}")
        model, classes, version = load_species_model_and_labels("cow", use_legacy_cow=True)
        self.assertEqual(version, "v2.0-MobileNetV2")
        self.assertEqual(classes, ["foot-and-mouth", "healthy", "lumpy"])

    def test_06_unsupported_species_rejected(self):
        """Sheep or other unmapped species must return an error status."""
        res = run_inference(self.test_image, species="sheep")
        self.assertEqual(res["status"], "error")
        self.assertIn("Unsupported species 'sheep'", res["message"])

    def test_07_no_wrong_species_fallback(self):
        """Buffalo, goat, poultry must NEVER invoke the legacy cow model or fall back to cow."""
        from unittest.mock import patch
        import ml.inference_service as inf_svc
        inf_svc._MODEL_REGISTRY.pop("buffalo", None)
        inf_svc._LABELS_REGISTRY.pop("buffalo", None)
        with patch("ml.inference_service.get_model_and_labels_paths", side_effect=FileNotFoundError("Mock model missing")):
            res = run_inference(self.test_image, species="buffalo")
            self.assertEqual(res["status"], "error")
            self.assertIn("missing", res["message"].lower())

    def test_08_cow_lesion_closeup_inference_bypasses_yolo(self):
        """Cow screening with image_mode='lesion_closeup' runs classification without calling YOLO detect_cow."""
        from unittest.mock import patch
        with patch("ml.inference_service.detect_cow") as mock_yolo:
            res = run_inference(self.test_image, species="cow", image_mode="lesion_closeup")
            mock_yolo.assert_not_called()
            self.assertEqual(res["status"], "success")
            self.assertEqual(res["species"], "Cow")
            self.assertEqual(res["image_mode"], "lesion_closeup")
            self.assertFalse(res["species_verified"])
            self.assertFalse(res["cow_detected"])
            self.assertIn(res["predicted_class"], ["foot-and-mouth", "healthy", "lumpy"])


if __name__ == "__main__":
    unittest.main()
