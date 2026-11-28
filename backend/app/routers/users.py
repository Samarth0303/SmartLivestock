from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.database.connection import get_db
from backend.app.models.all_models import User
from backend.app.schemas.all_schemas import UserOut
from backend.app.auth.security import require_roles

router = APIRouter(prefix="/api/users", tags=["Users Management (Admin)"])

@router.get("", response_model=List[UserOut])
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["ADMIN"]))
):
    return db.query(User).all()
