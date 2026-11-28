import os
import sys
import unittest
import uuid
import datetime

# Ensure workspace root in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.test_db_config import create_test_db
from backend.app.models.all_models import User, Farm, Livestock, HealthRecord, AIPrediction, HealthAlert, IdempotencyRecord
from backend.app.routers.sync import push_offline_mutations, SyncPushRequest, SyncMutation

class TestOfflineSync(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Create a fully isolated in-memory database — the dev DB is never touched.
        cls.test_engine, cls.TestSession, cls.seed_info = create_test_db()
        cls.db = cls.TestSession()

        # Lookup seeded users (these exist only in the test DB)
        cls.farmer_ramesh = cls.db.query(User).filter(User.email == "ramesh@greenvalley.com").first()
        cls.vet_dr_verma = cls.db.query(User).filter(User.email == "dr.verma@livestockvet.org").first()

        # Create an isolated second farmer and farm for authorization tests
        cls.other_farmer = User(
            full_name="Isolated Test Farmer",
            email=f"isolated_farmer_{uuid.uuid4().hex[:6]}@isolated-test.local",
            password_hash="mock_hash",
            role="FARMER"
        )
        cls.db.add(cls.other_farmer)
        cls.db.commit()
        cls.db.refresh(cls.other_farmer)

        cls.other_farm = Farm(
            farmer_id=cls.other_farmer.user_id,
            farm_name="Isolated Test Farm",
            location="Test Road",
            city="Test City",
            state="Test State",
            total_area=20.0
        )
        cls.db.add(cls.other_farm)
        cls.db.commit()
        cls.db.refresh(cls.other_farm)

    @classmethod
    def tearDownClass(cls):
        # Close session and dispose engine — the in-memory DB is automatically discarded.
        cls.db.close()
        cls.test_engine.dispose()

    def test_01_farmer_sync_livestock_and_health_record(self):
        """Test happy path: farmer registers offline animal, then logs high-risk vitals."""
        test_tag = f"SYNC-{uuid.uuid4().hex[:6].upper()}"
        temp_animal_uuid = f"local_aid_{uuid.uuid4()}"
        idemp_animal = f"idemp_{uuid.uuid4()}"

        # 1. Push Livestock Creation on Farm 1 (Ramesh owns Farm 1)
        req = SyncPushRequest(
            mutations=[
                SyncMutation(
                    mutation_id=str(uuid.uuid4()),
                    idempotency_key=idemp_animal,
                    entity_type="livestock",
                    action="create",
                    client_uuid=temp_animal_uuid,
                    payload={
                        "farm_id": 1,
                        "tag_number": test_tag,
                        "species": "Cow",
                        "breed": "Jersey Cross",
                        "gender": "Female",
                        "date_of_birth": "2023-01-01",
                        "current_weight": 420.0,
                        "status": "Healthy",
                        "acquisition_date": "2023-02-01"
                    }
                )
            ]
        )

        res = push_offline_mutations(req, db=self.db, current_user=self.farmer_ramesh)
        self.assertEqual(res.total_synced, 1)
        self.assertEqual(res.total_failed, 0)
        server_animal_id = res.results[0].server_id
        self.assertIsNotNone(server_animal_id)
        self.assertEqual(res.id_mappings.get(temp_animal_uuid), server_animal_id)

        # 2. Push Health Record with High Vitals
        idemp_hr = f"idemp_{uuid.uuid4()}"
        hr_req = SyncPushRequest(
            mutations=[
                SyncMutation(
                    mutation_id=str(uuid.uuid4()),
                    idempotency_key=idemp_hr,
                    entity_type="health_record",
                    action="create",
                    payload={
                        "animal_id": server_animal_id,
                        "body_temperature": 41.2,
                        "heart_rate": 110,
                        "activity_level": "LOW",
                        "food_intake": 2.0,
                        "water_intake": 10.0,
                        "weight": 410.0,
                        "symptoms": "Severe fever, rapid pulse, lethargy",
                        "notes": "Offline field examination"
                    }
                )
            ]
        )

        res_hr = push_offline_mutations(hr_req, db=self.db, current_user=self.farmer_ramesh)
        self.assertEqual(res_hr.total_synced, 1)
        self.assertEqual(res_hr.results[0].data["predicted_risk"], "HIGH")

        # Verify ML prediction and alert were created in database
        hr_id = res_hr.results[0].server_id
        ai_pred = self.db.query(AIPrediction).filter(AIPrediction.health_record_id == hr_id).first()
        self.assertIsNotNone(ai_pred)
        self.assertEqual(ai_pred.predicted_risk, "HIGH")

        alert = self.db.query(HealthAlert).filter(HealthAlert.prediction_id == ai_pred.prediction_id).first()
        self.assertIsNotNone(alert)
        self.assertEqual(alert.severity, "HIGH")

    def test_02_idempotency_replay_prevents_duplicate_side_effects(self):
        """Repeated requests with the same idempotency key must not create duplicate records, predictions, or alerts."""
        idemp_test = f"idemp_replay_{uuid.uuid4()}"
        tag_test = f"IDEMP-{uuid.uuid4().hex[:6].upper()}"

        # Step 1: Create an animal
        animal_req = SyncPushRequest(
            mutations=[
                SyncMutation(
                    mutation_id=str(uuid.uuid4()),
                    idempotency_key=f"idemp_parent_{uuid.uuid4()}",
                    entity_type="livestock",
                    action="create",
                    payload={
                        "farm_id": 1,
                        "tag_number": tag_test,
                        "species": "Cow",
                        "breed": "Gir",
                        "gender": "Female",
                        "date_of_birth": "2022-01-01",
                        "current_weight": 450.0,
                        "status": "Healthy",
                        "acquisition_date": "2022-02-01"
                    }
                )
            ]
        )
        animal_res = push_offline_mutations(animal_req, db=self.db, current_user=self.farmer_ramesh)
        aid = animal_res.results[0].server_id

        # Step 2: Push High Risk Health Record with fixed idempotency key
        hr_payload = SyncPushRequest(
            mutations=[
                SyncMutation(
                    mutation_id=str(uuid.uuid4()),
                    idempotency_key=idemp_test,
                    entity_type="health_record",
                    action="create",
                    payload={
                        "animal_id": aid,
                        "body_temperature": 41.5,
                        "heart_rate": 115,
                        "activity_level": "LOW",
                        "food_intake": 1.0,
                        "water_intake": 8.0,
                        "weight": 440.0,
                        "symptoms": "High distress"
                    }
                )
            ]
        )

        first_run = push_offline_mutations(hr_payload, db=self.db, current_user=self.farmer_ramesh)
        self.assertEqual(first_run.total_synced, 1)
        hr_id_first = first_run.results[0].server_id

        # Count records after first run
        hr_count_1 = self.db.query(HealthRecord).filter(HealthRecord.animal_id == aid).count()
        pred_count_1 = self.db.query(AIPrediction).filter(AIPrediction.animal_id == aid).count()
        alert_count_1 = self.db.query(HealthAlert).filter(HealthAlert.animal_id == aid).count()

        # Step 3: Re-send EXACT SAME payload (simulating network disconnect right after commit)
        second_run = push_offline_mutations(hr_payload, db=self.db, current_user=self.farmer_ramesh)
        self.assertEqual(second_run.total_synced, 1)
        self.assertEqual(second_run.results[0].server_id, hr_id_first)

        # Count records after replay: MUST NOT HAVE CREATED DUPLICATES!
        hr_count_2 = self.db.query(HealthRecord).filter(HealthRecord.animal_id == aid).count()
        pred_count_2 = self.db.query(AIPrediction).filter(AIPrediction.animal_id == aid).count()
        alert_count_2 = self.db.query(HealthAlert).filter(HealthAlert.animal_id == aid).count()

        self.assertEqual(hr_count_1, hr_count_2, "Idempotency replay created duplicate HealthRecord!")
        self.assertEqual(pred_count_1, pred_count_2, "Idempotency replay created duplicate AIPrediction!")
        self.assertEqual(alert_count_1, alert_count_2, "Idempotency replay created duplicate HealthAlert!")

    def test_03_stale_update_conflict_detection(self):
        """Stale offline updates must be rejected with 409 Conflict if server record was modified after offline edit."""
        tag = f"CONFLICT-{uuid.uuid4().hex[:6].upper()}"
        # Create animal
        req = SyncPushRequest(
            mutations=[
                SyncMutation(
                    mutation_id=str(uuid.uuid4()),
                    idempotency_key=f"idemp_{uuid.uuid4()}",
                    entity_type="livestock",
                    action="create",
                    payload={
                        "farm_id": 1,
                        "tag_number": tag,
                        "species": "Cow",
                        "breed": "Sahiwal",
                        "gender": "Female",
                        "date_of_birth": "2021-01-01",
                        "current_weight": 460.0,
                        "status": "Healthy",
                        "acquisition_date": "2021-02-01"
                    }
                )
            ]
        )
        res = push_offline_mutations(req, db=self.db, current_user=self.farmer_ramesh)
        aid = res.results[0].server_id

        animal = self.db.query(Livestock).filter(Livestock.animal_id == aid).first()
        # Simulate server-side update at time T2 (e.g. today)
        animal.updated_at = datetime.datetime.utcnow()
        animal.status = "Recovered"
        self.db.commit()

        # Offline client makes update with client timestamp T1 in the PAST (e.g. 2 hours ago)
        past_time = (datetime.datetime.utcnow() - datetime.timedelta(hours=2)).isoformat()
        stale_update_req = SyncPushRequest(
            mutations=[
                SyncMutation(
                    mutation_id=str(uuid.uuid4()),
                    idempotency_key=f"idemp_{uuid.uuid4()}",
                    entity_type="livestock",
                    action="update",
                    client_timestamp=past_time,
                    payload={
                        "animal_id": aid,
                        "status": "Under Observation"  # Stale change
                    }
                )
            ]
        )

        update_res = push_offline_mutations(stale_update_req, db=self.db, current_user=self.farmer_ramesh)
        self.assertEqual(update_res.total_failed, 1)
        self.assertEqual(update_res.results[0].status, "conflict")
        self.assertIn("Conflict", update_res.results[0].error)

        # Confirm server animal status was NOT overwritten
        self.db.refresh(animal)
        self.assertEqual(animal.status, "Recovered")

    def test_04_dependency_ordering_child_record_with_offline_animal_in_same_batch(self):
        """Even if child health record is placed first in array, livestock creation must run first and resolve ID."""
        test_tag = f"ORDER-{uuid.uuid4().hex[:6].upper()}"
        temp_id = f"local_aid_{uuid.uuid4()}"

        # Place health record BEFORE livestock creation in the mutations list
        unordered_req = SyncPushRequest(
            mutations=[
                SyncMutation(
                    mutation_id=str(uuid.uuid4()),
                    idempotency_key=f"idemp_child_{uuid.uuid4()}",
                    entity_type="health_record",
                    action="create",
                    payload={
                        "animal_id": temp_id,  # References temporary ID
                        "body_temperature": 38.6,
                        "heart_rate": 72,
                        "activity_level": "NORMAL",
                        "food_intake": 12.0,
                        "water_intake": 40.0,
                        "weight": 430.0
                    }
                ),
                SyncMutation(
                    mutation_id=str(uuid.uuid4()),
                    idempotency_key=f"idemp_parent_{uuid.uuid4()}",
                    entity_type="livestock",
                    action="create",
                    client_uuid=temp_id,
                    payload={
                        "farm_id": 1,
                        "tag_number": test_tag,
                        "species": "Cow",
                        "breed": "Holstein",
                        "gender": "Female",
                        "date_of_birth": "2023-01-01",
                        "current_weight": 430.0,
                        "status": "Healthy",
                        "acquisition_date": "2023-02-01"
                    }
                )
            ]
        )

        res = push_offline_mutations(unordered_req, db=self.db, current_user=self.farmer_ramesh)
        # Both must succeed because dependency order executed livestock first
        self.assertEqual(res.total_synced, 2)
        self.assertEqual(res.total_failed, 0)
        self.assertIn(temp_id, res.id_mappings)

    def test_05_unauthorized_farm_sync_rejection(self):
        """Farmer Ramesh (owns Farm 1) must be rejected when attempting to sync records to another farmer's farm."""
        unauthorized_req = SyncPushRequest(
            mutations=[
                SyncMutation(
                    mutation_id=str(uuid.uuid4()),
                    idempotency_key=f"idemp_{uuid.uuid4()}",
                    entity_type="livestock",
                    action="create",
                    payload={
                        "farm_id": self.other_farm.farm_id,  # Farm owned by other test farmer!
                        "tag_number": f"ILLEGAL-{uuid.uuid4().hex[:4].upper()}",
                        "species": "Cow",
                        "breed": "Holstein",
                        "gender": "Female",
                        "date_of_birth": "2023-01-01",
                        "current_weight": 400.0,
                        "status": "Healthy",
                        "acquisition_date": "2023-02-01"
                    }
                )
            ]
        )

        res = push_offline_mutations(unauthorized_req, db=self.db, current_user=self.farmer_ramesh)
        self.assertEqual(res.total_failed, 1)
        self.assertIn("Forbidden", res.results[0].error)

    def test_06_role_authorization_treatment_sync(self):
        """Farmer Ramesh cannot sync veterinary treatments."""
        treatment_req = SyncPushRequest(
            mutations=[
                SyncMutation(
                    mutation_id=str(uuid.uuid4()),
                    idempotency_key=f"idemp_{uuid.uuid4()}",
                    entity_type="treatment",
                    action="create",
                    payload={
                        "animal_id": 1,
                        "treatment_date": "2026-10-10",
                        "treatment_description": "Unauthorized treatment attempt"
                    }
                )
            ]
        )

        res = push_offline_mutations(treatment_req, db=self.db, current_user=self.farmer_ramesh)
        self.assertEqual(res.total_failed, 1)
        self.assertIn("Veterinarians", res.results[0].error)

    def test_07_veterinarian_can_sync_treatment(self):
        """Veterinarian Dr. Verma can sync clinical treatments."""
        treatment_req = SyncPushRequest(
            mutations=[
                SyncMutation(
                    mutation_id=str(uuid.uuid4()),
                    idempotency_key=f"idemp_{uuid.uuid4()}",
                    entity_type="treatment",
                    action="create",
                    payload={
                        "animal_id": 1,
                        "treatment_date": "2026-10-10",
                        "treatment_description": "Administered restorative electrolyte therapy",
                        "status": "Ongoing"
                    }
                )
            ]
        )

        res = push_offline_mutations(treatment_req, db=self.db, current_user=self.vet_dr_verma)
        self.assertEqual(res.total_synced, 1)
        self.assertEqual(res.total_failed, 0)


if __name__ == "__main__":
    unittest.main()
