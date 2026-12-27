import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.user_models import User
from app.auth import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)

security = HTTPBearer()

ALLOWED_DIETS = {"veg", "nonveg", "jain", "eggetarian"}


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    city: str = Field(min_length=2, max_length=100)
    address: Optional[str] = Field(default=None, max_length=300)
    diet: str = "veg"
    allergens: list[str] = Field(default_factory=list, max_length=20)
    budget: int = Field(default=500, gt=0)

    @field_validator("name", "city")
    @classmethod
    def clean_required_text(cls, value):
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Must contain at least 2 characters")
        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return str(value).strip().lower()

    @field_validator("address")
    @classmethod
    def clean_address(cls, value):
        if value is None:
            return None
        value = value.strip()
        return value or None

    @field_validator("diet")
    @classmethod
    def validate_diet(cls, value):
        value = value.strip().lower()
        if value not in ALLOWED_DIETS:
            raise ValueError("Invalid diet preference")
        return value

    @field_validator("allergens")
    @classmethod
    def clean_allergens(cls, values):
        cleaned = []

        for item in values:
            item = item.strip().lower()

            if not item:
                raise ValueError("Allergen names cannot be empty")

            if item not in cleaned:
                cleaned.append(item)

        return cleaned


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return str(value).strip().lower()


@router.post("/register")
def register(
    request: RegisterRequest,
    db: Session = Depends(get_db)
):
    existing_user = db.query(User).filter(
        User.email == request.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    user = User(
        name=request.name,
        email=request.email,
        password_hash=hash_password(request.password),
        city=request.city,
        address=request.address,
        diet=request.diet,
        allergens=request.allergens,
        budget=request.budget
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Database error during registration")
        raise HTTPException(
            status_code=500,
            detail="Registration failed"
        )

    return {
        "message": "User registered successfully",
        "user_id": user.id
    }


@router.post("/login")
def login(
    request: LoginRequest,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.email == request.email
    ).first()

    if not user or not verify_password(
        request.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="User account is inactive"
        )

    token = create_access_token(user.id)

    return {
        "message": "Login successful",
        "access_token": token,
        "token_type": "bearer"
    }


@router.get("/me")
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    user = db.query(User).filter(
        User.id == user_id,
        User.is_active.is_(True)
    ).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid or inactive user"
        )

    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "city": user.city,
        "address": user.address,
        "diet": user.diet,
        "allergens": user.allergens,
        "budget": user.budget
    }

class UpdateBudgetRequest(BaseModel):
    budget: int = Field(gt=0, le=100000)


@router.patch("/budget")
def update_customer_budget(
    request: UpdateBudgetRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    user = db.query(User).filter(
        User.id == user_id,
        User.is_active.is_(True)
    ).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid or inactive user"
        )

    try:
        user.budget = request.budget
        db.commit()
        db.refresh(user)

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Budget update failed")
        raise HTTPException(
            status_code=500,
            detail="Could not update budget"
        )

    return {
        "message": "Budget updated successfully",
        "budget": user.budget
    }

# ==========================================
# UPDATE CUSTOMER PROFILE
# ==========================================

class UpdateProfileRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    city: Optional[str] = Field(default=None, min_length=2, max_length=100)
    address: Optional[str] = Field(default=None, max_length=300)
    diet: Optional[str] = None
    allergens: Optional[list[str]] = Field(default=None, max_length=20)

    @field_validator("name", "city")
    @classmethod
    def clean_profile_text(cls, value):
        if value is None:
            return value
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Must contain at least 2 characters")
        return value

    @field_validator("email")
    @classmethod
    def normalize_profile_email(cls, value):
        if value is None:
            return value
        return str(value).strip().lower()

    @field_validator("address")
    @classmethod
    def clean_profile_address(cls, value):
        if value is None:
            return None
        return value.strip() or None

    @field_validator("diet")
    @classmethod
    def validate_profile_diet(cls, value):
        if value is None:
            return value
        value = value.strip().lower()
        if value not in ALLOWED_DIETS:
            raise ValueError("Invalid food preference")
        return value

    @field_validator("allergens")
    @classmethod
    def clean_profile_allergens(cls, values):
        if values is None:
            return values

        cleaned = []
        for item in values:
            item = item.strip().lower()
            if not item:
                raise ValueError("Allergen names cannot be empty")
            if item not in cleaned:
                cleaned.append(item)

        return cleaned


@router.patch("/profile")
def update_customer_profile(
    request: UpdateProfileRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    user = db.query(User).filter(
        User.id == user_id,
        User.is_active.is_(True)
    ).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid or inactive user"
        )

    updates = request.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=400,
            detail="No profile changes provided"
        )

    # Required database fields cannot be set to null.
    for field in ("name", "email", "city", "diet", "allergens"):
        if field in updates and updates[field] is None:
            raise HTTPException(
                status_code=400,
                detail=f"{field} cannot be empty"
            )

    if "email" in updates:
        existing = db.query(User).filter(
            User.email == updates["email"],
            User.id != user_id
        ).first()

        if existing:
            raise HTTPException(
                status_code=409,
                detail="This email is already registered"
            )

    try:
        for field, value in updates.items():
            setattr(user, field, value)

        db.commit()
        db.refresh(user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Profile update conflicts with existing information"
        )

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Profile update failed")
        raise HTTPException(
            status_code=500,
            detail="Could not update profile"
        )

    return {
        "message": "Profile updated successfully",
        "profile": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "city": user.city,
            "address": user.address,
            "diet": user.diet,
            "allergens": user.allergens,
            "budget": user.budget
        }
    }
