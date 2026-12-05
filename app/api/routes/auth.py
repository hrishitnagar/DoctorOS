
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.security import create_access_token, hash_password, verify_password
from app.database.connection import get_db
from app.models.user import User
from app.schemas.auth import DoctorRegisterRequest, DoctorRegisterResponse


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post(
    "/register",
    response_model=DoctorRegisterResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_doctor(
    payload: DoctorRegisterRequest,
    db: Session = Depends(get_db),
):
    """Register a new doctor account in a pending-approval state."""

    normalized_email = str(payload.email).strip().lower()
    existing_email = (
        db.query(User)
        .filter(func.lower(User.email) == normalized_email)
        .first()
    )
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    existing_reg = (
        db.query(User)
        .filter(
            func.lower(User.medical_registration_number)
            == payload.medical_registration_number.lower()
        )
        .first()
    )
    if existing_reg:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this medical registration number already exists.",
        )

    doctor = User(
        name=payload.name,
        email=normalized_email,
        password_hash=hash_password(payload.password),
        role="doctor",
        is_active=False,
        phone=payload.phone,
        medical_registration_number=payload.medical_registration_number,
        specialization=payload.specialization,
        hospital_name=payload.hospital_name,
    )

    try:
        db.add(doctor)
        db.commit()
        db.refresh(doctor)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create doctor account.",
        )

    record_audit_event(
        db=db,
        user_id=doctor.id,
        action="REGISTER",
        resource_type="user",
        resource_id=str(doctor.id),
        details={
            "role": "doctor",
            "status": "pending_approval",
            "specialization": doctor.specialization,
        },
    )

    return DoctorRegisterResponse(
        id=doctor.id,
        name=doctor.name,
        email=doctor.email,
        phone=doctor.phone,
        medical_registration_number=doctor.medical_registration_number,
        specialization=doctor.specialization,
        hospital_name=doctor.hospital_name,
        role=doctor.role,
        is_active=doctor.is_active,
        status="pending_approval",
        message=(
            "Registration submitted successfully. Your account is pending "
            "administrator approval before you can sign in."
        ),
    )


@router.post("/login")
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """Authenticate a user and return a JWT access token."""

    user = db.query(User).filter(
        func.lower(User.email) == form_data.username.strip().lower()
    ).first()

    if not user or not verify_password(
        form_data.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is inactive"
        )

    access_token = create_access_token(
        data={"sub": str(user.id)}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }
