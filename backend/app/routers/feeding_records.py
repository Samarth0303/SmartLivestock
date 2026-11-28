import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from backend.app.database.connection import get_db
from backend.app.models.all_models import FeedingRecord, Livestock, User, Farm
from backend.app.schemas.all_schemas import FeedingRecordCreate, FeedingRecordOut
from backend.app.auth.security import get_current_user, require_roles

router = APIRouter(prefix="/api/feeding-records", tags=["Feeding Records"])

@router.get("", response_model=List[FeedingRecordOut])
def list_feeding_records(
    animal_id: Optional[int] = Query(None),
    limit: int = Query(50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(FeedingRecord).join(Livestock)
    if current_user.role == 'FARMER':
        query = query.join(Farm, Livestock.farm_id == Farm.farm_id).filter(Farm.farmer_id == current_user.user_id)
    if animal_id:
        query = query.filter(FeedingRecord.animal_id == animal_id)

    records = query.order_by(FeedingRecord.feeding_time.desc()).limit(limit).all()
    result = []
    for r in records:
        result.append({
            "feeding_id": r.feeding_id,
            "animal_id": r.animal_id,
            "tag_number": r.animal.tag_number if r.animal else "Unknown",
            "feeding_time": r.feeding_time,
            "feed_type": r.feed_type,
            "quantity": float(r.quantity),
            "water_quantity": float(r.water_quantity),
            "notes": r.notes
        })
    return result

@router.post("", response_model=FeedingRecordOut, status_code=status.HTTP_201_CREATED)
def create_feeding_record(
    payload: FeedingRecordCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["ADMIN", "FARMER"]))
):
    animal = db.query(Livestock).filter(Livestock.animal_id == payload.animal_id).first()
    if not animal:
        raise HTTPException(status_code=404, detail="Animal not found")
    if current_user.role == 'FARMER' and animal.farm.farmer_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Forbidden: You do not have access to this animal")

    new_feed = FeedingRecord(
        animal_id=payload.animal_id,
        feeding_time=datetime.datetime.utcnow(),
        feed_type=payload.feed_type,
        quantity=payload.quantity,
        water_quantity=payload.water_quantity,
        notes=payload.notes
    )
    db.add(new_feed)
    db.commit()
    db.refresh(new_feed)

    return {
        "feeding_id": new_feed.feeding_id,
        "animal_id": new_feed.animal_id,
        "tag_number": animal.tag_number,
        "feeding_time": new_feed.feeding_time,
        "feed_type": new_feed.feed_type,
        "quantity": float(new_feed.quantity),
        "water_quantity": float(new_feed.water_quantity),
        "notes": new_feed.notes
    }
