from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models import Restaurant, Dish

router = APIRouter(
    prefix="/api/search",
    tags=["Restaurant Search"]
)


@router.get("/restaurants")
def search_restaurants(
    city: str = None,
    search: str = None,
    cuisine: str = None,
    food_preference: str = None,
    min_rating: float = Query(default=None, ge=0, le=5),
    is_open: bool = None,
    price_min: int = Query(default=None, ge=0),
    price_max: int = Query(default=None, ge=0),
    price_band: int = Query(default=None, ge=1, le=4),
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db)
):
    if price_min is not None and price_max is not None:
        if price_min > price_max:
            return {
                "total": 0,
                "limit": limit,
                "offset": offset,
                "returned": 0,
                "restaurants": []
            }

    # Average dish price for each restaurant.
    average_price_query = (
        db.query(
            Dish.restaurant_id.label("restaurant_id"),
            func.avg(Dish.price).label("average_price")
        )
        .group_by(Dish.restaurant_id)
        .subquery()
    )

    query = (
        db.query(
            Restaurant,
            average_price_query.c.average_price
        )
        .outerjoin(
            average_price_query,
            Restaurant.id == average_price_query.c.restaurant_id
        )
    )

    # City filter
    if city and city.strip():
        query = query.filter(
            Restaurant.city.ilike(f"%{city.strip()}%")
        )

    # Search restaurant name or cuisine
    if search and search.strip():
        search_value = f"%{search.strip()}%"

        query = query.filter(
            (Restaurant.name.ilike(search_value)) |
            (Restaurant.cuisine.ilike(search_value))
        )

    # Cuisine filter
    if cuisine and cuisine.strip():
        query = query.filter(
            Restaurant.cuisine.ilike(f"%{cuisine.strip()}%")
        )

    # Food preference filter
    if food_preference:
        preference = food_preference.strip().lower()

        if preference == "veg":
            query = query.filter(
                Restaurant.dishes.any(
                    Dish.veg_type == "veg"
                )
            )

        elif preference == "nonveg":
            query = query.filter(
                Restaurant.dishes.any(
                    Dish.veg_type == "nonveg"
                )
            )

        elif preference == "eggetarian":
            query = query.filter(
                Restaurant.dishes.any(
                    Dish.veg_type.in_(["veg", "egg"])
                )
            )

        elif preference == "jain":
            query = query.filter(
                Restaurant.dishes.any(
                    (Dish.veg_type == "veg") &
                    (Dish.jain_friendly.is_(True))
                )
            )

        else:
            return {
                "total": 0,
                "limit": limit,
                "offset": offset,
                "returned": 0,
                "restaurants": []
            }

    # Minimum rating
    if min_rating is not None:
        query = query.filter(
            Restaurant.rating >= min_rating
        )

    # Availability
    if is_open is not None:
        query = query.filter(
            Restaurant.is_open == is_open
        )

    # Existing restaurant price category
    if price_band is not None:
        query = query.filter(
            Restaurant.price_band == price_band
        )

    # Estimated average menu price
    if price_min is not None:
        query = query.filter(
            average_price_query.c.average_price >= price_min
        )

    if price_max is not None:
        query = query.filter(
            average_price_query.c.average_price <= price_max
        )

    total = query.count()

    results = (
        query
        .order_by(Restaurant.id)
        .offset(offset)
        .limit(limit)
        .all()
    )

    restaurants = []

    for restaurant, average_price in results:
        restaurant_data = {
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "description": restaurant.description,
            "lat": restaurant.lat,
            "lng": restaurant.lng,
            "rating": restaurant.rating,
            "open_hours": restaurant.open_hours,
            "is_open": restaurant.is_open,
            "price_band": restaurant.price_band,
            "estimated_price_per_person": (
                round(float(average_price))
                if average_price is not None
                else None
            )
        }

        restaurants.append(restaurant_data)

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "returned": len(restaurants),
        "restaurants": restaurants
    }