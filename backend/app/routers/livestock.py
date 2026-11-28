from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from backend.app.database.connection import get_db
from backend.app.models.all_models import Livestock, Farm, User
from backend.app.schemas.all_schemas import LivestockCreate, LivestockUpdate, LivestockOut
from backend.app.auth.security import get_current_user, require_roles

router = APIRouter(prefix="/api/livestock", tags=["Livestock"])

@router.get("", response_model=List[LivestockOut])
def list_livestock(
    search: Optional[str] = Query(None, description="Search by tag number or breed"),
    species: Optional[str] = Query(None, description="Filter by species (Cow, Buffalo, Goat, Sheep, Poultry)"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by status"),
    farm_id: Optional[int] = Query(None, description="Filter by farm ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Livestock).join(Farm)

    if current_user.role == 'FARMER':
        query = query.filter(Farm.farmer_id == current_user.user_id)

    if search:
        query = query.filter(
            (Livestock.tag_number.ilike(f"%{search}%")) |
            (Livestock.breed.ilike(f"%{search}%"))
        )
    if species:
        query = query.filter(Livestock.species == species)
    if status_filter:
        query = query.filter(Livestock.status == status_filter)
    if farm_id:
        query = query.filter(Livestock.farm_id == farm_id)

    animals = query.order_by(Livestock.animal_id.asc()).all()

    result = []
    for a in animals:
        result.append({
            "animal_id": a.animal_id,
            "farm_id": a.farm_id,
            "farm_name": a.farm.farm_name if a.farm else "Unknown",
            "tag_number": a.tag_number,
            "species": a.species,
            "breed": a.breed,
            "gender": a.gender,
            "date_of_birth": a.date_of_birth,
            "current_weight": float(a.current_weight),
            "status": a.status,
            "acquisition_date": a.acquisition_date,
            "created_at": a.created_at
        })
    return result

@router.post("", response_model=LivestockOut, status_code=status.HTTP_201_CREATED)
def create_livestock(
    payload: LivestockCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["ADMIN", "FARMER"]))
):
    existing_tag = db.query(Livestock).filter(Livestock.tag_number == payload.tag_number).first()
    if existing_tag:
        raise HTTPException(status_code=400, detail=f"Tag number '{payload.tag_number}' already registered")

    farm = db.query(Farm).filter(Farm.farm_id == payload.farm_id).first()
    if not farm:
        raise HTTPException(status_code=404, detail="Associated farm not found")
    if current_user.role == 'FARMER' and farm.farmer_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Forbidden: Cannot add livestock to a farm you do not own")

    new_animal = Livestock(
        farm_id=payload.farm_id,
        tag_number=payload.tag_number,
        species=payload.species,
        breed=payload.breed,
        gender=payload.gender,
        date_of_birth=payload.date_of_birth,
        current_weight=payload.current_weight,
        status=payload.status,
        acquisition_date=payload.acquisition_date
    )
    db.add(new_animal)
    db.commit()
    db.refresh(new_animal)

    return {
        "animal_id": new_animal.animal_id,
        "farm_id": new_animal.farm_id,
        "farm_name": farm.farm_name,
        "tag_number": new_animal.tag_number,
        "species": new_animal.species,
        "breed": new_animal.breed,
        "gender": new_animal.gender,
        "date_of_birth": new_animal.date_of_birth,
        "current_weight": float(new_animal.current_weight),
        "status": new_animal.status,
        "acquisition_date": new_animal.acquisition_date,
        "created_at": new_animal.created_at
    }

@router.get("/{animal_id}", response_model=LivestockOut)
def get_livestock(animal_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    animal = db.query(Livestock).filter(Livestock.animal_id == animal_id).first()
    if not animal:
        raise HTTPException(status_code=404, detail="Animal not found")
    if current_user.role == 'FARMER' and animal.farm.farmer_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Forbidden: You do not have access to this animal")

    return {
        "animal_id": animal.animal_id,
        "farm_id": animal.farm_id,
        "farm_name": animal.farm.farm_name if animal.farm else "Unknown",
        "tag_number": animal.tag_number,
        "species": animal.species,
        "breed": animal.breed,
        "gender": animal.gender,
        "date_of_birth": animal.date_of_birth,
        "current_weight": float(animal.current_weight),
        "status": animal.status,
        "acquisition_date": animal.acquisition_date,
        "created_at": animal.created_at
    }

@router.put("/{animal_id}", response_model=LivestockOut)
def update_livestock(
    animal_id: int,
    payload: LivestockUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["ADMIN", "FARMER", "VETERINARIAN"]))
):
    animal = db.query(Livestock).filter(Livestock.animal_id == animal_id).first()
    if not animal:
        raise HTTPException(status_code=404, detail="Animal not found")
    if current_user.role == 'FARMER':
        if animal.farm.farmer_id != current_user.user_id:
            raise HTTPException(status_code=403, detail="Forbidden: You do not have access to this animal")
        if payload.farm_id:
            target_farm = db.query(Farm).filter(Farm.farm_id == payload.farm_id).first()
            if not target_farm:
                raise HTTPException(status_code=404, detail="Target farm not found")
            if target_farm.farmer_id != current_user.user_id:
                raise HTTPException(status_code=403, detail="Forbidden: Cannot transfer animal to a farm you do not own")

    if payload.farm_id:
        animal.farm_id = payload.farm_id
    if payload.breed:
        animal.breed = payload.breed
    if payload.current_weight is not None:
        animal.current_weight = payload.current_weight
    if payload.status:
        animal.status = payload.status

    db.commit()
    db.refresh(animal)

    return {
        "animal_id": animal.animal_id,
        "farm_id": animal.farm_id,
        "farm_name": animal.farm.farm_name if animal.farm else "Unknown",
        "tag_number": animal.tag_number,
        "species": animal.species,
        "breed": animal.breed,
        "gender": animal.gender,
        "date_of_birth": animal.date_of_birth,
        "current_weight": float(animal.current_weight),
        "status": animal.status,
        "acquisition_date": animal.acquisition_date,
        "created_at": animal.created_at
    }

@router.delete("/{animal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_livestock(
    animal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["ADMIN", "FARMER"]))
):
    animal = db.query(Livestock).filter(Livestock.animal_id == animal_id).first()
    if not animal:
        raise HTTPException(status_code=404, detail="Animal not found")
    if current_user.role == 'FARMER' and animal.farm.farmer_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Forbidden: You do not have access to this animal")

    db.delete(animal)
    db.commit()
    return None
