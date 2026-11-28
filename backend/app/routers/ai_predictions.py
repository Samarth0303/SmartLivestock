from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from backend.app.database.connection import get_db
from backend.app.models.all_models import AIPrediction, Livestock, User, Farm
from backend.app.schemas.all_schemas import PredictionOut, HealthRecordCreate, CowImagePredictionOut
from backend.app.auth.security import get_current_user
from backend.app.services.cow_image_service import classify_cow_image, classify_livestock_image
from ml.predict import predict_disease_risk

router = APIRouter(prefix="/api/predictions", tags=["AI Risk Predictions"])

@router.get("", response_model=List[PredictionOut])
def list_predictions(
    animal_id: Optional[int] = Query(None),
    risk: Optional[str] = Query(None, description="Filter by risk level (LOW, MEDIUM, HIGH)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(AIPrediction).join(Livestock)
    if current_user.role == 'FARMER':
        query = query.join(Farm, Livestock.farm_id == Farm.farm_id).filter(Farm.farmer_id == current_user.user_id)
    if animal_id:
        query = query.filter(AIPrediction.animal_id == animal_id)
    if risk:
        query = query.filter(AIPrediction.predicted_risk == risk)

    preds = query.order_by(AIPrediction.prediction_timestamp.desc()).all()
    result = []
    for p in preds:
        result.append({
            "prediction_id": p.prediction_id,
            "animal_id": p.animal_id,
            "tag_number": p.animal.tag_number if p.animal else "Unknown",
            "health_record_id": p.health_record_id,
            "predicted_risk": p.predicted_risk,
            "risk_score": float(p.risk_score),
            "possible_condition": p.possible_condition,
            "model_version": p.model_version,
            "prediction_timestamp": p.prediction_timestamp,
            "disclaimer": "AI output is a risk estimate for monitoring purposes and is not a veterinary diagnosis."
        })
    return result

@router.post("/estimate-risk")
def estimate_disease_risk_standalone(payload: HealthRecordCreate):
    """
    Direct ML Risk estimation utility without persisting to DB.
    """
    res = predict_disease_risk(
        body_temperature=payload.body_temperature,
        heart_rate=payload.heart_rate,
        activity_level=payload.activity_level,
        food_intake=payload.food_intake,
        water_intake=payload.water_intake,
        weight_change=0.0,
        age=3.0,
        previous_disease_count=0
    )
    return res


@router.post("/cow-disease-image", response_model=CowImagePredictionOut)
@router.post("/image", response_model=CowImagePredictionOut)
async def predict_cow_image_endpoint(
    file: UploadFile = File(..., description="Livestock image file (JPEG, PNG, WebP)"),
    animal_id: Optional[int] = Form(None, description="Optional animal ID to associate prediction with"),
    species: Optional[str] = Form(None, description="Animal species (Cow, Buffalo, Goat, Poultry). Derived from animal record if animal_id provided."),
    image_mode: Optional[str] = Form("whole_animal", description="Cow image mode: 'whole_animal' (uses YOLO verification) or 'lesion_closeup' (direct screening for close-up lesions)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Image-prediction endpoint for livestock disease classification.
    Supports Cows, Buffaloes, Goats, and Poultry.
    - When animal_id is supplied, derives species from the authenticated database record (untrusted client species is ignored).
    - When animal_id is not supplied, requires an explicit species selection (defaults to Cow for backward compatibility).
    - Supports image_mode: 'whole_animal' or 'lesion_closeup' for cow disease screening.
    - Rejects unsupported species (e.g., Sheep).
    - Validates file format, size, and decodability.
    - Enforces authentication and animal/farm tenant ownership if animal_id is supplied.
    - Does not modify database or create confirmed clinical diagnosis.
    """
    tag_number = None
    target_species = "Cow"

    # Safely handle image_mode string
    target_mode = "whole_animal"
    if image_mode is not None and isinstance(image_mode, str) and image_mode.strip():
        norm_mode = image_mode.strip().lower()
        if norm_mode in ["lesion_closeup", "closeup", "lesion"]:
            target_mode = "lesion_closeup"
        else:
            target_mode = "whole_animal"

    if animal_id is not None:
        animal = db.query(Livestock).filter(Livestock.animal_id == animal_id).first()
        if not animal:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Livestock with ID {animal_id} not found"
            )

        # Enforce farm ownership for FARMER role
        if current_user.role == "FARMER" and animal.farm.farmer_id != current_user.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Forbidden: You do not have access to this animal"
            )
        tag_number = animal.tag_number
        target_species = animal.species
    else:
        if species is not None and isinstance(species, str) and species.strip():
            target_species = species.strip().capitalize()
        else:
            target_species = "Cow"

    norm_target = target_species.lower()
    if norm_target not in ["cow", "buffalo", "goat", "poultry"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported species '{target_species}'. Supported species for image screening are: Cow, Buffalo, Goat, Poultry. Sheep is not currently supported."
        )

    image_bytes = await file.read()

    prediction_result = classify_livestock_image(
        image_bytes=image_bytes,
        species=target_species,
        image_mode=target_mode,
        filename=file.filename,
        content_type=file.content_type,
        animal_id=animal_id,
        tag_number=tag_number
    )

    return prediction_result


