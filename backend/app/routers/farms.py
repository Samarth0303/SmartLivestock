from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.database.connection import get_db
from backend.app.models.all_models import Farm, User, Livestock
from backend.app.schemas.all_schemas import FarmCreate, FarmOut
from backend.app.auth.security import get_current_user, require_roles

router = APIRouter(prefix="/api/farms", tags=["Farms"])

@router.get("", response_model=List[FarmOut])
def get_farms(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if current_user.role == 'FARMER':
        farms = db.query(Farm).filter(Farm.farmer_id == current_user.user_id).all()
    else:
        farms = db.query(Farm).all()

    result = []
    for f in farms:
        l_count = db.query(Livestock).filter(Livestock.farm_id == f.farm_id).count()
        f_dict = {
            "farm_id": f.farm_id,
            "farmer_id": f.farmer_id,
            "farm_name": f.farm_name,
            "location": f.location,
            "city": f.city,
            "state": f.state,
            "total_area": float(f.total_area),
            "created_at": f.created_at,
            "farmer_name": f.farmer.full_name if f.farmer else "Unknown",
            "livestock_count": l_count
        }
        result.append(f_dict)
    return result

@router.post("", response_model=FarmOut, status_code=status.HTTP_201_CREATED)
def create_farm(payload: FarmCreate, db: Session = Depends(get_db), current_user: User = Depends(require_roles(["ADMIN", "FARMER"]))):
    new_farm = Farm(
        farmer_id=current_user.user_id,
        farm_name=payload.farm_name,
        location=payload.location,
        city=payload.city,
        state=payload.state,
        total_area=payload.total_area
    )
    db.add(new_farm)
    db.commit()
    db.refresh(new_farm)

    return {
        "farm_id": new_farm.farm_id,
        "farmer_id": new_farm.farmer_id,
        "farm_name": new_farm.farm_name,
        "location": new_farm.location,
        "city": new_farm.city,
        "state": new_farm.state,
        "total_area": float(new_farm.total_area),
        "created_at": new_farm.created_at,
        "farmer_name": current_user.full_name,
        "livestock_count": 0
    }

@router.get("/{farm_id}", response_model=FarmOut)
def get_farm(farm_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    farm = db.query(Farm).filter(Farm.farm_id == farm_id).first()
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    if current_user.role == 'FARMER' and farm.farmer_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Forbidden: You do not have access to this farm")

    l_count = db.query(Livestock).filter(Livestock.farm_id == farm.farm_id).count()
    return {
        "farm_id": farm.farm_id,
        "farmer_id": farm.farmer_id,
        "farm_name": farm.farm_name,
        "location": farm.location,
        "city": farm.city,
        "state": farm.state,
        "total_area": float(farm.total_area),
        "created_at": farm.created_at,
        "farmer_name": farm.farmer.full_name if farm.farmer else "Unknown",
        "livestock_count": l_count
    }
