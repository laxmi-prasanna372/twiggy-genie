
import secrets

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.user_models import User
from app.auth import hash_password, create_access_token


router = APIRouter(
    prefix="/api/eval",
    tags=["Evaluation"]
)


class EvalProfile(BaseModel):
    diet: str
    allergens: list[str] = []
    city: str
    budget: int = Field(gt=0)


@router.post("/token")
def generate_eval_token(
    profile: EvalProfile,
    db: Session = Depends(get_db)
):
    if profile.diet not in ["veg", "jain", "eggetarian", "nonveg"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid diet preference"
        )

    email = f"eval_{secrets.token_hex(12)}@twiggy.local"
    password = secrets.token_urlsafe(32)

    user = User(
        name="Evaluation User",
        email=email,
        password_hash=hash_password(password),
        city=profile.city,
        diet=profile.diet,
        allergens=[
            allergen.strip().lower()
            for allergen in profile.allergens
        ],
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
