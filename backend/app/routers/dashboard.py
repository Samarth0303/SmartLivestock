import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.app.database.connection import get_db
from backend.app.models.all_models import Livestock, AIPrediction, HealthAlert, Vaccination, Treatment, Farm, User
from backend.app.schemas.all_schemas import DashboardStatsOut
from backend.app.auth.security import get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])

@router.get("/stats", response_model=DashboardStatsOut)
def get_dashboard_stats(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Restrict to farmer's own animals if role is FARMER
    if current_user.role == 'FARMER':
        farmer_farms = db.query(Farm.farm_id).filter(Farm.farmer_id == current_user.user_id).all()
        farm_ids = [f[0] for f in farmer_farms]
        l_query = db.query(Livestock).filter(Livestock.farm_id.in_(farm_ids))
    else:
        l_query = db.query(Livestock)

    animals = l_query.all()
    animal_ids = [a.animal_id for a in animals]

    total_animals = len(animals)
    healthy_count = sum(1 for a in animals if a.status == 'Healthy')
    observation_count = sum(1 for a in animals if a.status == 'Under Observation')
    sick_count = sum(1 for a in animals if a.status == 'Sick')
    recovered_count = sum(1 for a in animals if a.status == 'Recovered')

    # High risk AI predictions count
    if animal_ids:
        high_risk_count = db.query(AIPrediction).filter(
            AIPrediction.animal_id.in_(animal_ids),
            AIPrediction.predicted_risk == 'HIGH'
        ).count()
        open_alerts_count = db.query(HealthAlert).filter(
            HealthAlert.animal_id.in_(animal_ids),
            HealthAlert.status == 'OPEN'
        ).count()
        
        target_vax_date = datetime.date.today() + datetime.timedelta(days=7)
        vax_due_count = db.query(Vaccination).filter(
            Vaccination.animal_id.in_(animal_ids),
            Vaccination.next_due_date <= target_vax_date
        ).count()

        active_treatments_count = db.query(Treatment).filter(
            Treatment.animal_id.in_(animal_ids),
            Treatment.status == 'Ongoing'
        ).count()
    else:
        high_risk_count = 0
        open_alerts_count = 0
        vax_due_count = 0
        active_treatments_count = 0

    # Species distribution for Recharts
    species_counts = {}
    for a in animals:
        species_counts[a.species] = species_counts.get(a.species, 0) + 1
    species_dist = [{"name": sp, "value": count} for sp, count in species_counts.items()]

    # Risk distribution for Recharts
    risk_counts = {"LOW": 0, "MEDIUM": 0, "HIGH": 0}
    if animal_ids:
        preds = db.query(AIPrediction.predicted_risk, func.count(AIPrediction.prediction_id))\
            .filter(AIPrediction.animal_id.in_(animal_ids))\
            .group_by(AIPrediction.predicted_risk).all()
        for r_level, count in preds:
            if r_level in risk_counts:
                risk_counts[r_level] = count

    risk_dist = [
        {"name": "Low Risk", "value": risk_counts["LOW"], "color": "#10B981"},
        {"name": "Medium Risk", "value": risk_counts["MEDIUM"], "color": "#F59E0B"},
        {"name": "High Risk", "value": risk_counts["HIGH"], "color": "#EF4444"}
    ]

    # Recent Alerts list
    recent_alerts_query = db.query(HealthAlert).join(Livestock)
    if current_user.role == 'FARMER':
        if animal_ids:
            recent_alerts_query = recent_alerts_query.filter(HealthAlert.animal_id.in_(animal_ids))
            recent_alerts = recent_alerts_query.order_by(HealthAlert.created_at.desc()).limit(5).all()
        else:
            recent_alerts = []
    else:
        recent_alerts = recent_alerts_query.order_by(HealthAlert.created_at.desc()).limit(5).all()

    formatted_alerts = []
    for a in recent_alerts:
        formatted_alerts.append({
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

    return {
        "total_animals": total_animals,
        "healthy_count": healthy_count,
        "observation_count": observation_count,
        "sick_count": sick_count,
        "recovered_count": recovered_count,
        "high_risk_count": high_risk_count,
        "open_alerts_count": open_alerts_count,
        "vaccinations_due_count": vax_due_count,
        "active_treatments_count": active_treatments_count,
        "species_distribution": species_dist,
        "risk_distribution": risk_dist,
        "recent_alerts": formatted_alerts
    }
