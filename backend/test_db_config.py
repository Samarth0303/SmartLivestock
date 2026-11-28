"""
Isolated in-memory SQLite test database configuration.

Provides a fully independent database engine, session factory, and seed
function so that test suites NEVER read from or write to the development
database (smartlivestock.db).

Usage in test files:
    from backend.test_db_config import create_test_db

    class MyTestCase(unittest.TestCase):
        @classmethod
        def setUpClass(cls):
            cls.test_engine, cls.TestSession, cls.seed = create_test_db()
            cls.db = cls.TestSession()

        @classmethod
        def tearDownClass(cls):
            cls.db.close()
            cls.test_engine.dispose()
"""

import datetime
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from passlib.context import CryptContext

from backend.app.database.connection import Base
# Import all models so Base.metadata knows every table
from backend.app.models.all_models import (   # noqa: F401
    User, Farm, Livestock, Veterinarian, HealthRecord, FeedingRecord,
    Disease, DiseaseHistory, Vaccine, Vaccination, Medicine, Treatment,
    AIPrediction, HealthAlert, SensorReading, IdempotencyRecord
)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _hash_pw(password: str) -> str:
    return pwd_context.hash(password)


def _seed_test_db(session):
    """Populate the test database with the minimum data needed by both test suites.

    Mirrors the three retained accounts, Farm #1, a small set of livestock,
    master catalogs, and a few health records / predictions / alerts so that
    list-isolation and authorization tests are meaningful.
    """
    default_pwd = _hash_pw("Password123!")

    # ── Users ───────────────────────────────────────────────────────────
    admin = User(
        user_id=1, full_name="System Administrator",
        email="admin@smartlivestock.com", password_hash=default_pwd,
        phone="+19876543210", role="ADMIN"
    )
    farmer_ramesh = User(
        user_id=2, full_name="Ramesh Kumar",
        email="ramesh@greenvalley.com", password_hash=default_pwd,
        phone="+919876543210", role="FARMER"
    )
    vet_verma = User(
        user_id=5, full_name="Dr. Rajesh Verma",
        email="dr.verma@livestockvet.org", password_hash=default_pwd,
        phone="+919876543213", role="VETERINARIAN"
    )
    session.add_all([admin, farmer_ramesh, vet_verma])
    session.commit()

    # ── Veterinarian Profile ────────────────────────────────────────────
    vet_profile = Veterinarian(
        veterinarian_id=1, user_id=5,
        specialization="Bovine & Large Animal Surgery",
        license_number="VET-LIC-2018-8841", experience_years=8
    )
    session.add(vet_profile)

    # ── Farms ───────────────────────────────────────────────────────────
    farm1 = Farm(
        farm_id=1, farmer_id=2, farm_name="Green Valley Dairy Farm",
        location="NH-48, Sector 12", city="Anand", state="Gujarat",
        total_area=25.50
    )
    session.add(farm1)

    # ── Livestock (6 animals – enough to exercise list/filter isolation) ─
    animals_data = [
        (1, 1, 'COW-101', 'Cow', 'Holstein Friesian', 'Female', '2021-03-15', 520.00, 'Healthy', '2021-04-01'),
        (2, 1, 'COW-102', 'Cow', 'Jersey', 'Female', '2020-11-10', 485.50, 'Under Observation', '2020-12-05'),
        (3, 1, 'COW-103', 'Cow', 'Gir', 'Female', '2022-01-20', 430.00, 'Sick', '2022-02-15'),
        (4, 1, 'COW-104', 'Cow', 'Sahiwal', 'Female', '2021-07-05', 460.00, 'Healthy', '2021-08-01'),
        (5, 1, 'BUF-105', 'Buffalo', 'Murrah', 'Female', '2019-05-12', 610.00, 'Healthy', '2019-06-01'),
        (6, 1, 'BUF-106', 'Buffalo', 'Jafarabadi', 'Female', '2020-08-25', 640.00, 'Recovered', '2020-09-10'),
    ]
    for aid, fid, tag, sp, br, gen, dob, wt, st, acq in animals_data:
        session.add(Livestock(
            animal_id=aid, farm_id=fid, tag_number=tag, species=sp,
            breed=br, gender=gen,
            date_of_birth=datetime.datetime.strptime(dob, "%Y-%m-%d").date(),
            current_weight=wt, status=st,
            acquisition_date=datetime.datetime.strptime(acq, "%Y-%m-%d").date()
        ))

    # ── Master Catalogs ─────────────────────────────────────────────────
    diseases = [
        Disease(disease_id=1, disease_name="Bovine Fever", description="Acute viral infection.", common_symptoms="High temperature, loss of appetite", severity="HIGH"),
        Disease(disease_id=2, disease_name="Foot and Mouth Disease (FMD)", description="Highly contagious.", common_symptoms="Blisters", severity="CRITICAL"),
        Disease(disease_id=3, disease_name="Mastitis", description="Udder inflammation.", common_symptoms="Swollen udder", severity="HIGH"),
    ]
    session.add_all(diseases)

    vaccines = [
        Vaccine(vaccine_id=1, vaccine_name="FMD Vaccine (Raksha-OV)", description="FMD protection", recommended_interval_days=180),
        Vaccine(vaccine_id=2, vaccine_name="HS & BQ Combined Vaccine", description="HS & BQ", recommended_interval_days=365),
    ]
    session.add_all(vaccines)

    medicines = [
        Medicine(medicine_id=1, medicine_name="Oxytetracycline Injection 10%", medicine_type="Antibiotic", description="Broad-spectrum."),
        Medicine(medicine_id=2, medicine_name="Meloxicam Oral Suspension", medicine_type="Analgesic / Anti-inflammatory", description="NSAID."),
    ]
    session.add_all(medicines)
    session.commit()

    # ── Health Records ──────────────────────────────────────────────────
    now = datetime.datetime.utcnow()
    hr_data = [
        (1, 1, 38.5, 65, 'NORMAL', 14.5, 45.0, 518.0, None, 'Normal'),
        (2, 2, 38.8, 70, 'NORMAL', 12.0, 40.0, 488.0, 'Mild coughing', 'Slight cough'),
        (3, 3, 40.2, 92, 'LOW', 6.0, 22.0, 431.0, 'High fever, swollen udder', 'Critical'),
    ]
    for hrid, aid, temp, hr, act, food, water, wt, sym, notes in hr_data:
        session.add(HealthRecord(
            health_record_id=hrid, animal_id=aid,
            recorded_at=now - datetime.timedelta(days=(4 - hrid)),
            body_temperature=temp, heart_rate=hr, activity_level=act,
            food_intake=food, water_intake=water, weight=wt,
            symptoms=sym, notes=notes
        ))

    # ── Vaccinations ────────────────────────────────────────────────────
    today = datetime.date.today()
    session.add(Vaccination(
        vaccination_id=1, animal_id=1, vaccine_id=1, administered_by=5,
        vaccination_date=today - datetime.timedelta(days=173),
        next_due_date=today + datetime.timedelta(days=7),
        notes="FMD booster due in 7 days"
    ))

    # ── Feeding Records ─────────────────────────────────────────────────
    session.add(FeedingRecord(
        feeding_id=1, animal_id=1, feed_type="Green Fodder",
        quantity=14.0, water_quantity=45.0
    ))

    # ── Disease History & Treatments ────────────────────────────────────
    session.add(DiseaseHistory(
        history_id=1, animal_id=3, disease_id=3, diagnosed_by=5,
        diagnosis_date=today - datetime.timedelta(days=2),
        symptoms="High fever, swollen udder", diagnosis_notes="Mastitis",
        status="Active"
    ))
    session.add(Treatment(
        treatment_id=1, animal_id=3, veterinarian_id=1, disease_id=3,
        treatment_date=today - datetime.timedelta(days=2),
        treatment_description="Antibiotic course", medicine_id=1,
        dosage="3g IV", duration="5 days", status="Ongoing"
    ))

    # ── AI Predictions & Alerts ─────────────────────────────────────────
    session.add(AIPrediction(
        prediction_id=1, animal_id=3, health_record_id=3,
        predicted_risk='HIGH', risk_score=92.50,
        possible_condition='High Risk of Acute Mastitis'
    ))
    session.add(HealthAlert(
        alert_id=1, animal_id=3, prediction_id=1,
        alert_type='AI_HIGH_RISK', severity='CRITICAL',
        message='CRITICAL: Animal COW-103 temp 40.2C risk 92.5%',
        status='OPEN'
    ))

    session.commit()


def create_test_db():
    """Create a fresh, isolated in-memory SQLite database with full schema and seed data.

    Returns:
        (engine, TestSessionLocal, seed_data_dict)
    """
    test_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False}
    )

    # Enable foreign key enforcement for SQLite (off by default)
    @event.listens_for(test_engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    # Create all tables from the shared Base metadata
    Base.metadata.create_all(bind=test_engine)

    TestSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=test_engine
    )

    # Seed with test data
    seed_session = TestSessionLocal()
    try:
        _seed_test_db(seed_session)
    finally:
        seed_session.close()

    return test_engine, TestSessionLocal, {
        "admin_email": "admin@smartlivestock.com",
        "farmer_email": "ramesh@greenvalley.com",
        "vet_email": "dr.verma@livestockvet.org",
        "farm1_id": 1,
    }
