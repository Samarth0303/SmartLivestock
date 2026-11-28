import io
import csv
from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session
from backend.app.database.connection import get_db
from backend.app.models.all_models import Livestock, HealthRecord, Farm, User
from backend.app.auth.security import get_current_user

router = APIRouter(prefix="/api/reports", tags=["Reports & Exports"])

@router.get("/export-csv")
def export_health_records_csv(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Generates and downloads a CSV report of all livestock health observations."""
    query = db.query(HealthRecord).join(Livestock).join(Farm)
    if current_user.role == 'FARMER':
        query = query.filter(Farm.farmer_id == current_user.user_id)
    records = query.all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Health Record ID", "Animal Tag", "Species", "Breed", "Farm Name",
        "Recorded At", "Body Temperature (°C)", "Heart Rate (BPM)",
        "Activity Level", "Food Intake (kg)", "Water Intake (L)", "Weight (kg)", "Symptoms", "Notes"
    ])

    for r in records:
        writer.writerow([
            r.health_record_id,
            r.animal.tag_number if r.animal else "",
            r.animal.species if r.animal else "",
            r.animal.breed if r.animal else "",
            r.animal.farm.farm_name if (r.animal and r.animal.farm) else "",
            r.recorded_at.strftime("%Y-%m-%d %H:%M:%S"),
            float(r.body_temperature),
            r.heart_rate,
            r.activity_level,
            float(r.food_intake),
            float(r.water_intake),
            float(r.weight),
            r.symptoms or "",
            r.notes or ""
        ])

    response = Response(content=output.getvalue(), media_type="text/csv")
    response.headers["Content-Disposition"] = "attachment; filename=SmartLivestock_Health_Report.csv"
    return response
