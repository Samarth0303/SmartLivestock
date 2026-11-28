import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Numeric, Date, DateTime, Text, Enum, ForeignKey
)
from sqlalchemy.orm import relationship
from backend.app.database.connection import Base

class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    full_name = Column(String(100), nullable=False)
    email = Column(String(120), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    phone = Column(String(20), nullable=True)
    role = Column(Enum('ADMIN', 'FARMER', 'VETERINARIAN', name='user_role'), nullable=False, default='FARMER')
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow, nullable=False)

    farms = relationship("Farm", back_populates="farmer", cascade="all, delete-orphan")
    veterinarian_profile = relationship("Veterinarian", back_populates="user", uselist=False, cascade="all, delete-orphan")
    diagnosed_diseases = relationship("DiseaseHistory", back_populates="diagnosed_by_user")
    administered_vaccinations = relationship("Vaccination", back_populates="administered_by_user")


class Farm(Base):
    __tablename__ = "farms"

    farm_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    farmer_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    farm_name = Column(String(120), nullable=False)
    location = Column(String(255), nullable=False)
    city = Column(String(80), nullable=False)
    state = Column(String(80), nullable=False)
    total_area = Column(Numeric(8, 2), nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    farmer = relationship("User", back_populates="farms")
    livestock = relationship("Livestock", back_populates="farm", cascade="all, delete-orphan")


class Livestock(Base):
    __tablename__ = "livestock"

    animal_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    farm_id = Column(Integer, ForeignKey("farms.farm_id", ondelete="CASCADE"), nullable=False, index=True)
    tag_number = Column(String(50), unique=True, nullable=False, index=True)
    species = Column(Enum('Cow', 'Buffalo', 'Goat', 'Sheep', 'Poultry', name='animal_species'), nullable=False)
    breed = Column(String(80), nullable=False)
    gender = Column(Enum('Male', 'Female', name='animal_gender'), nullable=False)
    date_of_birth = Column(Date, nullable=False)
    current_weight = Column(Numeric(6, 2), nullable=False)
    status = Column(Enum('Healthy', 'Under Observation', 'Sick', 'Recovered', 'Inactive', name='livestock_status'), default='Healthy', nullable=False)
    acquisition_date = Column(Date, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow, nullable=True)

    farm = relationship("Farm", back_populates="livestock")
    health_records = relationship("HealthRecord", back_populates="animal", cascade="all, delete-orphan")
    feeding_records = relationship("FeedingRecord", back_populates="animal", cascade="all, delete-orphan")
    disease_histories = relationship("DiseaseHistory", back_populates="animal", cascade="all, delete-orphan")
    vaccinations = relationship("Vaccination", back_populates="animal", cascade="all, delete-orphan")
    treatments = relationship("Treatment", back_populates="animal", cascade="all, delete-orphan")
    ai_predictions = relationship("AIPrediction", back_populates="animal", cascade="all, delete-orphan")
    health_alerts = relationship("HealthAlert", back_populates="animal", cascade="all, delete-orphan")
    sensor_readings = relationship("SensorReading", back_populates="animal", cascade="all, delete-orphan")


class Veterinarian(Base):
    __tablename__ = "veterinarians"

    veterinarian_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), unique=True, nullable=False)
    specialization = Column(String(100), nullable=False)
    license_number = Column(String(50), unique=True, nullable=False)
    experience_years = Column(Integer, default=0, nullable=False)

    user = relationship("User", back_populates="veterinarian_profile")
    treatments = relationship("Treatment", back_populates="veterinarian")


class HealthRecord(Base):
    __tablename__ = "health_records"

    health_record_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    animal_id = Column(Integer, ForeignKey("livestock.animal_id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False, index=True)
    body_temperature = Column(Numeric(4, 2), nullable=False)
    heart_rate = Column(Integer, nullable=False)
    activity_level = Column(Enum('LOW', 'NORMAL', 'HIGH', name='activity_level_enum'), default='NORMAL', nullable=False)
    food_intake = Column(Numeric(5, 2), nullable=False)
    water_intake = Column(Numeric(5, 2), nullable=False)
    weight = Column(Numeric(6, 2), nullable=False)
    symptoms = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)

    animal = relationship("Livestock", back_populates="health_records")
    ai_predictions = relationship("AIPrediction", back_populates="health_record", cascade="all, delete-orphan")


class FeedingRecord(Base):
    __tablename__ = "feeding_records"

    feeding_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    animal_id = Column(Integer, ForeignKey("livestock.animal_id", ondelete="CASCADE"), nullable=False)
    feeding_time = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    feed_type = Column(String(100), nullable=False)
    quantity = Column(Numeric(5, 2), nullable=False)
    water_quantity = Column(Numeric(5, 2), default=0.00, nullable=False)
    notes = Column(Text, nullable=True)

    animal = relationship("Livestock", back_populates="feeding_records")


class Disease(Base):
    __tablename__ = "diseases"

    disease_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    disease_name = Column(String(100), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    common_symptoms = Column(Text, nullable=True)
    severity = Column(Enum('LOW', 'MEDIUM', 'HIGH', 'CRITICAL', name='disease_severity_enum'), default='MEDIUM', nullable=False)

    disease_histories = relationship("DiseaseHistory", back_populates="disease")
    treatments = relationship("Treatment", back_populates="disease")


class DiseaseHistory(Base):
    __tablename__ = "disease_history"

    history_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    animal_id = Column(Integer, ForeignKey("livestock.animal_id", ondelete="CASCADE"), nullable=False)
    disease_id = Column(Integer, ForeignKey("diseases.disease_id", ondelete="RESTRICT"), nullable=False)
    diagnosed_by = Column(Integer, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    diagnosis_date = Column(Date, nullable=False)
    symptoms = Column(Text, nullable=True)
    diagnosis_notes = Column(Text, nullable=True)
    recovery_date = Column(Date, nullable=True)
    status = Column(Enum('Active', 'Recovered', 'Chronic', 'Fatal', name='disease_history_status'), default='Active', nullable=False)

    animal = relationship("Livestock", back_populates="disease_histories")
    disease = relationship("Disease", back_populates="disease_histories")
    diagnosed_by_user = relationship("User", back_populates="diagnosed_diseases")


class Vaccine(Base):
    __tablename__ = "vaccines"

    vaccine_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    vaccine_name = Column(String(100), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    recommended_interval_days = Column(Integer, default=365, nullable=False)

    vaccinations = relationship("Vaccination", back_populates="vaccine")


class Vaccination(Base):
    __tablename__ = "vaccinations"

    vaccination_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    animal_id = Column(Integer, ForeignKey("livestock.animal_id", ondelete="CASCADE"), nullable=False)
    vaccine_id = Column(Integer, ForeignKey("vaccines.vaccine_id", ondelete="RESTRICT"), nullable=False)
    administered_by = Column(Integer, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    vaccination_date = Column(Date, nullable=False)
    next_due_date = Column(Date, nullable=False)
    notes = Column(Text, nullable=True)

    animal = relationship("Livestock", back_populates="vaccinations")
    vaccine = relationship("Vaccine", back_populates="vaccinations")
    administered_by_user = relationship("User", back_populates="administered_vaccinations")


class Medicine(Base):
    __tablename__ = "medicines"

    medicine_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    medicine_name = Column(String(100), unique=True, nullable=False)
    medicine_type = Column(String(50), nullable=False)
    description = Column(Text, nullable=True)

    treatments = relationship("Treatment", back_populates="medicine")


class Treatment(Base):
    __tablename__ = "treatments"

    treatment_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    animal_id = Column(Integer, ForeignKey("livestock.animal_id", ondelete="CASCADE"), nullable=False)
    veterinarian_id = Column(Integer, ForeignKey("veterinarians.veterinarian_id", ondelete="SET NULL"), nullable=True)
    disease_id = Column(Integer, ForeignKey("diseases.disease_id", ondelete="SET NULL"), nullable=True)
    treatment_date = Column(Date, nullable=False)
    treatment_description = Column(Text, nullable=False)
    medicine_id = Column(Integer, ForeignKey("medicines.medicine_id", ondelete="SET NULL"), nullable=True)
    dosage = Column(String(100), nullable=True)
    duration = Column(String(50), nullable=True)
    status = Column(Enum('Planned', 'Ongoing', 'Completed', 'Discontinued', name='treatment_status_enum'), default='Ongoing', nullable=False)
    notes = Column(Text, nullable=True)

    animal = relationship("Livestock", back_populates="treatments")
    veterinarian = relationship("Veterinarian", back_populates="treatments")
    disease = relationship("Disease", back_populates="treatments")
    medicine = relationship("Medicine", back_populates="treatments")


class AIPrediction(Base):
    __tablename__ = "ai_predictions"

    prediction_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    animal_id = Column(Integer, ForeignKey("livestock.animal_id", ondelete="CASCADE"), nullable=False, index=True)
    health_record_id = Column(Integer, ForeignKey("health_records.health_record_id", ondelete="CASCADE"), nullable=False)
    predicted_risk = Column(Enum('LOW', 'MEDIUM', 'HIGH', name='predicted_risk_enum'), nullable=False, index=True)
    risk_score = Column(Numeric(5, 2), nullable=False)
    possible_condition = Column(String(120), nullable=False)
    model_version = Column(String(20), default='v1.0', nullable=False)
    prediction_timestamp = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    animal = relationship("Livestock", back_populates="ai_predictions")
    health_record = relationship("HealthRecord", back_populates="ai_predictions")
    health_alerts = relationship("HealthAlert", back_populates="prediction")


class HealthAlert(Base):
    __tablename__ = "health_alerts"

    alert_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    animal_id = Column(Integer, ForeignKey("livestock.animal_id", ondelete="CASCADE"), nullable=False)
    prediction_id = Column(Integer, ForeignKey("ai_predictions.prediction_id", ondelete="SET NULL"), nullable=True)
    alert_type = Column(String(50), default='RISK_ALERT', nullable=False)
    severity = Column(Enum('LOW', 'MEDIUM', 'HIGH', 'CRITICAL', name='alert_severity_enum'), default='HIGH', nullable=False)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    resolved_at = Column(DateTime, nullable=True)
    status = Column(Enum('OPEN', 'ACKNOWLEDGED', 'RESOLVED', name='alert_status_enum'), default='OPEN', nullable=False, index=True)

    animal = relationship("Livestock", back_populates="health_alerts")
    prediction = relationship("AIPrediction", back_populates="health_alerts")


class SensorReading(Base):
    __tablename__ = "sensor_readings"

    sensor_reading_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    animal_id = Column(Integer, ForeignKey("livestock.animal_id", ondelete="CASCADE"), nullable=False)
    sensor_type = Column(String(50), nullable=False)
    sensor_value = Column(Numeric(8, 2), nullable=False)
    unit = Column(String(20), nullable=False)
    recorded_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    device_id = Column(String(50), nullable=False)

    animal = relationship("Livestock", back_populates="sensor_readings")


class IdempotencyRecord(Base):
    __tablename__ = "idempotency_records"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    idempotency_key = Column(String(100), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    entity_type = Column(String(50), nullable=False)
    action = Column(String(20), nullable=False)
    client_uuid = Column(String(100), nullable=True, index=True)
    server_id = Column(Integer, nullable=True)
    response_data = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    user = relationship("User")

