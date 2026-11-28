import json
import datetime
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.database.connection import get_db
from backend.app.models.all_models import (
    User, Farm, Livestock, HealthRecord, FeedingRecord,
    Vaccine, Vaccination, Treatment, Disease, DiseaseHistory,
    AIPrediction, HealthAlert, Veterinarian, IdempotencyRecord
)
from backend.app.auth.security import get_current_user
from ml.predict import predict_disease_risk

router = APIRouter(prefix="/api/sync", tags=["Offline Synchronization"])


class SyncMutation(BaseModel):
    mutation_id: str
    idempotency_key: str
    entity_type: str  # 'livestock', 'health_record', 'feeding_record', 'vaccination', 'treatment', 'disease_history'
    action: str = "create"  # 'create', 'update'
    payload: Dict[str, Any]
    client_timestamp: Optional[str] = None
    client_uuid: Optional[str] = None


class SyncPushRequest(BaseModel):
    mutations: List[SyncMutation]


class SyncItemResult(BaseModel):
    mutation_id: str
    idempotency_key: str
    entity_type: str
    status: str  # 'synced', 'failed', 'conflict'
    server_id: Optional[int] = None
    client_uuid: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class SyncPushResponse(BaseModel):
    results: List[SyncItemResult]
    id_mappings: Dict[str, int]
    total_processed: int
    total_synced: int
    total_failed: int


@router.get("/status")
def get_sync_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Returns server sync status and server UTC timestamp for clock alignment."""
    return {
        "status": "ready",
        "user_id": current_user.user_id,
        "user_role": current_user.role,
        "server_utc": datetime.datetime.utcnow().isoformat(),
        "disclaimer": "AI risk calculation is evaluated upon server synchronization."
    }


@router.post("/push", response_model=SyncPushResponse)
def push_offline_mutations(
    request: SyncPushRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Idempotent, transactional batch synchronization endpoint for offline mutations.
    - Preserves atomicity: database changes and IdempotencyRecords commit together.
    - Prevents stale update overwrites via timestamp conflict checking.
    - Sorts mutations so animal creations precede dependent health/feeding records.
    - Replay of identical idempotency keys returns cached result without duplicate side-effects.
    """
    results: List[SyncItemResult] = []
    id_mappings: Dict[str, int] = {}
    synced_count = 0
    failed_count = 0

    # Sort mutations to enforce dependency order:
    # 0: livestock creation (creates animals)
    # 1: livestock update
    # 2: child records (health, feeding, vaccinations, treatments, disease history)
    def mutation_dependency_order(m: SyncMutation) -> int:
        if m.entity_type == "livestock" and m.action == "create":
            return 0
        if m.entity_type == "livestock" and m.action == "update":
            return 1
        return 2

    ordered_mutations = sorted(request.mutations, key=mutation_dependency_order)

    for m in ordered_mutations:
        # 1. Idempotency Check: Return cached response if already processed
        existing_idemp = db.query(IdempotencyRecord).filter(
            IdempotencyRecord.idempotency_key == m.idempotency_key,
            IdempotencyRecord.user_id == current_user.user_id
        ).first()

        if existing_idemp:
            cached_data = None
            if existing_idemp.response_data:
                try:
                    cached_data = json.loads(existing_idemp.response_data)
                except Exception:
                    cached_data = {}
            if existing_idemp.client_uuid and existing_idemp.server_id:
                id_mappings[existing_idemp.client_uuid] = existing_idemp.server_id

            results.append(SyncItemResult(
                mutation_id=m.mutation_id,
                idempotency_key=m.idempotency_key,
                entity_type=m.entity_type,
                status="synced",
                server_id=existing_idemp.server_id,
                client_uuid=existing_idemp.client_uuid,
                data=cached_data,
                error=None
            ))
            synced_count += 1
            continue

        # 2. Execute Mutation Transactionally
        try:
            # Helper to resolve temporary client animal IDs to actual server IDs.
            # Checks the current batch's id_mappings first, then falls back to
            # querying IdempotencyRecord for livestock synced in a previous batch.
            def resolve_animal_id(raw_id):
                if raw_id is None:
                    raise ValueError("animal_id is required but was not provided (got null/None)")
                if raw_id in id_mappings:
                    return id_mappings[raw_id]
                if isinstance(raw_id, str) and raw_id.startswith("local_"):
                    # Livestock may have been synced in a prior sync batch — look it up
                    past = db.query(IdempotencyRecord).filter(
                        IdempotencyRecord.client_uuid == raw_id,
                        IdempotencyRecord.entity_type == "livestock",
                        IdempotencyRecord.user_id == current_user.user_id
                    ).first()
                    if past and past.server_id:
                        id_mappings[raw_id] = past.server_id  # cache for rest of batch
                        return past.server_id
                    raise ValueError(
                        f"Temporary animal ID '{raw_id}' could not be resolved. "
                        "Ensure animal registration was synced first."
                    )
                try:
                    return int(raw_id)
                except (ValueError, TypeError):
                    raise ValueError(f"Invalid animal_id '{raw_id}'")

            # Helper to check farm authorization for a given animal
            def verify_animal_farm_access(animal: Livestock):
                if current_user.role == "FARMER":
                    if not animal.farm or animal.farm.farmer_id != current_user.user_id:
                        raise HTTPException(
                            status_code=status.HTTP_403_FORBIDDEN,
                            detail=f"Forbidden: You do not own the farm for animal {animal.tag_number}"
                        )

            s_id = None
            out_data = {}

            # --- LIVESTOCK ---
            if m.entity_type == "livestock":
                if m.action == "create":
                    if not m.payload.get("farm_id"):
                        raise ValueError("farm_id is required to create livestock")
                    farm_id = int(m.payload.get("farm_id"))
                    farm = db.query(Farm).filter(Farm.farm_id == farm_id).first()
                    if not farm:
                        raise ValueError(f"Farm with ID {farm_id} does not exist")
                    if current_user.role == "FARMER" and farm.farmer_id != current_user.user_id:
                        raise HTTPException(
                            status_code=status.HTTP_403_FORBIDDEN,
                            detail="Forbidden: Cannot add livestock on a farm you do not own"
                        )

                    tag_number = m.payload.get("tag_number", "").strip()

                    existing_animal = db.query(Livestock).filter(Livestock.tag_number == tag_number).first()
                    if existing_animal:
                        if existing_animal.farm_id == farm_id:
                            animal = existing_animal
                        else:
                            raise ValueError(f"Tag number '{tag_number}' is already registered on another farm")
                    else:
                        dob = datetime.datetime.strptime(m.payload.get("date_of_birth"), "%Y-%m-%d").date()
                        acq = datetime.datetime.strptime(m.payload.get("acquisition_date"), "%Y-%m-%d").date()
                        animal = Livestock(
                            farm_id=farm_id,
                            tag_number=tag_number,
                            species=m.payload.get("species", "Cow"),
                            breed=m.payload.get("breed", "Unknown"),
                            gender=m.payload.get("gender", "Female"),
                            date_of_birth=dob,
                            current_weight=float(m.payload.get("current_weight", 450.0)),
                            status=m.payload.get("status", "Healthy"),
                            acquisition_date=acq,
                            updated_at=datetime.datetime.utcnow()
                        )
                        db.add(animal)
                        db.flush()

                    s_id = animal.animal_id
                    if m.client_uuid:
                        id_mappings[m.client_uuid] = s_id

                    out_data = {
                        "animal_id": s_id,
                        "farm_id": animal.farm_id,
                        "farm_name": farm.farm_name,
                        "tag_number": animal.tag_number,
                        "status": animal.status,
                        "species": animal.species
                    }

                elif m.action == "update":
                    animal_id = resolve_animal_id(m.payload.get("animal_id"))
                    animal = db.query(Livestock).filter(Livestock.animal_id == animal_id).first()
                    if not animal:
                        raise ValueError(f"Livestock with ID {animal_id} not found")
                    verify_animal_farm_access(animal)

                    # Conflict detection: Reject stale offline update if server record is newer
                    if animal.updated_at and m.client_timestamp:
                        try:
                            client_time = datetime.datetime.fromisoformat(m.client_timestamp.replace("Z", "+00:00")).replace(tzinfo=None)
                            if animal.updated_at > client_time:
                                raise HTTPException(
                                    status_code=status.HTTP_409_CONFLICT,
                                    detail=f"Conflict: Livestock '{animal.tag_number}' was updated on server ({animal.updated_at.isoformat()}) after offline edit ({client_time.isoformat()}). Stale update rejected."
                                )
                        except HTTPException:
                            raise
                        except Exception:
                            pass

                    if "breed" in m.payload and m.payload["breed"]:
                        animal.breed = m.payload["breed"]
                    if "current_weight" in m.payload and m.payload["current_weight"] is not None:
                        animal.current_weight = float(m.payload["current_weight"])
                    if "status" in m.payload and m.payload["status"]:
                        animal.status = m.payload["status"]
                    animal.updated_at = datetime.datetime.utcnow()
                    db.flush()

                    s_id = animal.animal_id
                    out_data = {
                        "animal_id": s_id,
                        "status": animal.status,
                        "current_weight": float(animal.current_weight)
                    }

            # --- HEALTH RECORDS ---
            elif m.entity_type == "health_record":
                animal_id = resolve_animal_id(m.payload.get("animal_id"))
                animal = db.query(Livestock).filter(Livestock.animal_id == animal_id).first()
                if not animal:
                    raise ValueError(f"Livestock animal with ID {animal_id} not found")
                verify_animal_farm_access(animal)

                body_temp = float(m.payload.get("body_temperature", 38.5))
                hr = int(m.payload.get("heart_rate", 70))
                act_level = m.payload.get("activity_level", "NORMAL")
                food_in = float(m.payload.get("food_intake", 10.0))
                water_in = float(m.payload.get("water_intake", 35.0))
                weight = float(m.payload.get("weight", float(animal.current_weight)))

                rec_time = datetime.datetime.utcnow()
                if m.client_timestamp:
                    try:
                        rec_time = datetime.datetime.fromisoformat(m.client_timestamp.replace("Z", "+00:00")).replace(tzinfo=None)
                    except Exception:
                        rec_time = datetime.datetime.utcnow()

                new_record = HealthRecord(
                    animal_id=animal.animal_id,
                    body_temperature=body_temp,
                    heart_rate=hr,
                    activity_level=act_level,
                    food_intake=food_in,
                    water_intake=water_in,
                    weight=weight,
                    symptoms=m.payload.get("symptoms"),
                    notes=m.payload.get("notes"),
                    recorded_at=rec_time
                )
                animal.current_weight = weight
                animal.updated_at = datetime.datetime.utcnow()
                db.add(new_record)
                db.flush()

                # ML Risk Estimation
                disease_count = db.query(DiseaseHistory).filter(DiseaseHistory.animal_id == animal.animal_id).count()
                age_years = (datetime.date.today() - animal.date_of_birth).days / 365.25
                ml_res = predict_disease_risk(
                    body_temperature=body_temp,
                    heart_rate=hr,
                    activity_level=act_level,
                    food_intake=food_in,
                    water_intake=water_in,
                    weight_change=0.0,
                    age=round(age_years, 1),
                    previous_disease_count=disease_count
                )

                ai_pred = AIPrediction(
                    animal_id=animal.animal_id,
                    health_record_id=new_record.health_record_id,
                    predicted_risk=ml_res["predicted_risk"],
                    risk_score=ml_res["risk_score"],
                    possible_condition=ml_res["possible_condition"],
                    model_version="v1.0",
                    prediction_timestamp=datetime.datetime.utcnow()
                )
                db.add(ai_pred)
                db.flush()

                if ml_res["predicted_risk"] == "HIGH":
                    alert_msg = f"HIGH RISK ALERT (Sync): Animal {animal.tag_number} shows suspicious vitals. AI Risk: {ml_res['risk_score']}%. Condition: {ml_res['possible_condition']}."
                    alert = HealthAlert(
                        animal_id=animal.animal_id,
                        prediction_id=ai_pred.prediction_id,
                        alert_type="AI_HIGH_RISK",
                        severity="HIGH",
                        message=alert_msg,
                        created_at=datetime.datetime.utcnow(),
                        status="OPEN"
                    )
                    db.add(alert)
                    if animal.status == "Healthy":
                        animal.status = "Under Observation"
                    db.flush()

                s_id = new_record.health_record_id
                out_data = {
                    "health_record_id": s_id,
                    "animal_id": animal.animal_id,
                    "tag_number": animal.tag_number,
                    "predicted_risk": ml_res["predicted_risk"],
                    "risk_score": ml_res["risk_score"]
                }

            # --- FEEDING RECORDS ---
            elif m.entity_type == "feeding_record":
                animal_id = resolve_animal_id(m.payload.get("animal_id"))
                animal = db.query(Livestock).filter(Livestock.animal_id == animal_id).first()
                if not animal:
                    raise ValueError(f"Livestock animal with ID {animal_id} not found")
                verify_animal_farm_access(animal)

                feed_time = datetime.datetime.utcnow()
                if m.client_timestamp:
                    try:
                        feed_time = datetime.datetime.fromisoformat(m.client_timestamp.replace("Z", "+00:00")).replace(tzinfo=None)
                    except Exception:
                        feed_time = datetime.datetime.utcnow()

                new_feed = FeedingRecord(
                    animal_id=animal.animal_id,
                    feeding_time=feed_time,
                    feed_type=m.payload.get("feed_type", "Standard Hay"),
                    quantity=float(m.payload.get("quantity", 10.0)),
                    water_quantity=float(m.payload.get("water_quantity", 0.0)),
                    notes=m.payload.get("notes")
                )
                db.add(new_feed)
                db.flush()
                s_id = new_feed.feeding_id
                out_data = {
                    "feeding_id": s_id,
                    "animal_id": animal.animal_id,
                    "feed_type": new_feed.feed_type
                }

            # --- VACCINATIONS ---
            elif m.entity_type == "vaccination":
                animal_id = resolve_animal_id(m.payload.get("animal_id"))
                animal = db.query(Livestock).filter(Livestock.animal_id == animal_id).first()
                if not animal:
                    raise ValueError(f"Livestock animal with ID {animal_id} not found")
                verify_animal_farm_access(animal)

                vaccine_id = int(m.payload.get("vaccine_id"))
                vaccine = db.query(Vaccine).filter(Vaccine.vaccine_id == vaccine_id).first()
                if not vaccine:
                    raise ValueError(f"Vaccine with ID {vaccine_id} not found")

                v_date = datetime.datetime.strptime(m.payload.get("vaccination_date"), "%Y-%m-%d").date()
                n_date = datetime.datetime.strptime(m.payload.get("next_due_date"), "%Y-%m-%d").date()

                new_vax = Vaccination(
                    animal_id=animal.animal_id,
                    vaccine_id=vaccine_id,
                    administered_by=current_user.user_id,
                    vaccination_date=v_date,
                    next_due_date=n_date,
                    notes=m.payload.get("notes")
                )
                db.add(new_vax)
                db.flush()
                s_id = new_vax.vaccination_id
                out_data = {
                    "vaccination_id": s_id,
                    "animal_id": animal.animal_id,
                    "vaccine_name": vaccine.vaccine_name
                }

            # --- TREATMENTS ---
            elif m.entity_type == "treatment":
                if current_user.role not in ["ADMIN", "VETERINARIAN"]:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Only Veterinarians and Admins may log medical treatments"
                    )

                animal_id = resolve_animal_id(m.payload.get("animal_id"))
                animal = db.query(Livestock).filter(Livestock.animal_id == animal_id).first()
                if not animal:
                    raise ValueError(f"Animal with ID {animal_id} not found")

                vet = db.query(Veterinarian).filter(Veterinarian.user_id == current_user.user_id).first()
                vet_id = vet.veterinarian_id if vet else None

                t_date = datetime.datetime.strptime(m.payload.get("treatment_date"), "%Y-%m-%d").date()
                disease_id = int(m.payload.get("disease_id")) if m.payload.get("disease_id") else None
                med_id = int(m.payload.get("medicine_id")) if m.payload.get("medicine_id") else None
                t_status = m.payload.get("status", "Ongoing")

                new_treatment = Treatment(
                    animal_id=animal.animal_id,
                    veterinarian_id=vet_id,
                    disease_id=disease_id,
                    treatment_date=t_date,
                    treatment_description=m.payload.get("treatment_description", "Treatment logged via sync"),
                    medicine_id=med_id,
                    dosage=m.payload.get("dosage"),
                    duration=m.payload.get("duration"),
                    status=t_status,
                    notes=m.payload.get("notes")
                )
                db.add(new_treatment)

                if disease_id:
                    existing_dh = db.query(DiseaseHistory).filter(
                        DiseaseHistory.animal_id == animal.animal_id,
                        DiseaseHistory.disease_id == disease_id,
                        DiseaseHistory.status == "Active"
                    ).first()
                    if not existing_dh:
                        dh = DiseaseHistory(
                            animal_id=animal.animal_id,
                            disease_id=disease_id,
                            diagnosed_by=current_user.user_id,
                            diagnosis_date=t_date,
                            diagnosis_notes=m.payload.get("treatment_description"),
                            status="Active"
                        )
                        db.add(dh)

                if t_status == "Ongoing":
                    animal.status = "Sick"

                animal.updated_at = datetime.datetime.utcnow()
                db.flush()
                s_id = new_treatment.treatment_id
                out_data = {
                    "treatment_id": s_id,
                    "animal_id": animal.animal_id,
                    "status": new_treatment.status
                }

            # --- DISEASE HISTORY ---
            elif m.entity_type == "disease_history":
                if current_user.role not in ["ADMIN", "VETERINARIAN"]:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Only Veterinarians and Admins may log disease diagnosis"
                    )

                animal_id = resolve_animal_id(m.payload.get("animal_id"))
                animal = db.query(Livestock).filter(Livestock.animal_id == animal_id).first()
                if not animal:
                    raise ValueError(f"Animal with ID {animal_id} not found")

                disease_id = int(m.payload.get("disease_id"))
                disease = db.query(Disease).filter(Disease.disease_id == disease_id).first()
                if not disease:
                    raise ValueError(f"Disease with ID {disease_id} not found")

                diag_date = datetime.datetime.strptime(m.payload.get("diagnosis_date"), "%Y-%m-%d").date()
                rec_date = None
                if m.payload.get("recovery_date"):
                    rec_date = datetime.datetime.strptime(m.payload.get("recovery_date"), "%Y-%m-%d").date()

                status_val = m.payload.get("status", "Active")
                new_dh = DiseaseHistory(
                    animal_id=animal.animal_id,
                    disease_id=disease_id,
                    diagnosed_by=current_user.user_id,
                    diagnosis_date=diag_date,
                    symptoms=m.payload.get("symptoms"),
                    diagnosis_notes=m.payload.get("diagnosis_notes"),
                    recovery_date=rec_date,
                    status=status_val
                )
                if status_val == "Active":
                    animal.status = "Sick"

                animal.updated_at = datetime.datetime.utcnow()
                db.add(new_dh)
                db.flush()
                s_id = new_dh.history_id
                out_data = {
                    "history_id": s_id,
                    "animal_id": animal.animal_id,
                    "disease_name": disease.disease_name,
                    "status": new_dh.status
                }

            else:
                raise ValueError(f"Unsupported entity type for synchronization: '{m.entity_type}'")

            # 3. Add IdempotencyRecord to the same transaction
            idemp = IdempotencyRecord(
                idempotency_key=m.idempotency_key,
                user_id=current_user.user_id,
                entity_type=m.entity_type,
                action=m.action,
                client_uuid=m.client_uuid,
                server_id=s_id,
                response_data=json.dumps(out_data) if out_data else None,
                created_at=datetime.datetime.utcnow()
            )
            db.add(idemp)

            # Single atomic commit for mutation + side effects + IdempotencyRecord
            db.commit()

            results.append(SyncItemResult(
                mutation_id=m.mutation_id,
                idempotency_key=m.idempotency_key,
                entity_type=m.entity_type,
                status="synced",
                server_id=s_id,
                client_uuid=m.client_uuid,
                data=out_data,
                error=None
            ))
            synced_count += 1

        except HTTPException as he:
            db.rollback()
            failed_count += 1
            status_label = "conflict" if he.status_code == 409 else "failed"
            results.append(SyncItemResult(
                mutation_id=m.mutation_id,
                idempotency_key=m.idempotency_key,
                entity_type=m.entity_type,
                status=status_label,
                error=f"HTTP {he.status_code}: {he.detail}"
            ))
        except Exception as e:
            db.rollback()
            failed_count += 1
            results.append(SyncItemResult(
                mutation_id=m.mutation_id,
                idempotency_key=m.idempotency_key,
                entity_type=m.entity_type,
                status="failed",
                error=str(e)
            ))

    return SyncPushResponse(
        results=results,
        id_mappings=id_mappings,
        total_processed=len(ordered_mutations),
        total_synced=synced_count,
        total_failed=failed_count
    )
