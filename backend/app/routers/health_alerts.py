import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from backend.app.database.connection import get_db
from backend.app.models.all_models import HealthAlert, Livestock, User, Farm
from backend.app.schemas.all_schemas import AlertOut, AlertUpdateStatus
from backend.app.auth.security import get_current_user, require_roles

router = APIRouter(prefix="/api/alerts", tags=["Health Alerts"])

@router.get("", response_model=List[AlertOut])
def list_alerts(
    animal_id: Optional[int] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    severity: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(HealthAlert).join(Livestock)
    if current_user.role == 'FARMER':
        query = query.join(Farm, Livestock.farm_id == Farm.farm_id).filter(Farm.farmer_id == current_user.user_id)
    if animal_id:
        query = query.filter(HealthAlert.animal_id == animal_id)
    if status_filter:
        query = query.filter(HealthAlert.status == status_filter)
    if severity:
        query = query.filter(HealthAlert.severity == severity)

    alerts = query.order_by(HealthAlert.created_at.desc()).all()
    result = []
    for a in alerts:
        result.append({
            "alert_id": a.alert_id,
            "animal_id": a.animal_id,
            "tag_number": a.animal.tag_number if a.animal else "Unknown",
            "prediction_id": a.prediction_id,
            "alert_type": a.alert_type,
            "severity": a.severity,
            "message": a.message,
            "created_at": a.created_at,
            "resolved_at": a.resolved_at,
            "status": a.status
        })
    return result

@router.put("/{alert_id}", response_model=AlertOut)
def update_alert_status(
    alert_id: int,
    payload: AlertUpdateStatus,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["ADMIN", "FARMER", "VETERINARIAN"]))
):
    alert = db.query(HealthAlert).filter(HealthAlert.alert_id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    if current_user.role == 'FARMER' and alert.animal.farm.farmer_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Forbidden: You do not have access to this alert")

    alert.status = payload.status
    if payload.status == 'RESOLVED':
        alert.resolved_at = datetime.datetime.utcnow()

    db.commit()
    db.refresh(alert)

    return {
        "alert_id": alert.alert_id,
        "animal_id": alert.animal_id,
        "tag_number": alert.animal.tag_number if alert.animal else "Unknown",
        "prediction_id": alert.prediction_id,
        "alert_type": alert.alert_type,
        "severity": alert.severity,
        "message": alert.message,
        "created_at": alert.created_at,
        "resolved_at": alert.resolved_at,
        "status": alert.status
    }
