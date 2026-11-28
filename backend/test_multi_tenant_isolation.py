import os
import sys
import unittest
import uuid
import datetime
from fastapi import HTTPException

# Ensure workspace root in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.test_db_config import create_test_db
from backend.app.models.all_models import (
    User, Farm, Livestock, HealthRecord, AIPrediction, HealthAlert,
    Vaccination, FeedingRecord, IdempotencyRecord
)
from backend.app.schemas.all_schemas import (
    LivestockCreate, LivestockUpdate, HealthRecordCreate, FeedingRecordCreate
)
from backend.app.routers.livestock import (
    list_livestock, get_livestock, create_livestock, update_livestock, delete_livestock
)
from backend.app.routers.farms import get_farm
from backend.app.routers.health_records import list_health_records, create_health_record
from backend.app.routers.feeding_records import list_feeding_records, create_feeding_record
from backend.app.routers.vaccines import list_vaccinations
from backend.app.routers.diseases import list_disease_history
from backend.app.routers.treatments import list_treatments
from backend.app.routers.ai_predictions import list_predictions
from backend.app.routers.health_alerts import list_alerts
from backend.app.routers.reports import export_health_records_csv
from backend.app.routers.users import list_users
from backend.app.routers.sync import push_offline_mutations, SyncPushRequest, SyncMutation


class TestMultiTenantIsolation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Create a fully isolated in-memory database — the dev DB is never touched.
        cls.test_engine, cls.TestSession, cls.seed_info = create_test_db()
        cls.db = cls.TestSession()

        # Lookup seeded users (these exist only in the test DB)
        cls.farmer_ramesh = cls.db.query(User).filter(User.email == "ramesh@greenvalley.com").first()
        cls.vet_verma = cls.db.query(User).filter(User.email == "dr.verma@livestockvet.org").first()
        cls.admin_user = cls.db.query(User).filter(User.email == "admin@smartlivestock.com").first()

        cls.farm_ramesh = cls.db.query(Farm).filter(Farm.farmer_id == cls.farmer_ramesh.user_id).first()
        cls.animal_ramesh = cls.db.query(Livestock).filter(Livestock.farm_id == cls.farm_ramesh.farm_id).first()

        # Create isolated second farmer and farm for multi-tenant testing
        cls.second_farmer = User(
            full_name="Second Test Farmer",
            email=f"second_farmer_{uuid.uuid4().hex[:6]}@isolated-test.local",
            password_hash="mock_hash",
            role="FARMER"
        )
        cls.db.add(cls.second_farmer)
        cls.db.commit()
        cls.db.refresh(cls.second_farmer)

        cls.second_farm = Farm(
            farmer_id=cls.second_farmer.user_id,
            farm_name="Second Test Farm",
            location="Plot 40",
            city="Karnal",
            state="Haryana",
            total_area=35.0
        )
        cls.db.add(cls.second_farm)
        cls.db.commit()
        cls.db.refresh(cls.second_farm)

        cls.second_animal = Livestock(
            farm_id=cls.second_farm.farm_id,
            tag_number=f"TEST-FARM2-{uuid.uuid4().hex[:4].upper()}",
            species="Cow",
            breed="Gir",
            gender="Female",
            date_of_birth=datetime.date(2022, 1, 1),
            current_weight=430.0,
            status="Healthy",
            acquisition_date=datetime.date(2022, 2, 1)
        )
        cls.db.add(cls.second_animal)
        cls.db.commit()
        cls.db.refresh(cls.second_animal)

    @classmethod
    def tearDownClass(cls):
        # Close session and dispose engine — the in-memory DB is automatically discarded.
        cls.db.close()
        cls.test_engine.dispose()

    def test_01_livestock_registry_data_isolation(self):
        """Farmer Ramesh only sees Farm 1 livestock; Second Farmer only sees Farm 2 livestock."""
        res_r = list_livestock(search=None, species=None, status_filter=None, farm_id=None, db=self.db, current_user=self.farmer_ramesh)
        res_s = list_livestock(search=None, species=None, status_filter=None, farm_id=None, db=self.db, current_user=self.second_farmer)

        farm_ids_r = {a["farm_id"] for a in res_r}
        farm_ids_s = {a["farm_id"] for a in res_s}

        self.assertTrue(all(fid == self.farm_ramesh.farm_id for fid in farm_ids_r))
        self.assertTrue(all(fid == self.second_farm.farm_id for fid in farm_ids_s))

    def test_02_animal_detail_idor_prevention(self):
        """Farmer Ramesh cannot fetch details of second farmer's animal via ID."""
        # Own animal succeeds
        res_own = get_livestock(animal_id=self.animal_ramesh.animal_id, db=self.db, current_user=self.farmer_ramesh)
        self.assertEqual(res_own["animal_id"], self.animal_ramesh.animal_id)

        # Other farmer's animal raises 403 Forbidden
        with self.assertRaises(HTTPException) as cm:
            get_livestock(animal_id=self.second_animal.animal_id, db=self.db, current_user=self.farmer_ramesh)
        self.assertEqual(cm.exception.status_code, 403)

    def test_03_farm_detail_idor_prevention(self):
        """Farmer Ramesh cannot access second farmer's farm by farm ID."""
        with self.assertRaises(HTTPException) as cm:
            get_farm(farm_id=self.second_farm.farm_id, db=self.db, current_user=self.farmer_ramesh)
        self.assertEqual(cm.exception.status_code, 403)

    def test_04_health_records_isolation(self):
        """Health records returned to each farmer belong strictly to their own animals."""
        res_r = list_health_records(animal_id=None, limit=50, db=self.db, current_user=self.farmer_ramesh)
        res_s = list_health_records(animal_id=None, limit=50, db=self.db, current_user=self.second_farmer)

        animal_ids_r = {a.animal_id for a in self.db.query(Livestock).filter(Livestock.farm_id == self.farm_ramesh.farm_id).all()}

        for rec in res_r:
            self.assertIn(rec["animal_id"], animal_ids_r)
        self.assertEqual(len(res_s), 0)

    def test_05_feeding_records_isolation(self):
        """Feeding records returned to each farmer belong strictly to their own animals."""
        res_r = list_feeding_records(animal_id=None, limit=50, db=self.db, current_user=self.farmer_ramesh)
        res_s = list_feeding_records(animal_id=None, limit=50, db=self.db, current_user=self.second_farmer)

        animal_ids_r = {a.animal_id for a in self.db.query(Livestock).filter(Livestock.farm_id == self.farm_ramesh.farm_id).all()}

        for rec in res_r:
            self.assertIn(rec["animal_id"], animal_ids_r)
        self.assertEqual(len(res_s), 0)

    def test_06_vaccinations_isolation(self):
        """Vaccination records returned to each farmer belong strictly to their own animals."""
        res_r = list_vaccinations(animal_id=None, due_within_days=None, db=self.db, current_user=self.farmer_ramesh)
        res_s = list_vaccinations(animal_id=None, due_within_days=None, db=self.db, current_user=self.second_farmer)

        animal_ids_r = {a.animal_id for a in self.db.query(Livestock).filter(Livestock.farm_id == self.farm_ramesh.farm_id).all()}

        for rec in res_r:
            self.assertIn(rec["animal_id"], animal_ids_r)
        self.assertEqual(len(res_s), 0)

    def test_07_disease_history_and_treatments_isolation(self):
        """Disease histories and clinical treatments returned are isolated to each farmer's livestock."""
        dh_r = list_disease_history(animal_id=None, db=self.db, current_user=self.farmer_ramesh)
        tr_r = list_treatments(animal_id=None, status_filter=None, db=self.db, current_user=self.farmer_ramesh)

        animal_ids_r = {a.animal_id for a in self.db.query(Livestock).filter(Livestock.farm_id == self.farm_ramesh.farm_id).all()}
        for rec in dh_r:
            self.assertIn(rec["animal_id"], animal_ids_r)
        for rec in tr_r:
            self.assertIn(rec["animal_id"], animal_ids_r)

    def test_08_ai_predictions_and_health_alerts_isolation(self):
        """AI predictions and alerts are isolated to each farmer's livestock."""
        preds_r = list_predictions(animal_id=None, risk=None, db=self.db, current_user=self.farmer_ramesh)
        alerts_r = list_alerts(animal_id=None, status_filter=None, severity=None, db=self.db, current_user=self.farmer_ramesh)

        animal_ids_r = {a.animal_id for a in self.db.query(Livestock).filter(Livestock.farm_id == self.farm_ramesh.farm_id).all()}
        for p in preds_r:
            self.assertIn(p["animal_id"], animal_ids_r)
        for a in alerts_r:
            self.assertIn(a["animal_id"], animal_ids_r)

    def test_09_cannot_modify_or_delete_other_farmers_animal(self):
        """Farmer Ramesh cannot update or delete second farmer's animal."""
        # Attempt update
        update_payload = LivestockUpdate(breed="Hacked Breed")
        with self.assertRaises(HTTPException) as cm:
            update_livestock(animal_id=self.second_animal.animal_id, payload=update_payload, db=self.db, current_user=self.farmer_ramesh)
        self.assertEqual(cm.exception.status_code, 403)

        # Attempt delete
        with self.assertRaises(HTTPException) as cm:
            delete_livestock(animal_id=self.second_animal.animal_id, db=self.db, current_user=self.farmer_ramesh)
        self.assertEqual(cm.exception.status_code, 403)

    def test_10_cannot_create_animal_on_other_farmers_farm(self):
        """Farmer Ramesh cannot register a new animal under second farmer's farm_id."""
        tag = f"ROGUE-{uuid.uuid4().hex[:6].upper()}"
        payload = LivestockCreate(
            farm_id=self.second_farm.farm_id,
            tag_number=tag,
            species="Cow",
            breed="Gir",
            gender="Female",
            date_of_birth=datetime.date(2023, 1, 1),
            current_weight=400.0,
            status="Healthy",
            acquisition_date=datetime.date(2023, 1, 10)
        )
        with self.assertRaises(HTTPException) as cm:
            create_livestock(payload=payload, db=self.db, current_user=self.farmer_ramesh)
        self.assertEqual(cm.exception.status_code, 403)

    def test_11_cannot_inject_records_on_other_farmers_animal(self):
        """Farmer Ramesh cannot log health vitals or feeding records for second farmer's animal."""
        # Health record injection attempt
        hr_payload = HealthRecordCreate(
            animal_id=self.second_animal.animal_id,
            body_temperature=39.0,
            heart_rate=75,
            activity_level="NORMAL",
            food_intake=12.0,
            water_intake=40.0,
            weight=480.0
        )
        with self.assertRaises(HTTPException) as cm:
            create_health_record(payload=hr_payload, db=self.db, current_user=self.farmer_ramesh)
        self.assertEqual(cm.exception.status_code, 403)

        # Feeding record injection attempt
        feed_payload = FeedingRecordCreate(
            animal_id=self.second_animal.animal_id,
            feed_type="Concentrate",
            quantity=10.0,
            water_quantity=25.0
        )
        with self.assertRaises(HTTPException) as cm:
            create_feeding_record(payload=feed_payload, db=self.db, current_user=self.farmer_ramesh)
        self.assertEqual(cm.exception.status_code, 403)

    def test_12_reports_csv_isolation(self):
        """CSV export only contains records of the requesting farmer's livestock."""
        res_csv_r = export_health_records_csv(db=self.db, current_user=self.farmer_ramesh)
        self.assertNotIn(self.second_animal.tag_number, res_csv_r.body.decode('utf-8'))

    def test_13_offline_sync_correct_assignment_and_isolation(self):
        """Offline synced mutations are validated against the farmer's farm and strictly isolated."""
        test_tag = f"SYNC-TENANT-{uuid.uuid4().hex[:6].upper()}"
        temp_uuid = f"local_aid_{uuid.uuid4()}"
        idemp_key = f"idemp_{uuid.uuid4()}"

        # 1. Farmer Ramesh syncs an animal on his farm (farm 1)
        sync_payload = SyncPushRequest(
            mutations=[
                SyncMutation(
                    mutation_id=str(uuid.uuid4()),
                    idempotency_key=idemp_key,
                    entity_type="livestock",
                    action="create",
                    client_uuid=temp_uuid,
                    payload={
                        "farm_id": self.farm_ramesh.farm_id,
                        "tag_number": test_tag,
                        "species": "Cow",
                        "breed": "Holstein",
                        "gender": "Female",
                        "date_of_birth": "2023-01-01",
                        "current_weight": 460.0,
                        "status": "Healthy",
                        "acquisition_date": "2023-02-01"
                    }
                )
            ]
        )
        res_sync = push_offline_mutations(sync_payload, db=self.db, current_user=self.farmer_ramesh)
        self.assertEqual(res_sync.total_synced, 1)
        created_animal_id = res_sync.results[0].server_id

        # 2. Farmer Ramesh syncs a high vitals record generating AI prediction & alert
        idemp_hr = f"idemp_{uuid.uuid4()}"
        hr_sync = SyncPushRequest(
            mutations=[
                SyncMutation(
                    mutation_id=str(uuid.uuid4()),
                    idempotency_key=idemp_hr,
                    entity_type="health_record",
                    action="create",
                    payload={
                        "animal_id": created_animal_id,
                        "body_temperature": 41.5,
                        "heart_rate": 115,
                        "activity_level": "LOW",
                        "food_intake": 2.0,
                        "water_intake": 8.0,
                        "weight": 450.0,
                        "symptoms": "High fever, shivering"
                    }
                )
            ]
        )
        res_hr_sync = push_offline_mutations(hr_sync, db=self.db, current_user=self.farmer_ramesh)
        self.assertEqual(res_hr_sync.total_synced, 1)

        # 3. Verify Ramesh can view this animal and prediction
        r_pred = list_predictions(animal_id=created_animal_id, risk=None, db=self.db, current_user=self.farmer_ramesh)
        self.assertGreater(len(r_pred), 0)

        # 4. Verify Second Farmer CANNOT view Ramesh's new synced animal or its records
        s_animals = list_livestock(search=None, species=None, status_filter=None, farm_id=None, db=self.db, current_user=self.second_farmer)
        self.assertNotIn(test_tag, [a["tag_number"] for a in s_animals])

        s_pred = list_predictions(animal_id=created_animal_id, risk=None, db=self.db, current_user=self.second_farmer)
        self.assertEqual(len(s_pred), 0)

        # 5. Verify Second Farmer CANNOT sync mutations targeting Ramesh's animal
        rogue_sync = SyncPushRequest(
            mutations=[
                SyncMutation(
                    mutation_id=str(uuid.uuid4()),
                    idempotency_key=f"idemp_{uuid.uuid4()}",
                    entity_type="health_record",
                    action="create",
                    payload={
                        "animal_id": created_animal_id,
                        "body_temperature": 38.5,
                        "heart_rate": 70,
                        "activity_level": "NORMAL",
                        "food_intake": 14.0,
                        "water_intake": 40.0,
                        "weight": 460.0
                    }
                )
            ]
        )
        res_rogue = push_offline_mutations(rogue_sync, db=self.db, current_user=self.second_farmer)
        self.assertEqual(res_rogue.total_failed, 1)
        self.assertIn("403", res_rogue.results[0].error)

    def test_14_admin_and_veterinarian_cross_farm_access_preserved(self):
        """Admin and Veterinarian users retain cross-farm access across all livestock and clinical records."""
        # Veterinarian can access both Ramesh and Second Farmer animals
        v_a1 = get_livestock(animal_id=self.animal_ramesh.animal_id, db=self.db, current_user=self.vet_verma)
        v_a2 = get_livestock(animal_id=self.second_animal.animal_id, db=self.db, current_user=self.vet_verma)
        self.assertEqual(v_a1["animal_id"], self.animal_ramesh.animal_id)
        self.assertEqual(v_a2["animal_id"], self.second_animal.animal_id)

        # Veterinarian sees clinical records
        v_all_hr = list_health_records(animal_id=None, limit=50, db=self.db, current_user=self.vet_verma)
        self.assertGreater(len(v_all_hr), 0)

        # Admin can access user management
        admin_users = list_users(db=self.db, current_user=self.admin_user)
        self.assertGreater(len(admin_users), 1)


if __name__ == "__main__":
    unittest.main()
