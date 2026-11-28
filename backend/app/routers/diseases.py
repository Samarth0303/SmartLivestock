from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from backend.app.database.connection import get_db
from backend.app.models.all_models import Disease, DiseaseHistory, Livestock, User, Farm
from backend.app.schemas.all_schemas import DiseaseOut, DiseaseHistoryCreate, DiseaseHistoryOut
from backend.app.auth.security import get_current_user, require_roles

router = APIRouter(tags=["Diseases & History"])

@router.get("/api/diseases", response_model=List[DiseaseOut])
def list_diseases(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Disease).all()

@router.get("/api/disease-history", response_model=List[DiseaseHistoryOut])
def list_disease_history(
    animal_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(DiseaseHistory).join(Livestock).join(Disease)
    if current_user.role == 'FARMER':
        query = query.join(Farm, Livestock.farm_id == Farm.farm_id).filter(Farm.farmer_id == current_user.user_id)
    if animal_id:
        query = query.filter(DiseaseHistory.animal_id == animal_id)

    histories = query.order_by(DiseaseHistory.diagnosis_date.desc()).all()
    result = []
    for h in histories:
        result.append({
            "history_id": h.history_id,
            "animal_id": h.animal_id,
            "tag_number": h.animal.tag_number if h.animal else "Unknown",
            "disease_id": h.disease_id,
            "disease_name": h.disease.disease_name if h.disease else "Unknown",
            "diagnosed_by": h.diagnosed_by,
            "diagnosed_by_name": h.diagnosed_by_user.full_name if h.diagnosed_by_user else "Veterinarian/System",
            "diagnosis_date": h.diagnosis_date,
            "symptoms": h.symptoms,
            "diagnosis_notes": h.diagnosis_notes,
            "recovery_date": h.recovery_date,
            "status": h.status
        })
    return result

@router.post("/api/disease-history", response_model=DiseaseHistoryOut, status_code=status.HTTP_201_CREATED)
def create_disease_history(
    payload: DiseaseHistoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["ADMIN", "VETERINARIAN"]))
):
    animal = db.query(Livestock).filter(Livestock.animal_id == payload.animal_id).first()
    if not animal:
        raise HTTPException(status_code=404, detail="Animal not found")

    disease = db.query(Disease).filter(Disease.disease_id == payload.disease_id).first()
    if not disease:
        raise HTTPException(status_code=404, detail="Disease not found")

    new_history = DiseaseHistory(
        animal_id=payload.animal_id,
        disease_id=payload.disease_id,
        diagnosed_by=current_user.user_id,
        diagnosis_date=payload.diagnosis_date,
        symptoms=payload.symptoms,
        diagnosis_notes=payload.diagnosis_notes,
        recovery_date=payload.recovery_date,
        status=payload.status
    )

    # Automatically set animal status to 'Sick' if Active
    if payload.status == 'Active':
        animal.status = 'Sick'

    db.add(new_history)
    db.commit()
    db.refresh(new_history)

    return {
        "history_id": new_history.history_id,
        "animal_id": new_history.animal_id,
        "tag_number": animal.tag_number,
        "disease_id": new_history.disease_id,
        "disease_name": disease.disease_name,
        "diagnosed_by": current_user.user_id,
        "diagnosed_by_name": current_user.full_name,
        "diagnosis_date": new_history.diagnosis_date,
        "symptoms": new_history.symptoms,
        "diagnosis_notes": new_history.diagnosis_notes,
        "recovery_date": new_history.recovery_date,
        "status": new_history.status
    }
