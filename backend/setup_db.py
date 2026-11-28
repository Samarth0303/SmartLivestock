import os
import sys
import datetime

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.app.database.connection import engine, SessionLocal, Base
from backend.app.models import (
    User, Farm, Livestock, Veterinarian, HealthRecord, FeedingRecord,
    Disease, DiseaseHistory, Vaccine, Vaccination, Medicine, Treatment,
    AIPrediction, HealthAlert, SensorReading
)
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

from sqlalchemy import text

def migrate_livestock_species_enum(target_engine=None):
    """
    Safely and idempotently modifies livestock.species enum in MySQL to include 'Poultry'.
    - Checks information_schema first to verify whether 'Poultry' is already present.
    - SQLite does not enforce column-level ENUM constraints and uses VARCHAR(7) which supports 'Poultry' directly.
    - Preserves all existing records.
    """
    if target_engine is None:
        target_engine = engine

    from backend.app.database.connection import ACTIVE_DB_DIALECT
    dialect = getattr(target_engine.dialect, 'name', ACTIVE_DB_DIALECT)

    if dialect == "mysql":
        with target_engine.connect() as conn:
            try:
                col_check = conn.execute(text(
                    "SELECT COLUMN_TYPE FROM information_schema.COLUMNS "
                    "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'livestock' AND COLUMN_NAME = 'species'"
                )).fetchone()
                if col_check and "Poultry" in str(col_check[0]):
                    print("    [Migration Info] MySQL livestock.species enum already includes 'Poultry'.")
                    return {"status": "already_applied", "column_type": str(col_check[0])}

                conn.execute(text(
                    "ALTER TABLE livestock MODIFY COLUMN species "
                    "ENUM('Cow','Buffalo','Goat','Sheep','Poultry') NOT NULL"
                ))
                conn.commit()
                print("    [Migration] Livestock species enum now includes 'Poultry'.")
                return {"status": "applied"}
            except Exception as me:
                print(f"    [Migration Notice] Poultry enum migration: {me}")
                return {"status": "error", "error": str(me)}
    else:
        print(f"    [Migration Info] Dialect '{dialect}' has no column-level ENUM restriction. Handled via SQLAlchemy model.")
        return {"status": "skipped", "dialect": dialect}

def init_db(run_migrations: bool = False):
    print("=" * 60)
    print(" SmartLivestock - Database Setup & Seeding")
    print("=" * 60)

    print("[1] Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("    Tables created successfully.")

    if run_migrations:
        # Lightweight migration check for schema evolution without table drops
        with engine.connect() as conn:
            try:
                conn.execute(text("SELECT updated_at FROM livestock LIMIT 1"))
            except Exception:
                try:
                    conn.execute(text("ALTER TABLE livestock ADD COLUMN updated_at DATETIME"))
                    conn.commit()
                    print("    [Migration] Successfully added 'updated_at' column to livestock table.")
                except Exception as me:
                    print(f"    [Migration Notice] {me}")

        # Idempotent species enum migration
        migrate_livestock_species_enum(engine)

    db = SessionLocal()
    try:

        # Check if users already exist
        if db.query(User).first():
            print("[2] Database already contains data. Skipping default seeding.")
            print("=" * 60)
            return

        print("[2] Seeding initial database records...")
        
        default_pwd_hash = hash_password("Password123!")

        # 1. Users
        admin = User(user_id=1, full_name="System Administrator", email="admin@smartlivestock.com", password_hash=default_pwd_hash, phone="+19876543210", role="ADMIN")
        farmer1 = User(user_id=2, full_name="Ramesh Kumar", email="ramesh@greenvalley.com", password_hash=default_pwd_hash, phone="+919876543210", role="FARMER")
        farmer2 = User(user_id=3, full_name="Suresh Patel", email="suresh@sunshinedairy.com", password_hash=default_pwd_hash, phone="+919876543211", role="FARMER")
        farmer3 = User(user_id=4, full_name="Anita Sharma", email="anita@highlandcattle.com", password_hash=default_pwd_hash, phone="+919876543212", role="FARMER")
        vet1_user = User(user_id=5, full_name="Dr. Rajesh Verma", email="dr.verma@livestockvet.org", password_hash=default_pwd_hash, phone="+919876543213", role="VETERINARIAN")
        vet2_user = User(user_id=6, full_name="Dr. Priya Nair", email="dr.nair@animalcare.org", password_hash=default_pwd_hash, phone="+919876543214", role="VETERINARIAN")

        db.add_all([admin, farmer1, farmer2, farmer3, vet1_user, vet2_user])
        db.commit()

        # 2. Veterinarians
        vet1 = Veterinarian(veterinarian_id=1, user_id=5, specialization="Bovine & Large Animal Surgery", license_number="VET-LIC-2018-8841", experience_years=8)
        vet2 = Veterinarian(veterinarian_id=2, user_id=6, specialization="Livestock Epidemiology & Disease Control", license_number="VET-LIC-2020-9932", experience_years=5)
        db.add_all([vet1, vet2])

        # 3. Farms
        farm1 = Farm(farm_id=1, farmer_id=2, farm_name="Green Valley Dairy Farm", location="NH-48, Sector 12", city="Anand", state="Gujarat", total_area=25.50)
        farm2 = Farm(farm_id=2, farmer_id=3, farm_name="Sunshine Meadows Farm", location="Village Plot 40, Rural Post", city="Karnal", state="Haryana", total_area=40.00)
        farm3 = Farm(farm_id=3, farmer_id=4, farm_name="Highland Organic Livestock", location="Hilltop Road, Zone B", city="Pune", state="Maharashtra", total_area=18.75)
        db.add_all([farm1, farm2, farm3])

        # 4. Livestock (20 animals)
        animals_data = [
            (1, 1, 'COW-101', 'Cow', 'Holstein Friesian', 'Female', '2021-03-15', 520.00, 'Healthy', '2021-04-01'),
            (2, 1, 'COW-102', 'Cow', 'Jersey', 'Female', '2020-11-10', 485.50, 'Under Observation', '2020-12-05'),
            (3, 1, 'COW-103', 'Cow', 'Gir', 'Female', '2022-01-20', 430.00, 'Sick', '2022-02-15'),
            (4, 1, 'COW-104', 'Cow', 'Sahiwal', 'Female', '2021-07-05', 460.00, 'Healthy', '2021-08-01'),
            (5, 1, 'BUF-105', 'Buffalo', 'Murrah', 'Female', '2019-05-12', 610.00, 'Healthy', '2019-06-01'),
            (6, 1, 'BUF-106', 'Buffalo', 'Jafarabadi', 'Female', '2020-08-25', 640.00, 'Recovered', '2020-09-10'),
            (7, 2, 'COW-201', 'Cow', 'Holstein Friesian', 'Female', '2022-05-14', 510.00, 'Healthy', '2022-06-01'),
            (8, 2, 'COW-202', 'Cow', 'Red Sindhi', 'Female', '2021-09-30', 445.00, 'Healthy', '2021-10-15'),
            (9, 2, 'BUF-203', 'Buffalo', 'Nili-Ravi', 'Female', '2020-02-18', 590.00, 'Under Observation', '2020-03-01'),
            (10, 2, 'BUF-204', 'Buffalo', 'Murrah', 'Female', '2021-12-01', 570.00, 'Healthy', '2022-01-10'),
            (11, 2, 'GOT-205', 'Goat', 'Beetal', 'Male', '2023-01-10', 45.00, 'Healthy', '2023-02-01'),
            (12, 2, 'GOT-206', 'Goat', 'Jamnapari', 'Female', '2023-03-22', 38.50, 'Healthy', '2023-04-05'),
            (13, 3, 'COW-301', 'Cow', 'Jersey', 'Female', '2021-06-18', 475.00, 'Healthy', '2021-07-01'),
            (14, 3, 'COW-302', 'Cow', 'Gir', 'Female', '2022-04-09', 420.00, 'Sick', '2022-05-01'),
            (15, 3, 'SHP-303', 'Sheep', 'Marwari', 'Female', '2023-02-11', 32.00, 'Healthy', '2023-03-01'),
            (16, 3, 'SHP-304', 'Sheep', 'Deccani', 'Male', '2023-04-15', 35.50, 'Healthy', '2023-05-10'),
            (17, 3, 'GOT-305', 'Goat', 'Sirohi', 'Female', '2022-10-05', 41.00, 'Healthy', '2022-11-01'),
            (18, 3, 'COW-306', 'Cow', 'Sahiwal', 'Female', '2020-09-12', 490.00, 'Healthy', '2020-10-01'),
            (19, 1, 'COW-107', 'Cow', 'Holstein Friesian', 'Male', '2022-08-20', 550.00, 'Healthy', '2022-09-01'),
            (20, 2, 'BUF-207', 'Buffalo', 'Bhadawari', 'Female', '2021-01-15', 580.00, 'Healthy', '2021-02-01')
        ]

        livestock_objs = []
        for aid, fid, tag, sp, br, gen, dob, wt, st, acq in animals_data:
            l = Livestock(
                animal_id=aid, farm_id=fid, tag_number=tag, species=sp, breed=br, gender=gen,
                date_of_birth=datetime.datetime.strptime(dob, "%Y-%m-%d").date(),
                current_weight=wt, status=st,
                acquisition_date=datetime.datetime.strptime(acq, "%Y-%m-%d").date()
            )
            livestock_objs.append(l)
        db.add_all(livestock_objs)

        # 5. Master Catalogs (Diseases, Vaccines, Medicines)
        diseases = [
            Disease(disease_id=1, disease_name="Bovine Fever", description="Acute viral infection causing high body temperature.", common_symptoms="High temperature, loss of appetite", severity="HIGH"),
            Disease(disease_id=2, disease_name="Foot and Mouth Disease (FMD)", description="Highly contagious viral disease.", common_symptoms="Blisters on feet/mouth, drooling", severity="CRITICAL"),
            Disease(disease_id=3, disease_name="Mastitis", description="Udder inflammation in dairy cows.", common_symptoms="Swollen udder, milk clots, fever", severity="HIGH"),
            Disease(disease_id=4, disease_name="Bovine Respiratory Infection", description="Respiratory syncytial virus.", common_symptoms="Coughing, nasal discharge, labored breathing", severity="MEDIUM"),
            Disease(disease_id=5, disease_name="Digestive Disorder / Rumen Acidosis", description="Digestive upset from grain changes.", common_symptoms="Bloating, diarrhea, lethargy", severity="MEDIUM"),
            Disease(disease_id=6, disease_name="Parasite Infection (Worms)", description="Internal parasite infestation.", common_symptoms="Weight loss, dull coat, diarrhea", severity="LOW")
        ]
        db.add_all(diseases)

        vaccines = [
            Vaccine(vaccine_id=1, vaccine_name="FMD Vaccine (Raksha-OV)", description="Protection against Foot & Mouth Disease", recommended_interval_days=180),
            Vaccine(vaccine_id=2, vaccine_name="HS & BQ Combined Vaccine", description="Hemorrhagic Septicemia & Black Quarter defense", recommended_interval_days=365),
            Vaccine(vaccine_id=3, vaccine_name="Brucellosis Strain 19", description="Preventive vaccine against bovine brucellosis", recommended_interval_days=365),
            Vaccine(vaccine_id=4, vaccine_name="PPR Vaccine (Goat & Sheep)", description="Peste des Petits Ruminants protection", recommended_interval_days=365),
            Vaccine(vaccine_id=5, vaccine_name="Anthrax Spore Vaccine", description="Protects against Bacillus anthracis", recommended_interval_days=365)
        ]
        db.add_all(vaccines)

        medicines = [
            Medicine(medicine_id=1, medicine_name="Oxytetracycline Injection 10%", medicine_type="Antibiotic", description="Broad-spectrum antibiotic for bacterial & respiratory illness."),
            Medicine(medicine_id=2, medicine_name="Meloxicam Oral Suspension", medicine_type="Analgesic / Anti-inflammatory", description="Non-steroidal anti-inflammatory for fever and pain."),
            Medicine(medicine_id=3, medicine_name="Ceftriaxone Sodium 3g", medicine_type="Antibiotic", description="Cephalosporin antibiotic for severe systemic and udder infections."),
            Medicine(medicine_id=4, medicine_name="Albendazole Oral Suspension", medicine_type="Dewormer", description="Broad-spectrum anthelmintic for stomach worms."),
            Medicine(medicine_id=5, medicine_name="Multivitamin & Liver Extract", medicine_type="Supplement", description="Tonic for appetite stimulation and recovery.")
        ]
        db.add_all(medicines)
        db.commit()

        # 6. Health Records
        hr_data = [
            (1, 1, 38.5, 65, 'NORMAL', 14.5, 45.0, 518.0, 'None', 'Normal morning checkup'),
            (2, 1, 38.6, 68, 'NORMAL', 15.0, 46.0, 519.5, 'None', 'Good milk production'),
            (3, 1, 38.4, 64, 'NORMAL', 15.2, 47.0, 520.0, 'None', 'Routine observation clear'),
            (4, 2, 38.8, 70, 'NORMAL', 12.0, 40.0, 488.0, 'Mild coughing', 'Observed slight cough'),
            (5, 2, 39.4, 78, 'LOW', 9.5, 32.0, 486.0, 'Fever, reduced appetite', 'Temperature elevated'),
            (6, 2, 39.2, 75, 'LOW', 10.0, 35.0, 485.5, 'Slight nasal discharge', 'Monitored by farm hand'),
            (7, 3, 39.0, 72, 'NORMAL', 11.0, 38.0, 432.0, 'Udder tenderness', 'Early stage udder swelling'),
            (8, 3, 40.2, 92, 'LOW', 6.0, 22.0, 431.0, 'High fever, hard swollen udder, lethargy', 'Critical vitals drop'),
            (9, 3, 40.1, 90, 'LOW', 6.5, 24.0, 430.0, 'Persistent fever, milk clots', 'Under active vet treatment'),
            (10, 14, 39.9, 88, 'LOW', 7.5, 25.0, 422.0, 'High fever, heavy breathing', 'Sick condition'),
            (11, 14, 40.0, 89, 'LOW', 7.0, 23.0, 420.0, 'Persistent respiratory distress', 'Under vet treatment')
        ]
        hr_objs = []
        for hrid, aid, temp, hr, act, food, water, wt, sym, nts in hr_data:
            rec = HealthRecord(
                health_record_id=hrid, animal_id=aid, recorded_at=datetime.datetime.utcnow() - datetime.timedelta(days=(12-hrid)),
                body_temperature=temp, heart_rate=hr, activity_level=act, food_intake=food, water_intake=water, weight=wt, symptoms=sym, notes=nts
            )
            hr_objs.append(rec)
        db.add_all(hr_objs)
        db.commit()

        # 7. Vaccinations (With upcoming due dates)
        today = datetime.date.today()
        vax_data = [
            (1, 1, 1, 5, today - datetime.timedelta(days=173), today + datetime.timedelta(days=7), 'FMD booster due in 7 days'),
            (2, 2, 1, 5, today - datetime.timedelta(days=173), today + datetime.timedelta(days=7), 'FMD booster due in 7 days'),
            (3, 3, 3, 5, today - datetime.timedelta(days=362), today + datetime.timedelta(days=3), 'Brucellosis due in 3 days'),
            (4, 4, 2, 5, today - datetime.timedelta(days=300), today + datetime.timedelta(days=65), 'HS & BQ intact'),
            (5, 7, 1, 6, today - datetime.timedelta(days=178), today + datetime.timedelta(days=2), 'FMD booster due in 2 days')
        ]
        vax_objs = []
        for vxid, aid, vcid, adm, vxd, nextd, nts in vax_data:
            vax = Vaccination(vaccination_id=vxid, animal_id=aid, vaccine_id=vcid, administered_by=adm, vaccination_date=vxd, next_due_date=nextd, notes=nts)
            vax_objs.append(vax)
        db.add_all(vax_objs)

        # 8. Disease History & Treatments
        dh = DiseaseHistory(history_id=1, animal_id=3, disease_id=3, diagnosed_by=5, diagnosis_date=today - datetime.timedelta(days=2), symptoms="High fever, swollen udder", diagnosis_notes="Acute Mastitis", status="Active")
        dh2 = DiseaseHistory(history_id=2, animal_id=14, disease_id=4, diagnosed_by=6, diagnosis_date=today - datetime.timedelta(days=3), symptoms="Heavy breathing, fever", diagnosis_notes="Respiratory Infection", status="Active")
        db.add_all([dh, dh2])

        t1 = Treatment(treatment_id=1, animal_id=3, veterinarian_id=1, disease_id=3, treatment_date=today - datetime.timedelta(days=2), treatment_description="Intramammary and systemic antibiotic course", medicine_id=3, dosage="3g IV daily", duration="5 days", status="Ongoing", notes="Quarantine stall")
        t2 = Treatment(treatment_id=2, animal_id=14, veterinarian_id=2, disease_id=4, treatment_date=today - datetime.timedelta(days=3), treatment_description="Respiratory antibiotic treatment", medicine_id=1, dosage="20ml IM daily", duration="5 days", status="Ongoing", notes="Monitor breathing")
        db.add_all([t1, t2])

        # 9. AI Predictions & Alerts
        p1 = AIPrediction(prediction_id=1, animal_id=3, health_record_id=8, predicted_risk='HIGH', risk_score=92.50, possible_condition='High Risk of Acute Mastitis / Febrile Illness')
        p2 = AIPrediction(prediction_id=2, animal_id=14, health_record_id=10, predicted_risk='HIGH', risk_score=88.40, possible_condition='High Risk of Bovine Respiratory Infection')
        db.add_all([p1, p2])

        al1 = HealthAlert(alert_id=1, animal_id=3, prediction_id=1, alert_type='AI_HIGH_RISK', severity='CRITICAL', message='CRITICAL RISK ALERT: Animal COW-103 temp 40.2C with 92.5% AI risk score for Mastitis. Immediate vet intervention required.', status='OPEN')
        al2 = HealthAlert(alert_id=2, animal_id=14, prediction_id=2, alert_type='AI_HIGH_RISK', severity='HIGH', message='HIGH RISK ALERT: Animal COW-302 shows severe respiratory distress with 88.4% AI risk score.', status='OPEN')
        db.add_all([al1, al2])

        db.commit()
        print("    Database seeded with demo users, farms, livestock, health records, AI predictions, and alerts.")
        print("=" * 60)

    except Exception as e:
        db.rollback()
        print(f"[Error] Database seeding failed: {e}")
    finally:
        db.close()

if __name__ == '__main__':
    init_db(run_migrations=True)
