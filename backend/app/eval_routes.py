
import logging
import secrets

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.user_models import User
from app.auth import hash_password, create_access_token


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/eval",
    tags=["Evaluation"]
)


class EvalProfile(BaseModel):
    diet: str = Field(min_length=1, max_length=20)
    allergens: list[str] = Field(default_factory=list, max_length=20)
    city: str = Field(min_length=2, max_length=100)
    budget: int = Field(gt=0, le=100000)

    @field_validator("diet")
    @classmethod
    def validate_diet(cls, value):
        value = value.strip().lower()

        allowed_diets = {
            "veg",
            "jain",
            "eggetarian",
            "nonveg"
        }

        if value not in allowed_diets:
            raise ValueError("Invalid diet preference")

        return value

    @field_validator("city")
    @classmethod
    def clean_city(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("City cannot be empty")

        return value

    @field_validator("allergens")
    @classmethod
    def clean_allergens(cls, values):
        cleaned = []

        for allergen in values:
            allergen = allergen.strip().lower()

            if not allergen:
                continue

            if allergen not in cleaned:
                cleaned.append(allergen)

        return cleaned


@router.post("/token")
def generate_eval_token(
    profile: EvalProfile,
    db: Session = Depends(get_db)
):
    email = f"eval_{secrets.token_hex(12)}@twiggy.local"
    password = secrets.token_urlsafe(32)

    try:
        user = User(
            name="Evaluation User",
            email=email,
            password_hash=hash_password(password),
            city=profile.city,
            diet=profile.diet,
            allergens=profile.allergens,
            budget=profile.budget,
            is_active=True
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        token = create_access_token(user.id)

        return {
            "message": "Evaluation token generated successfully",
            "user_id": user.id,
            "access_token": token,
            "token_type": "bearer",
            "profile": {
                "diet": user.diet,
                "allergens": user.allergens,
                "city": user.city,
                "budget": user.budget
            }
        }

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Evaluation user creation failed")

        raise HTTPException(
            status_code=500,
            detail="Could not generate evaluation token"
        )
