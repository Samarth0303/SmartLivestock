import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from backend.app.database.connection import get_db
from backend.app.models.all_models import HealthRecord, Livestock, AIPrediction, HealthAlert, User, DiseaseHistory, Farm
from backend.app.schemas.all_schemas import HealthRecordCreate, HealthRecordOut
from backend.app.auth.security import get_current_user, require_roles
from ml.predict import predict_disease_risk

router = APIRouter(prefix="/api/health-records", tags=["Health Records"])

@router.get("", response_model=List[HealthRecordOut])
def list_health_records(
    animal_id: Optional[int] = Query(None),
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(HealthRecord).join(Livestock)
    if current_user.role == 'FARMER':
        query = query.join(Farm, Livestock.farm_id == Farm.farm_id).filter(Farm.farmer_id == current_user.user_id)
    if animal_id:
        query = query.filter(HealthRecord.animal_id == animal_id)

    records = query.order_by(HealthRecord.recorded_at.desc()).limit(limit).all()

    result = []
    for r in records:
        result.append({
            "health_record_id": r.health_record_id,
            "animal_id": r.animal_id,
            "tag_number": r.animal.tag_number if r.animal else "Unknown",
            "recorded_at": r.recorded_at,
            "body_temperature": float(r.body_temperature),
            "heart_rate": r.heart_rate,
            "activity_level": r.activity_level,
            "food_intake": float(r.food_intake),
            "water_intake": float(r.water_intake),
            "weight": float(r.weight),
            "symptoms": r.symptoms,
            "notes": r.notes
        })
    return result

@router.post("", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_health_record(
    payload: HealthRecordCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["ADMIN", "FARMER", "VETERINARIAN"]))
):
    animal = db.query(Livestock).filter(Livestock.animal_id == payload.animal_id).first()
    if not animal:
        raise HTTPException(status_code=404, detail="Livestock animal not found")
    if current_user.role == 'FARMER' and animal.farm.farmer_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Forbidden: You do not have access to this animal")

    # 1. Store health record in database
    new_record = HealthRecord(
        animal_id=payload.animal_id,
        body_temperature=payload.body_temperature,
        heart_rate=payload.heart_rate,
        activity_level=payload.activity_level,
        food_intake=payload.food_intake,
        water_intake=payload.water_intake,
        weight=payload.weight,
        symptoms=payload.symptoms,
        notes=payload.notes,
        recorded_at=datetime.datetime.utcnow()
    )

    # Update animal current weight
    animal.current_weight = payload.weight

    db.add(new_record)
    db.commit()
    db.refresh(new_record)

    # 2. Derive previous disease count & age
    disease_count = db.query(DiseaseHistory).filter(DiseaseHistory.animal_id == animal.animal_id).count()
    age_years = (datetime.date.today() - animal.date_of_birth).days / 365.25

    # 3. Execute ML Risk Estimation
    ml_result = predict_disease_risk(
        body_temperature=payload.body_temperature,
        heart_rate=payload.heart_rate,
        activity_level=payload.activity_level,
        food_intake=payload.food_intake,
        water_intake=payload.water_intake,
        weight_change=0.0,
        age=round(age_years, 1),
        previous_disease_count=disease_count
    )

    # 4. Save AI Prediction to Database
    ai_pred = AIPrediction(
        animal_id=animal.animal_id,
        health_record_id=new_record.health_record_id,
        predicted_risk=ml_result['predicted_risk'],
        risk_score=ml_result['risk_score'],
        possible_condition=ml_result['possible_condition'],
        model_version='v1.0',
        prediction_timestamp=datetime.datetime.utcnow()
    )
    db.add(ai_pred)
    db.commit()
    db.refresh(ai_pred)

    # 5. If Risk is HIGH -> Generate Health Alert
    created_alert = None
    if ml_result['predicted_risk'] == 'HIGH':
        alert_msg = f"HIGH RISK ALERT: Animal {animal.tag_number} shows suspicious vitals (Temp: {payload.body_temperature}°C, HR: {payload.heart_rate} BPM). AI Risk: {ml_result['risk_score']}%. Condition: {ml_result['possible_condition']}."
        created_alert = HealthAlert(
            animal_id=animal.animal_id,
            prediction_id=ai_pred.prediction_id,
            alert_type='AI_HIGH_RISK',
            severity='HIGH',
            message=alert_msg,
            created_at=datetime.datetime.utcnow(),
            status='OPEN'
        )
        db.add(created_alert)

        # Update animal health status to 'Under Observation' if currently Healthy
        if animal.status == 'Healthy':
            animal.status = 'Under Observation'

        db.commit()

    return {
        "health_record": {
            "health_record_id": new_record.health_record_id,
            "animal_id": new_record.animal_id,
            "tag_number": animal.tag_number,
            "recorded_at": new_record.recorded_at,
            "body_temperature": float(new_record.body_temperature),
            "heart_rate": new_record.heart_rate,
            "activity_level": new_record.activity_level,
            "food_intake": float(new_record.food_intake),
            "water_intake": float(new_record.water_intake),
            "weight": float(new_record.weight),
            "symptoms": new_record.symptoms,
            "notes": new_record.notes
        },
        "ai_prediction": {
            "prediction_id": ai_pred.prediction_id,
            "predicted_risk": ai_pred.predicted_risk,
            "risk_score": float(ai_pred.risk_score),
            "possible_condition": ai_pred.possible_condition,
            "disclaimer": ml_result['disclaimer']
        },
        "alert_created": True if created_alert else False,
        "alert_message": created_alert.message if created_alert else None
    }
