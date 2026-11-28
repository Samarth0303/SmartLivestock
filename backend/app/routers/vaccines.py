import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from backend.app.database.connection import get_db
from backend.app.models.all_models import Vaccine, Vaccination, Livestock, User, Farm
from backend.app.schemas.all_schemas import VaccineOut, VaccinationCreate, VaccinationOut
from backend.app.auth.security import get_current_user, require_roles

router = APIRouter(tags=["Vaccines & Vaccinations"])

@router.get("/api/vaccines", response_model=List[VaccineOut])
def list_vaccines(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Vaccine).all()

@router.get("/api/vaccinations", response_model=List[VaccinationOut])
def list_vaccinations(
    animal_id: Optional[int] = Query(None),
    due_within_days: Optional[int] = Query(None, description="Identify vaccinations due within specified days (e.g. 7 days)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Vaccination).join(Livestock).join(Vaccine)
    if current_user.role == 'FARMER':
        query = query.join(Farm, Livestock.farm_id == Farm.farm_id).filter(Farm.farmer_id == current_user.user_id)
    if animal_id:
        query = query.filter(Vaccination.animal_id == animal_id)

    if due_within_days is not None:
        target_date = datetime.date.today() + datetime.timedelta(days=due_within_days)
        query = query.filter(Vaccination.next_due_date <= target_date)

    vax_list = query.order_by(Vaccination.next_due_date.asc()).all()
    today = datetime.date.today()

    result = []
    for v in vax_list:
        diff = (v.next_due_date - today).days
        result.append({
            "vaccination_id": v.vaccination_id,
            "animal_id": v.animal_id,
            "tag_number": v.animal.tag_number if v.animal else "Unknown",
            "vaccine_id": v.vaccine_id,
            "vaccine_name": v.vaccine.vaccine_name if v.vaccine else "Unknown",
            "administered_by": v.administered_by,
            "administered_by_name": v.administered_by_user.full_name if v.administered_by_user else "Veterinarian",
            "vaccination_date": v.vaccination_date,
            "next_due_date": v.next_due_date,
            "days_until_due": diff,
            "notes": v.notes
        })
    return result

@router.post("/api/vaccinations", response_model=VaccinationOut, status_code=status.HTTP_201_CREATED)
def create_vaccination(
    payload: VaccinationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["ADMIN", "FARMER", "VETERINARIAN"]))
):
    animal = db.query(Livestock).filter(Livestock.animal_id == payload.animal_id).first()
    if not animal:
        raise HTTPException(status_code=404, detail="Animal not found")
    if current_user.role == 'FARMER' and animal.farm.farmer_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Forbidden: You do not have access to this animal")

    vaccine = db.query(Vaccine).filter(Vaccine.vaccine_id == payload.vaccine_id).first()
    if not vaccine:
        raise HTTPException(status_code=404, detail="Vaccine not found")

    new_vax = Vaccination(
        animal_id=payload.animal_id,
        vaccine_id=payload.vaccine_id,
        administered_by=current_user.user_id,
        vaccination_date=payload.vaccination_date,
        next_due_date=payload.next_due_date,
        notes=payload.notes
    )
    db.add(new_vax)
    db.commit()
    db.refresh(new_vax)

    diff = (new_vax.next_due_date - datetime.date.today()).days

    return {
        "vaccination_id": new_vax.vaccination_id,
        "animal_id": new_vax.animal_id,
        "tag_number": animal.tag_number,
        "vaccine_id": new_vax.vaccine_id,
        "vaccine_name": vaccine.vaccine_name,
        "administered_by": current_user.user_id,
        "administered_by_name": current_user.full_name,
        "vaccination_date": new_vax.vaccination_date,
        "next_due_date": new_vax.next_due_date,
        "days_until_due": diff,
        "notes": new_vax.notes
    }
