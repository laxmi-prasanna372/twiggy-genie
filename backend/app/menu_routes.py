
from fastapi import APIRouter, Depends, HTTPException, Query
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
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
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

    dish_query = db.query(Dish).filter(
        Dish.restaurant_id == restaurant_id
    )

    total = dish_query.count()

    dishes = (
        dish_query
        .order_by(Dish.id)
        .offset(offset)
        .limit(limit)
        .all()
    )

    return {
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "total_dishes": total,
        "limit": limit,
        "offset": offset,
        "returned": len(dishes),
        "menu": dishes
    }
