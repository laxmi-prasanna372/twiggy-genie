
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Restaurant, Dish

router = APIRouter(
    prefix="/api/restaurants",
    tags=["Menu"]
)


@router.get("/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    db: Session = Depends(get_db)
):
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

    if restaurant is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    dishes = db.query(Dish).filter(
        Dish.restaurant_id == restaurant_id
    ).all()

    return {
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "total_dishes": len(dishes),
        "menu": dishes
    }
