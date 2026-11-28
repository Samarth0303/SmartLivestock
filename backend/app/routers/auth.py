from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.database.connection import get_db
from backend.app.models.all_models import User, Veterinarian
from backend.app.schemas.all_schemas import Token, LoginRequest, UserCreate, UserOut
from backend.app.auth.security import verify_password, hash_password, create_access_token, get_current_user

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

@router.post("/login", response_model=Token)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    access_token = create_access_token(data={"sub": user.email, "role": user.role, "user_id": user.user_id})
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": user.user_id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role
    }

@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    new_user = User(
        full_name=payload.full_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        phone=payload.phone,
        role=payload.role if payload.role in ['ADMIN', 'FARMER', 'VETERINARIAN'] else 'FARMER'
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    if new_user.role == 'VETERINARIAN':
        vet_profile = Veterinarian(
            user_id=new_user.user_id,
            specialization="General Veterinary Medicine",
            license_number=f"VET-LIC-REG-{new_user.user_id}",
            experience_years=1
        )
        db.add(vet_profile)
        db.commit()

    return new_user

@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user
