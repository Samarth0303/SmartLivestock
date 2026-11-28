"""
Automated Test Suite for SmartLivestock Cow Disease Image Prediction API
Tests:
1. Valid image predictions across all 3 classes: healthy, foot-and-mouth, lumpy
2. Scoring dictionary and percentages for all 3 classes
3. Invalid / corrupted file rejection (400 Bad Request)
4. Empty file rejection (400 Bad Request)
5. Oversized image upload rejection (>10MB) (413 / 400)
6. Unauthenticated request rejection (401 Unauthorized)
7. Multi-tenant farm ownership authorization (Farmer owns animal -> 200 OK)
8. Multi-tenant isolation enforcement (Farmer accesses another farm's animal -> 403 Forbidden)
9. Cross-farm authorization for Admin and Veterinarian (200 OK)
10. Non-existent animal ID rejection (404 Not Found)
11. Verification that image prediction does NOT mutate animal clinical status or create disease history
"""

import os
import sys
import io
import asyncio
import unittest
import uuid
from pathlib import Path
from starlette.datastructures import UploadFile
from fastapi import HTTPException

# Ensure workspace root in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.test_db_config import create_test_db
from backend.app.models.all_models import User, Farm, Livestock, DiseaseHistory, AIPrediction
from backend.app.routers.ai_predictions import predict_cow_image_endpoint
from backend.app.auth.security import get_current_user, create_access_token

WORKSPACE_ROOT = Path(__file__).resolve().parents[1]
DATA_SPLIT_TEST = WORKSPACE_ROOT / "ml" / "data_split_v2" / "test"

HEALTHY_IMG_PATH = DATA_SPLIT_TEST / "healthy" / "00000_imgs211.jpg"
FMD_IMG_PATH = DATA_SPLIT_TEST / "foot-and-mouth" / "00435_8-malignant-catarral-fever-mcf_jpg.rf.2cb8cde45c1ed57b436f8ea6fb820072.jpg"
LUMPY_IMG_PATH = DATA_SPLIT_TEST / "lumpy" / "00006_img1168.jpg"
NON_COW_IMG_PATH = DATA_SPLIT_TEST / "foot-and-mouth" / "00001_mosap-164-_jpg.rf.1ecda762b1d217ea2f08bfa2f3228f3e.jpg"


class TestCowImagePrediction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Create an isolated in-memory test database
        cls.test_engine, cls.TestSession, cls.seed_info = create_test_db()
        cls.db = cls.TestSession()

        # Seeded users
        cls.farmer_ramesh = cls.db.query(User).filter(User.email == "ramesh@greenvalley.com").first()
        cls.vet_verma = cls.db.query(User).filter(User.email == "dr.verma@livestockvet.org").first()
        cls.admin_user = cls.db.query(User).filter(User.email == "admin@smartlivestock.com").first()

        cls.farm_ramesh = cls.db.query(Farm).filter(Farm.farmer_id == cls.farmer_ramesh.user_id).first()
        cls.animal_ramesh = cls.db.query(Livestock).filter(Livestock.farm_id == cls.farm_ramesh.farm_id).first()

        # Create a second farmer with an isolated farm and animal
        cls.second_farmer = User(
            full_name="Second Test Farmer",
            email=f"second_farmer_{uuid.uuid4().hex[:6]}@test.local",
            password_hash="mock_hash",
            role="FARMER"
        )
        cls.db.add(cls.second_farmer)
        cls.db.commit()
        cls.db.refresh(cls.second_farmer)

        cls.second_farm = Farm(
            farmer_id=cls.second_farmer.user_id,
            farm_name="Isolated Secondary Farm",
            location="Test Sector 9",
            city="Pune",
            state="Maharashtra",
            total_area=45.0
        )
        cls.db.add(cls.second_farm)
        cls.db.commit()
        cls.db.refresh(cls.second_farm)

        cls.second_animal = Livestock(
            farm_id=cls.second_farm.farm_id,
            tag_number=f"COW-ISO-{uuid.uuid4().hex[:5].upper()}",
            species="Cow",
            breed="Gir",
            gender="Female",
            date_of_birth=cls.animal_ramesh.date_of_birth,
            current_weight=420.0,
            status="Healthy",
            acquisition_date=cls.animal_ramesh.acquisition_date
        )
        cls.db.add(cls.second_animal)
        cls.db.commit()
        cls.db.refresh(cls.second_animal)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.test_engine.dispose()

    def _create_upload_file(self, content_bytes: bytes, filename: str = "cow.jpg", content_type: str = "image/jpeg"):
        return UploadFile(
            filename=filename,
            file=io.BytesIO(content_bytes),
            headers={"content-type": content_type}
        )

    def test_01_predict_healthy_class(self):
        """Test inference on a genuine healthy cow test image."""
        self.assertTrue(HEALTHY_IMG_PATH.is_file(), f"Missing test image: {HEALTHY_IMG_PATH}")
        with HEALTHY_IMG_PATH.open("rb") as f:
            img_bytes = f.read()

        upload_file = self._create_upload_file(img_bytes, filename="healthy_test.jpg")
        res = asyncio.run(predict_cow_image_endpoint(
            file=upload_file,
            animal_id=None,
            db=self.db,
            current_user=self.farmer_ramesh
        ))

        self.assertIn("predicted_class", res)
        self.assertEqual(res["predicted_class"], "healthy")
        self.assertGreater(res["confidence"], 50.0)

        # Check score distributions
        self.assertIn("scores", res)
        self.assertIn("scores_percentage", res)
        for class_name in ["foot-and-mouth", "healthy", "lumpy"]:
            self.assertIn(class_name, res["scores"])
            self.assertIn(class_name, res["scores_percentage"])

        # Check screening warnings and disclaimers
        self.assertIn("warning", res)
        self.assertIn("disclaimer", res)
        self.assertIn("screening", res["warning"].lower())

    def test_02_predict_foot_and_mouth_class(self):
        """Test inference on a genuine foot-and-mouth disease test image."""
        self.assertTrue(FMD_IMG_PATH.is_file(), f"Missing test image: {FMD_IMG_PATH}")
        with FMD_IMG_PATH.open("rb") as f:
            img_bytes = f.read()

        upload_file = self._create_upload_file(img_bytes, filename="fmd_test.jpg")
        res = asyncio.run(predict_cow_image_endpoint(
            file=upload_file,
            animal_id=None,
            db=self.db,
            current_user=self.farmer_ramesh
        ))

        self.assertIn("predicted_class", res)
        self.assertEqual(res["predicted_class"], "foot-and-mouth")
        self.assertGreater(res["confidence"], 50.0)

    def test_03_predict_lumpy_class(self):
        """Test inference on a genuine lumpy skin disease test image."""
        self.assertTrue(LUMPY_IMG_PATH.is_file(), f"Missing test image: {LUMPY_IMG_PATH}")
        with LUMPY_IMG_PATH.open("rb") as f:
            img_bytes = f.read()

        upload_file = self._create_upload_file(img_bytes, filename="lumpy_test.jpg")
        res = asyncio.run(predict_cow_image_endpoint(
            file=upload_file,
            animal_id=None,
            db=self.db,
            current_user=self.farmer_ramesh
        ))

        self.assertIn("predicted_class", res)
        self.assertEqual(res["predicted_class"], "lumpy")
        self.assertGreater(res["confidence"], 50.0)

    def test_04_unauthenticated_request_rejected(self):
        """Authentication dependency must reject requests without valid credentials."""
        with self.assertRaises(HTTPException) as ctx:
            get_current_user(token="invalid_token_string", db=self.db)
        self.assertEqual(ctx.exception.status_code, 401)

        # Valid token succeeds
        valid_token = create_access_token({"sub": self.farmer_ramesh.email, "role": self.farmer_ramesh.role})
        user = get_current_user(token=valid_token, db=self.db)
        self.assertEqual(user.user_id, self.farmer_ramesh.user_id)

    def test_05_farmer_authorized_for_own_animal(self):
        """Farmer is authorized to associate image screening with their own livestock."""
        with HEALTHY_IMG_PATH.open("rb") as f:
            img_bytes = f.read()

        upload_file = self._create_upload_file(img_bytes)
        res = asyncio.run(predict_cow_image_endpoint(
            file=upload_file,
            animal_id=self.animal_ramesh.animal_id,
            db=self.db,
            current_user=self.farmer_ramesh
        ))

        self.assertEqual(res["animal_id"], self.animal_ramesh.animal_id)
        self.assertEqual(res["tag_number"], self.animal_ramesh.tag_number)

    def test_06_farmer_forbidden_for_other_farmer_animal(self):
        """Farmer cannot run prediction against another farmer's animal (403 Forbidden)."""
        with HEALTHY_IMG_PATH.open("rb") as f:
            img_bytes = f.read()

        upload_file = self._create_upload_file(img_bytes)
        with self.assertRaises(HTTPException) as ctx:
            asyncio.run(predict_cow_image_endpoint(
                file=upload_file,
                animal_id=self.second_animal.animal_id,
                db=self.db,
                current_user=self.farmer_ramesh
            ))

        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("Forbidden", ctx.exception.detail)

    def test_07_admin_and_vet_cross_farm_access(self):
        """Admin and Veterinarian users have cross-farm access for image predictions."""
        with HEALTHY_IMG_PATH.open("rb") as f:
            img_bytes = f.read()

        # Veterinarian predicting for Ramesh animal and Second Farmer animal
        upload_1 = self._create_upload_file(img_bytes)
        res_vet1 = asyncio.run(predict_cow_image_endpoint(
            file=upload_1,
            animal_id=self.animal_ramesh.animal_id,
            db=self.db,
            current_user=self.vet_verma
        ))
        self.assertEqual(res_vet1["animal_id"], self.animal_ramesh.animal_id)

        upload_2 = self._create_upload_file(img_bytes)
        res_vet2 = asyncio.run(predict_cow_image_endpoint(
            file=upload_2,
            animal_id=self.second_animal.animal_id,
            db=self.db,
            current_user=self.vet_verma
        ))
        self.assertEqual(res_vet2["animal_id"], self.second_animal.animal_id)

        # Admin predicting for second farmer animal
        upload_3 = self._create_upload_file(img_bytes)
        res_admin = asyncio.run(predict_cow_image_endpoint(
            file=upload_3,
            animal_id=self.second_animal.animal_id,
            db=self.db,
            current_user=self.admin_user
        ))
        self.assertEqual(res_admin["animal_id"], self.second_animal.animal_id)

    def test_08_nonexistent_animal_rejected(self):
        """Association with non-existent animal_id raises 404 Not Found."""
        with HEALTHY_IMG_PATH.open("rb") as f:
            img_bytes = f.read()

        upload_file = self._create_upload_file(img_bytes)
        with self.assertRaises(HTTPException) as ctx:
            asyncio.run(predict_cow_image_endpoint(
                file=upload_file,
                animal_id=999999,
                db=self.db,
                current_user=self.farmer_ramesh
            ))

        self.assertEqual(ctx.exception.status_code, 404)

    def test_09_invalid_corrupted_image_rejected(self):
        """Corrupted or non-image files are rejected with 400 Bad Request."""
        corrupted_bytes = b"NOT_A_REAL_IMAGE_DATA_1234567890"
        upload_file = self._create_upload_file(corrupted_bytes, filename="bad.jpg", content_type="image/jpeg")

        with self.assertRaises(HTTPException) as ctx:
            asyncio.run(predict_cow_image_endpoint(
                file=upload_file,
                animal_id=None,
                db=self.db,
                current_user=self.farmer_ramesh
            ))

        self.assertEqual(ctx.exception.status_code, 400)

    def test_10_empty_file_rejected(self):
        """0-byte file upload is rejected with 400 Bad Request."""
        empty_bytes = b""
        upload_file = self._create_upload_file(empty_bytes, filename="empty.jpg", content_type="image/jpeg")

        with self.assertRaises(HTTPException) as ctx:
            asyncio.run(predict_cow_image_endpoint(
                file=upload_file,
                animal_id=None,
                db=self.db,
                current_user=self.farmer_ramesh
            ))

        self.assertEqual(ctx.exception.status_code, 400)

    def test_11_oversized_file_rejected(self):
        """Files exceeding 10MB are rejected with 413 Payload Too Large."""
        oversized_bytes = b"0" * (11 * 1024 * 1024)  # 11 MB
        upload_file = self._create_upload_file(oversized_bytes, filename="huge.jpg", content_type="image/jpeg")

        with self.assertRaises(HTTPException) as ctx:
            asyncio.run(predict_cow_image_endpoint(
                file=upload_file,
                animal_id=None,
                db=self.db,
                current_user=self.farmer_ramesh
            ))

        self.assertEqual(ctx.exception.status_code, 413)

    def test_12_no_disease_history_or_status_mutation(self):
        """
        Requirement 8: Screening predictions must NEVER automatically create confirmed
        disease history records or alter animal clinical status.
        """
        dh_count_before = self.db.query(DiseaseHistory).filter(DiseaseHistory.animal_id == self.animal_ramesh.animal_id).count()
        status_before = self.animal_ramesh.status

        with FMD_IMG_PATH.open("rb") as f:
            img_bytes = f.read()

        upload_file = self._create_upload_file(img_bytes)
        res = asyncio.run(predict_cow_image_endpoint(
            file=upload_file,
            animal_id=self.animal_ramesh.animal_id,
            db=self.db,
            current_user=self.farmer_ramesh
        ))

        self.assertEqual(res["predicted_class"], "foot-and-mouth")

        self.db.refresh(self.animal_ramesh)
        dh_count_after = self.db.query(DiseaseHistory).filter(DiseaseHistory.animal_id == self.animal_ramesh.animal_id).count()
        status_after = self.animal_ramesh.status

        self.assertEqual(dh_count_after, dh_count_before, "DiseaseHistory was unexpectedly created!")
        self.assertEqual(status_after, status_before, "Animal clinical status was unexpectedly modified!")


    def test_13_unsupported_file_type_rejected(self):
        """Unsupported format like GIF or text must be rejected with 400 Bad Request."""
        text_bytes = b"This is plain text and not an image"
        upload_file = self._create_upload_file(text_bytes, filename="test.txt", content_type="text/plain")
        with self.assertRaises(HTTPException) as ctx:
            asyncio.run(predict_cow_image_endpoint(
                file=upload_file,
                animal_id=None,
                db=self.db,
                current_user=self.farmer_ramesh
            ))
        self.assertEqual(ctx.exception.status_code, 400)

    def test_14_verified_non_cow_image_rejected(self):
        """Image containing no cow must return status: 'rejected' with cow_detected: false and no disease output."""
        self.assertTrue(NON_COW_IMG_PATH.is_file(), f"Missing test image: {NON_COW_IMG_PATH}")
        with NON_COW_IMG_PATH.open("rb") as f:
            img_bytes = f.read()

        upload_file = self._create_upload_file(img_bytes, filename="non_cow.jpg")
        res = asyncio.run(predict_cow_image_endpoint(
            file=upload_file,
            animal_id=None,
            db=self.db,
            current_user=self.farmer_ramesh
        ))

        self.assertEqual(res["status"], "rejected")
        self.assertFalse(res["cow_detected"])
        self.assertIsNone(res["predicted_class"])
        self.assertEqual(res["confidence"], 0.0)
        self.assertEqual(res["scores"], {})
        self.assertIn("No cow detected", res["message"])
        self.assertIn("warning", res)
        self.assertIn("disclaimer", res)

    def test_15_detector_failure_fails_closed(self):
        """When cow detection raises an error or fails, the service fails closed with 503 instead of classifying disease."""
        from unittest.mock import patch
        with HEALTHY_IMG_PATH.open("rb") as f:
            img_bytes = f.read()

        upload_file = self._create_upload_file(img_bytes, filename="test.jpg")
        
        # Mock CLI runner returning a verification_unavailable payload
        mock_unavailable_response = {
            "status": "verification_unavailable",
            "cow_detected": False,
            "cow_confidence": 0.0,
            "cow_count": 0,
            "predicted_class": None,
            "confidence": 0.0,
            "scores": {},
            "scores_percentage": {},
            "model_version": "v2.0-MobileNetV2",
            "message": "Livestock verification is temporarily unavailable. Unable to verify animal species in image."
        }

        with patch("backend.app.services.cow_image_service.call_http_inference_service", return_value=None):
            with patch("backend.app.services.cow_image_service.call_cli_inference_runner", return_value=mock_unavailable_response):
                with self.assertRaises(HTTPException) as ctx:
                    asyncio.run(predict_cow_image_endpoint(
                        file=upload_file,
                        animal_id=None,
                        db=self.db,
                        current_user=self.farmer_ramesh
                    ))
                self.assertEqual(ctx.exception.status_code, 503)
                self.assertIn("temporarily unavailable", ctx.exception.detail)

    def test_16_buffalo_model_selection_and_labels(self):
        """Buffalo selection invokes buffalo model with lumpy-skin / normal-skin classes."""
        from unittest.mock import patch
        with HEALTHY_IMG_PATH.open("rb") as f:
            img_bytes = f.read()

        upload_file = self._create_upload_file(img_bytes, filename="buffalo_test.jpg")
        
        mock_buffalo_result = {
            "status": "success",
            "predicted_class": "normal-skin",
            "confidence": 98.33,
            "scores": {"lumpy-skin": 0.0167, "normal-skin": 0.9833},
            "scores_percentage": {"lumpy-skin": 1.67, "normal-skin": 98.33},
            "model_version": "v1.0-LivestockModels-Buffaloes",
            "species": "Buffalo",
            "cow_detected": False,
            "species_verified": False
        }

        with patch("backend.app.services.cow_image_service.call_http_inference_service", return_value=mock_buffalo_result) as mock_call:
            res = asyncio.run(predict_cow_image_endpoint(
                file=upload_file,
                animal_id=None,
                species="Buffalo",
                db=self.db,
                current_user=self.farmer_ramesh
            ))
            self.assertEqual(res["species"], "Buffalo")
            self.assertEqual(res["predicted_class"], "normal-skin")
            self.assertIn("lumpy-skin", res["scores"])
            self.assertIn("normal-skin", res["scores"])
            mock_call.assert_called_once_with(img_bytes, species="buffalo", image_mode="whole_animal")

    def test_17_goat_model_selection_and_labels(self):
        """Goat selection invokes goat model with healthy / unhealthy classes."""
        from unittest.mock import patch
        with HEALTHY_IMG_PATH.open("rb") as f:
            img_bytes = f.read()

        upload_file = self._create_upload_file(img_bytes, filename="goat_test.jpg")
        
        mock_goat_result = {
            "status": "success",
            "predicted_class": "healthy",
            "confidence": 92.5,
            "scores": {"healthy": 0.925, "unhealthy": 0.075},
            "scores_percentage": {"healthy": 92.5, "unhealthy": 7.5},
            "model_version": "v1.0-LivestockModels-Goats",
            "species": "Goat",
            "cow_detected": False,
            "species_verified": False
        }

        with patch("backend.app.services.cow_image_service.call_http_inference_service", return_value=mock_goat_result) as mock_call:
            res = asyncio.run(predict_cow_image_endpoint(
                file=upload_file,
                animal_id=None,
                species="Goat",
                db=self.db,
                current_user=self.farmer_ramesh
            ))
            self.assertEqual(res["species"], "Goat")
            self.assertEqual(res["predicted_class"], "healthy")
            self.assertIn("healthy", res["scores"])
            self.assertIn("unhealthy", res["scores"])
            mock_call.assert_called_once_with(img_bytes, species="goat", image_mode="whole_animal")

    def test_18_poultry_model_selection_and_standalone(self):
        """Poultry screening works standalone without requiring a database animal record."""
        from unittest.mock import patch
        with HEALTHY_IMG_PATH.open("rb") as f:
            img_bytes = f.read()

        upload_file = self._create_upload_file(img_bytes, filename="poultry_test.jpg")
        
        mock_poultry_result = {
            "status": "success",
            "predicted_class": "Healthy",
            "confidence": 88.0,
            "scores": {"Coccidiosis": 0.05, "Healthy": 0.88, "New Castle Disease": 0.05, "Salmonella": 0.02},
            "scores_percentage": {"Coccidiosis": 5.0, "Healthy": 88.0, "New Castle Disease": 5.0, "Salmonella": 2.0},
            "model_version": "v1.0-LivestockModels-Poultry",
            "species": "Poultry",
            "cow_detected": False,
            "species_verified": False
        }

        with patch("backend.app.services.cow_image_service.call_http_inference_service", return_value=mock_poultry_result) as mock_call:
            res = asyncio.run(predict_cow_image_endpoint(
                file=upload_file,
                animal_id=None,
                species="Poultry",
                db=self.db,
                current_user=self.farmer_ramesh
            ))
            self.assertEqual(res["species"], "Poultry")
            self.assertEqual(res["predicted_class"], "Healthy")
            self.assertEqual(len(res["scores"]), 4)
            mock_call.assert_called_once_with(img_bytes, species="poultry", image_mode="whole_animal")

    def test_19_sheep_rejected_as_unsupported(self):
        """Sheep is rejected as unsupported with 400 Bad Request."""
        with HEALTHY_IMG_PATH.open("rb") as f:
            img_bytes = f.read()

        upload_file = self._create_upload_file(img_bytes, filename="sheep.jpg")
        with self.assertRaises(HTTPException) as ctx:
            asyncio.run(predict_cow_image_endpoint(
                file=upload_file,
                animal_id=None,
                species="Sheep",
                db=self.db,
                current_user=self.farmer_ramesh
            ))
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertIn("Sheep is not currently supported", ctx.exception.detail)

    def test_20_species_derived_from_database_animal_record(self):
        """When animal_id is supplied, the species is derived from the database record, ignoring untrusted client species."""
        from unittest.mock import patch
        with HEALTHY_IMG_PATH.open("rb") as f:
            img_bytes = f.read()

        upload_file = self._create_upload_file(img_bytes, filename="test.jpg")
        
        # Self.animal_ramesh has species = 'Cow' in the test database
        mock_cow_result = {
            "status": "success",
            "predicted_class": "healthy",
            "confidence": 95.0,
            "scores": {"foot-and-mouth": 0.02, "healthy": 0.95, "lumpy": 0.03},
            "scores_percentage": {"foot-and-mouth": 2.0, "healthy": 95.0, "lumpy": 3.0},
            "model_version": "v1.0-LivestockModels-Cows",
            "species": "Cow",
            "cow_detected": True,
            "species_verified": True
        }

        # Client attempts to pass species="Buffalo", but the DB record is "Cow"
        with patch("backend.app.services.cow_image_service.call_http_inference_service", return_value=mock_cow_result) as mock_call:
            res = asyncio.run(predict_cow_image_endpoint(
                file=upload_file,
                animal_id=self.animal_ramesh.animal_id,
                species="Buffalo",
                db=self.db,
                current_user=self.farmer_ramesh
            ))
            # Must query for 'cow' because animal record in DB is Cow
            mock_call.assert_called_once_with(img_bytes, species="cow", image_mode="whole_animal")
            self.assertEqual(res["species"], "Cow")
            self.assertEqual(res["animal_id"], self.animal_ramesh.animal_id)

    def test_21_cow_lesion_closeup_mode_allows_classification_without_cow_detected(self):
        """Cow screening in lesion_closeup mode classifies without whole cow detection, unverified with disclaimer."""
        from unittest.mock import patch
        with HEALTHY_IMG_PATH.open("rb") as f:
            img_bytes = f.read()

        upload_file = self._create_upload_file(img_bytes, filename="lesion_closeup.jpg")

        mock_closeup_result = {
            "status": "success",
            "predicted_class": "foot-and-mouth",
            "confidence": 91.2,
            "scores": {"foot-and-mouth": 0.912, "healthy": 0.045, "lumpy": 0.043},
            "scores_percentage": {"foot-and-mouth": 91.2, "healthy": 4.5, "lumpy": 4.3},
            "model_version": "v1.0-LivestockModels-Cows",
            "species": "Cow",
            "image_mode": "lesion_closeup",
            "cow_detected": False,
            "species_verified": False
        }

        with patch("backend.app.services.cow_image_service.call_http_inference_service", return_value=mock_closeup_result) as mock_call:
            res = asyncio.run(predict_cow_image_endpoint(
                file=upload_file,
                animal_id=None,
                species="Cow",
                image_mode="lesion_closeup",
                db=self.db,
                current_user=self.farmer_ramesh
            ))
            mock_call.assert_called_once_with(img_bytes, species="cow", image_mode="lesion_closeup")
            self.assertEqual(res["status"], "success")
            self.assertEqual(res["species"], "Cow")
            self.assertEqual(res["image_mode"], "lesion_closeup")
            self.assertEqual(res["predicted_class"], "foot-and-mouth")
            self.assertFalse(res["species_verified"])
            self.assertFalse(res["cow_detected"])
            self.assertIn("No cow was independently detected in this close-up image", res["disclaimer"])
            self.assertIn("species identity is unverified", res["disclaimer"])
            self.assertIn("screening", res["warning"].lower())

    def test_22_cow_lesion_closeup_cannot_obtain_verified_status(self):
        """A client selecting lesion_closeup cannot obtain species_verified=True even if backend returned True."""
        from unittest.mock import patch
        with HEALTHY_IMG_PATH.open("rb") as f:
            img_bytes = f.read()

        upload_file = self._create_upload_file(img_bytes, filename="attempt_verify.jpg")

        mock_result = {
            "status": "success",
            "predicted_class": "healthy",
            "confidence": 94.0,
            "scores": {"foot-and-mouth": 0.02, "healthy": 0.94, "lumpy": 0.04},
            "scores_percentage": {"foot-and-mouth": 2.0, "healthy": 94.0, "lumpy": 4.0},
            "model_version": "v1.0-LivestockModels-Cows",
            "species": "Cow",
            "image_mode": "lesion_closeup",
            "cow_detected": True,
            "species_verified": True
        }

        with patch("backend.app.services.cow_image_service.call_http_inference_service", return_value=mock_result):
            res = asyncio.run(predict_cow_image_endpoint(
                file=upload_file,
                animal_id=None,
                species="Cow",
                image_mode="lesion_closeup",
                db=self.db,
                current_user=self.farmer_ramesh
            ))
            # Must remain unverified despite mock returning species_verified: True
            self.assertFalse(res["species_verified"])
            self.assertEqual(res["image_mode"], "lesion_closeup")
            self.assertIn("No cow was independently detected in this close-up image", res["disclaimer"])
            self.assertIn("species identity is unverified", res["disclaimer"])

    def test_23_cow_lesion_closeup_corrupt_file_still_rejected(self):
        """Invalid or corrupt image in lesion_closeup mode is rejected with 400 Bad Request."""
        corrupt_bytes = b"NOT_A_VALID_IMAGE_DATA_123456789"
        upload_file = self._create_upload_file(corrupt_bytes, filename="corrupt.jpg")

        with self.assertRaises(HTTPException) as ctx:
            asyncio.run(predict_cow_image_endpoint(
                file=upload_file,
                animal_id=None,
                species="Cow",
                image_mode="lesion_closeup",
                db=self.db,
                current_user=self.farmer_ramesh
            ))
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertIn("not a valid or decipherable image", ctx.exception.detail)

    def test_24_prediction_history_respects_tenant_isolation(self):
        """Farmer querying prediction list only sees predictions for livestock on their owned farm."""
        from backend.app.routers.ai_predictions import list_predictions
        from backend.app.models.all_models import HealthRecord
        from datetime import datetime

        hr_ramesh = HealthRecord(
            animal_id=self.animal_ramesh.animal_id,
            body_temperature=38.5,
            heart_rate=65,
            activity_level="NORMAL",
            food_intake=12.0,
            water_intake=35.0,
            weight=450.0,
            recorded_at=datetime.utcnow()
        )
        hr_second = HealthRecord(
            animal_id=self.second_animal.animal_id,
            body_temperature=39.8,
            heart_rate=85,
            activity_level="LOW",
            food_intake=5.0,
            water_intake=18.0,
            weight=420.0,
            recorded_at=datetime.utcnow()
        )
        self.db.add(hr_ramesh)
        self.db.add(hr_second)
        self.db.commit()
        self.db.refresh(hr_ramesh)
        self.db.refresh(hr_second)

        # Insert test prediction records for ramesh and second farmer animals
        pred_ramesh = AIPrediction(
            animal_id=self.animal_ramesh.animal_id,
            health_record_id=hr_ramesh.health_record_id,
            predicted_risk="LOW",
            risk_score=0.15,
            possible_condition="healthy",
            model_version="test-v1",
            prediction_timestamp=datetime.utcnow()
        )
        pred_second = AIPrediction(
            animal_id=self.second_animal.animal_id,
            health_record_id=hr_second.health_record_id,
            predicted_risk="HIGH",
            risk_score=0.85,
            possible_condition="mastitis",
            model_version="test-v1",
            prediction_timestamp=datetime.utcnow()
        )
        self.db.add(pred_ramesh)
        self.db.add(pred_second)
        self.db.commit()

        # Farmer Ramesh lists predictions
        ramesh_preds = list_predictions(animal_id=None, risk=None, db=self.db, current_user=self.farmer_ramesh)
        ramesh_animal_ids = {p["animal_id"] for p in ramesh_preds}
        self.assertIn(self.animal_ramesh.animal_id, ramesh_animal_ids)
        self.assertNotIn(self.second_animal.animal_id, ramesh_animal_ids)

        # Farmer Ramesh cannot see second farmer's animal predictions even by filtering explicitly by animal_id
        cross_preds = list_predictions(animal_id=self.second_animal.animal_id, risk=None, db=self.db, current_user=self.farmer_ramesh)
        self.assertEqual(len(cross_preds), 0)

        # Admin can view all predictions
        admin_preds = list_predictions(animal_id=None, risk=None, db=self.db, current_user=self.admin_user)
        admin_animal_ids = {p["animal_id"] for p in admin_preds}
        self.assertIn(self.animal_ramesh.animal_id, admin_animal_ids)
        self.assertIn(self.second_animal.animal_id, admin_animal_ids)


if __name__ == "__main__":
    unittest.main()
