from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict
import datetime

# --- Auth & User Schemas ---
class Token(BaseModel):
    access_token: str
    token_type: str
    user_id: int
    full_name: str
    email: str
    role: str

class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None

class LoginRequest(BaseModel):
    email: str
    password: str

class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    phone: Optional[str] = None
    role: str = "FARMER"

class UserOut(BaseModel):
    user_id: int
    full_name: str
    email: str
    phone: Optional[str] = None
    role: str
    created_at: datetime.datetime

    class Config:
        from_attributes = True

# --- Farm Schemas ---
class FarmCreate(BaseModel):
    farm_name: str
    location: str
    city: str
    state: str
    total_area: float

class FarmOut(BaseModel):
    farm_id: int
    farmer_id: int
    farm_name: str
    location: str
    city: str
    state: str
    total_area: float
    created_at: datetime.datetime
    farmer_name: Optional[str] = None
    livestock_count: Optional[int] = 0

    class Config:
        from_attributes = True

# --- Livestock Schemas ---
class LivestockCreate(BaseModel):
    farm_id: int
    tag_number: str
    species: str  # Cow, Buffalo, Goat, Sheep, Poultry
    breed: str
    gender: str   # Male, Female
    date_of_birth: datetime.date
    current_weight: float
    status: str = "Healthy"
    acquisition_date: datetime.date

class LivestockUpdate(BaseModel):
    farm_id: Optional[int] = None
    breed: Optional[str] = None
    current_weight: Optional[float] = None
    status: Optional[str] = None

class LivestockOut(BaseModel):
    animal_id: int
    farm_id: int
    farm_name: Optional[str] = None
    tag_number: str
    species: str
    breed: str
    gender: str
    date_of_birth: datetime.date
    current_weight: float
    status: str
    acquisition_date: datetime.date
    created_at: datetime.datetime

    class Config:
        from_attributes = True

# --- Health Record Schemas ---
class HealthRecordCreate(BaseModel):
    animal_id: int
    body_temperature: float = Field(..., ge=30.0, le=45.0)
    heart_rate: int = Field(..., ge=30, le=220)
    activity_level: str = "NORMAL" # LOW, NORMAL, HIGH
    food_intake: float = Field(..., ge=0.0)
    water_intake: float = Field(..., ge=0.0)
    weight: float = Field(..., ge=0.0)
    symptoms: Optional[str] = None
    notes: Optional[str] = None

class HealthRecordOut(BaseModel):
    health_record_id: int
    animal_id: int
    tag_number: Optional[str] = None
    recorded_at: datetime.datetime
    body_temperature: float
    heart_rate: int
    activity_level: str
    food_intake: float
    water_intake: float
    weight: float
    symptoms: Optional[str] = None
    notes: Optional[str] = None

    class Config:
        from_attributes = True

# --- Feeding Record Schemas ---
class FeedingRecordCreate(BaseModel):
    animal_id: int
    feed_type: str
    quantity: float
    water_quantity: float = 0.0
    notes: Optional[str] = None

class FeedingRecordOut(BaseModel):
    feeding_id: int
    animal_id: int
    tag_number: Optional[str] = None
    feeding_time: datetime.datetime
    feed_type: str
    quantity: float
    water_quantity: float
    notes: Optional[str] = None

    class Config:
        from_attributes = True

# --- Disease Schemas ---
class DiseaseOut(BaseModel):
    disease_id: int
    disease_name: str
    description: Optional[str] = None
    common_symptoms: Optional[str] = None
    severity: str

    class Config:
        from_attributes = True

class DiseaseHistoryCreate(BaseModel):
    animal_id: int
    disease_id: int
    diagnosis_date: datetime.date
    symptoms: Optional[str] = None
    diagnosis_notes: Optional[str] = None
    recovery_date: Optional[datetime.date] = None
    status: str = "Active"

class DiseaseHistoryOut(BaseModel):
    history_id: int
    animal_id: int
    tag_number: Optional[str] = None
    disease_id: int
    disease_name: Optional[str] = None
    diagnosed_by: Optional[int] = None
    diagnosed_by_name: Optional[str] = None
    diagnosis_date: datetime.date
    symptoms: Optional[str] = None
    diagnosis_notes: Optional[str] = None
    recovery_date: Optional[datetime.date] = None
    status: str

    class Config:
        from_attributes = True

# --- Vaccines & Vaccination Schemas ---
class VaccineOut(BaseModel):
    vaccine_id: int
    vaccine_name: str
    description: Optional[str] = None
    recommended_interval_days: int

    class Config:
        from_attributes = True

class VaccinationCreate(BaseModel):
    animal_id: int
    vaccine_id: int
    vaccination_date: datetime.date
    next_due_date: datetime.date
    notes: Optional[str] = None

class VaccinationOut(BaseModel):
    vaccination_id: int
    animal_id: int
    tag_number: Optional[str] = None
    vaccine_id: int
    vaccine_name: Optional[str] = None
    administered_by: Optional[int] = None
    administered_by_name: Optional[str] = None
    vaccination_date: datetime.date
    next_due_date: datetime.date
    days_until_due: Optional[int] = None
    notes: Optional[str] = None

    class Config:
        from_attributes = True

# --- Medicines & Treatments Schemas ---
class MedicineOut(BaseModel):
    medicine_id: int
    medicine_name: str
    medicine_type: str
    description: Optional[str] = None

    class Config:
        from_attributes = True

class TreatmentCreate(BaseModel):
    animal_id: int
    disease_id: Optional[int] = None
    treatment_date: datetime.date
    treatment_description: str
    medicine_id: Optional[int] = None
    dosage: Optional[str] = None
    duration: Optional[str] = None
    status: str = "Ongoing"
    notes: Optional[str] = None

class TreatmentOut(BaseModel):
    treatment_id: int
    animal_id: int
    tag_number: Optional[str] = None
    veterinarian_id: Optional[int] = None
    veterinarian_name: Optional[str] = None
    disease_id: Optional[int] = None
    disease_name: Optional[str] = None
    treatment_date: datetime.date
    treatment_description: str
    medicine_id: Optional[int] = None
    medicine_name: Optional[str] = None
    dosage: Optional[str] = None
    duration: Optional[str] = None
    status: str
    notes: Optional[str] = None

    class Config:
        from_attributes = True

# --- AI Prediction Schemas ---
class PredictionOut(BaseModel):
    prediction_id: int
    animal_id: int
    tag_number: Optional[str] = None
    health_record_id: int
    predicted_risk: str
    risk_score: float
    possible_condition: str
    model_version: str
    prediction_timestamp: datetime.datetime
    disclaimer: str = "AI output is a risk estimate for monitoring purposes and is not a veterinary diagnosis."

    class Config:
        from_attributes = True

class CowImagePredictionOut(BaseModel):
    status: str = "success"
    cow_detected: bool = True
    cow_confidence: float = 0.0
    cow_count: int = 0
    species_verified: Optional[bool] = None
    species: Optional[str] = "Cow"
    image_mode: Optional[str] = "whole_animal"
    predicted_class: Optional[str] = None
    confidence: float = 0.0
    scores: Dict[str, float] = {}
    scores_percentage: Dict[str, float] = {}
    model_version: str = "v2.0-MobileNetV2"
    animal_id: Optional[int] = None
    tag_number: Optional[str] = None
    message: Optional[str] = None
    all_detections: Optional[list] = None
    warning: str
    disclaimer: str

    class Config:
        from_attributes = True

# --- Health Alert Schemas ---
class AlertOut(BaseModel):
    alert_id: int
    animal_id: int
    tag_number: Optional[str] = None
    prediction_id: Optional[int] = None
    alert_type: str
    severity: str
    message: str
    created_at: datetime.datetime
    resolved_at: Optional[datetime.datetime] = None
    status: str

    class Config:
        from_attributes = True

class AlertUpdateStatus(BaseModel):
    status: str # OPEN, ACKNOWLEDGED, RESOLVED

# --- Dashboard Stats Schemas ---
class DashboardStatsOut(BaseModel):
    total_animals: int
    healthy_count: int
    observation_count: int
    sick_count: int
    recovered_count: int
    high_risk_count: int
    open_alerts_count: int
    vaccinations_due_count: int
    active_treatments_count: int
    species_distribution: List[dict]
    risk_distribution: List[dict]
    recent_alerts: List[AlertOut]
