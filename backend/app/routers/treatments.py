from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from backend.app.database.connection import get_db
from backend.app.models.all_models import Medicine, Treatment, Livestock, Disease, Veterinarian, DiseaseHistory, User, Farm
from backend.app.schemas.all_schemas import MedicineOut, TreatmentCreate, TreatmentOut
from backend.app.auth.security import get_current_user, require_roles

router = APIRouter(tags=["Medicines & Clinical Treatments"])

@router.get("/api/medicines", response_model=List[MedicineOut])
def list_medicines(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Medicine).all()

@router.get("/api/treatments", response_model=List[TreatmentOut])
def list_treatments(
    animal_id: Optional[int] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Treatment).join(Livestock)
    if current_user.role == 'FARMER':
        query = query.join(Farm, Livestock.farm_id == Farm.farm_id).filter(Farm.farmer_id == current_user.user_id)
    if animal_id:
        query = query.filter(Treatment.animal_id == animal_id)
    if status_filter:
        query = query.filter(Treatment.status == status_filter)

    treatments = query.order_by(Treatment.treatment_date.desc()).all()
    result = []
    for t in treatments:
        vet_name = t.veterinarian.user.full_name if (t.veterinarian and t.veterinarian.user) else "Veterinarian"
        result.append({
            "treatment_id": t.treatment_id,
            "animal_id": t.animal_id,
            "tag_number": t.animal.tag_number if t.animal else "Unknown",
            "veterinarian_id": t.veterinarian_id,
            "veterinarian_name": vet_name,
            "disease_id": t.disease_id,
            "disease_name": t.disease.disease_name if t.disease else None,
            "treatment_date": t.treatment_date,
            "treatment_description": t.treatment_description,
            "medicine_id": t.medicine_id,
            "medicine_name": t.medicine.medicine_name if t.medicine else None,
            "dosage": t.dosage,
            "duration": t.duration,
            "status": t.status,
            "notes": t.notes
        })
    return result

@router.post("/api/treatments", response_model=TreatmentOut, status_code=status.HTTP_201_CREATED)
def create_treatment(
    payload: TreatmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["ADMIN", "VETERINARIAN"]))
):
    """
    Demonstrates explicit database transaction:
    Adding treatment + linking medicine + updating disease history & animal status atomically.
    """
    try:
        # Step 1: Verify animal exists
        animal = db.query(Livestock).filter(Livestock.animal_id == payload.animal_id).first()
        if not animal:
            raise HTTPException(status_code=404, detail="Animal not found")

        vet = db.query(Veterinarian).filter(Veterinarian.user_id == current_user.user_id).first()
        vet_id = vet.veterinarian_id if vet else None

        # Step 2: Insert Treatment Record
        new_treatment = Treatment(
            animal_id=payload.animal_id,
            veterinarian_id=vet_id,
            disease_id=payload.disease_id,
            treatment_date=payload.treatment_date,
            treatment_description=payload.treatment_description,
            medicine_id=payload.medicine_id,
            dosage=payload.dosage,
            duration=payload.duration,
            status=payload.status,
            notes=payload.notes
        )
        db.add(new_treatment)

        # Step 3: Update or Create Disease History Record
        if payload.disease_id:
            existing_dh = db.query(DiseaseHistory).filter(
                DiseaseHistory.animal_id == payload.animal_id,
                DiseaseHistory.disease_id == payload.disease_id,
                DiseaseHistory.status == 'Active'
            ).first()

            if not existing_dh:
                dh = DiseaseHistory(
                    animal_id=payload.animal_id,
                    disease_id=payload.disease_id,
                    diagnosed_by=current_user.user_id,
                    diagnosis_date=payload.treatment_date,
                    diagnosis_notes=payload.treatment_description,
                    status='Active'
                )
                db.add(dh)

        # Step 4: Update animal status to 'Sick' if treatment is ongoing
        if payload.status == 'Ongoing':
            animal.status = 'Sick'

        # Commit Transaction
        db.commit()
        db.refresh(new_treatment)

        disease_name = new_treatment.disease.disease_name if new_treatment.disease else None
        medicine_name = new_treatment.medicine.medicine_name if new_treatment.medicine else None

        return {
            "treatment_id": new_treatment.treatment_id,
            "animal_id": new_treatment.animal_id,
            "tag_number": animal.tag_number,
            "veterinarian_id": new_treatment.veterinarian_id,
            "veterinarian_name": current_user.full_name,
            "disease_id": new_treatment.disease_id,
            "disease_name": disease_name,
            "treatment_date": new_treatment.treatment_date,
            "treatment_description": new_treatment.treatment_description,
            "medicine_id": new_treatment.medicine_id,
            "medicine_name": medicine_name,
            "dosage": new_treatment.dosage,
            "duration": new_treatment.duration,
            "status": new_treatment.status,
            "notes": new_treatment.notes
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Transaction failed: {str(e)}")
