
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Restaurant

router = APIRouter(
    prefix="/api/search",
    tags=["Restaurant Search"]
)


@router.get("/restaurants")
def search_restaurants(
    city: str = None,
    cuisine: str = None,
    min_rating: float = None,
    is_open: bool = None,
    price_band: int = None,
    db: Session = Depends(get_db)
):
    query = db.query(Restaurant)

    if city:
        query = query.filter(Restaurant.city.ilike(f"%{city}%"))

    if cuisine:
        query = query.filter(Restaurant.cuisine.ilike(f"%{cuisine}%"))

    if min_rating is not None:
        query = query.filter(Restaurant.rating >= min_rating)

    if is_open is not None:
        query = query.filter(Restaurant.is_open == is_open)

    if price_band is not None:
        query = query.filter(Restaurant.price_band == price_band)

    restaurants = query.all()

    return {
        "total": len(restaurants),
        "restaurants": restaurants
    }
