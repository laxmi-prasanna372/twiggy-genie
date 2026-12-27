
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Restaurant, Dish

router = APIRouter(
    prefix="/api/search",
    tags=["Restaurant Search"]
)


@router.get("/restaurants")
def search_restaurants(
    city: str = None,
    cuisine: str = None,
    min_rating: float = Query(default=None, ge=0, le=5),
    is_open: bool = None,
    price_band: int = Query(default=None, ge=1, le=4),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db)
):
    query = db.query(Restaurant)

    if city:
        query = query.filter(
            Restaurant.city.ilike(f"%{city.strip()}%")
        )

    if cuisine:
        cuisine_value = cuisine.strip().lower()

        if cuisine_value in ("vegetarian", "veg"):
            query = query.filter(
                Restaurant.dishes.any(Dish.veg_type == "veg")
            )

        elif cuisine_value == "jain":
            query = query.filter(
                Restaurant.dishes.any(
                    (Dish.veg_type == "veg") &
                    (Dish.jain_friendly.is_(True))
                )
            )

        elif cuisine_value == "eggetarian":
            query = query.filter(
                Restaurant.dishes.any(
                    Dish.veg_type.in_(["veg", "egg"])
                )
            )

        elif cuisine_value == "nonveg":
            query = query.filter(
                Restaurant.dishes.any(Dish.veg_type == "nonveg")
            )

        else:
            query = query.filter(
                Restaurant.cuisine.ilike(f"%{cuisine.strip()}%")
            )

    if min_rating is not None:
        query = query.filter(Restaurant.rating >= min_rating)

    if is_open is not None:
        query = query.filter(Restaurant.is_open == is_open)

    if price_band is not None:
        query = query.filter(Restaurant.price_band == price_band)

    total = query.count()

    restaurants = (
        query.order_by(Restaurant.id)
        .offset(offset)
        .limit(limit)
        .all()
    )

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "returned": len(restaurants),
        "restaurants": restaurants
    }
