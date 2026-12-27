
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.database import get_db
from app.models import Restaurant, Dish
from app.dish_images import image_url_for_dish


router = APIRouter(
    prefix="/api/restaurants",
    tags=["Menu"]
)


@router.get("/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    search: str = None,
    veg_type: str = None,
    category: str = None,

    min_price: float = Query(default=None, ge=0),
    max_price: float = Query(default=None, ge=0),

    jain_friendly: bool = None,

    available_only: bool = True,
    popular_only: bool = False,
    recommended_only: bool = False,

    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),

    db: Session = Depends(get_db)
):
    # Find restaurant
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

    if restaurant is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    # Base dish query
    dish_query = db.query(Dish).filter(
        Dish.restaurant_id == restaurant_id
    )

    # Search by dish name or description
    if search and search.strip():
        search_term = f"%{search.strip()}%"

        dish_query = dish_query.filter(
            or_(
                Dish.name.ilike(search_term),
                Dish.description.ilike(search_term)
            )
        )

    # Food type filter
    if veg_type:
        dish_query = dish_query.filter(
            Dish.veg_type == veg_type.strip().lower()
        )

    # Category filter
    if category and category.strip():
        dish_query = dish_query.filter(
            Dish.category.ilike(category.strip())
        )

    # Minimum price
    if min_price is not None:
        dish_query = dish_query.filter(
            Dish.price >= min_price
        )

    # Maximum price
    if max_price is not None:
        dish_query = dish_query.filter(
            Dish.price <= max_price
        )

    if (
        min_price is not None
        and max_price is not None
        and min_price > max_price
    ):
        raise HTTPException(
            status_code=400,
            detail="Minimum price cannot exceed maximum price."
        )

    # Jain-friendly filter
    if jain_friendly is not None:
        dish_query = dish_query.filter(
            Dish.jain_friendly == jain_friendly
        )

    # Availability filter
    if available_only:
        dish_query = dish_query.filter(
            Dish.is_available.is_(True)
        )

    # Popular dishes
    if popular_only:
        dish_query = dish_query.filter(
            Dish.is_popular.is_(True)
        )

    # Recommended dishes
    if recommended_only:
        dish_query = dish_query.filter(
            Dish.is_recommended.is_(True)
        )

    # Hide dishes without an exact reviewed photo from the active catalog.
    # Keep source/database rows intact so the original competition dataset
    # can be restored or completed later without data loss.
    pictured_dishes = [
        dish for dish in dish_query.order_by(Dish.id).all()
        if image_url_for_dish(dish.name, dish.id)
    ]
    total = len(pictured_dishes)
    dishes = pictured_dishes[offset:offset + limit]

    # Return menu details
    menu = []

    for dish in dishes:
        menu.append({
            "id": dish.id,
            "restaurant_id": dish.restaurant_id,
            "name": dish.name,
            "description": dish.description,
            "image_url": image_url_for_dish(dish.name, dish.id),
            "category": dish.category,

            "veg_type": dish.veg_type,
            "jain_friendly": dish.jain_friendly,
            "spice_level": dish.spice_level,

            "price": dish.price,
            "prep_minutes": dish.prep_minutes,
            "rating": dish.rating,

            "is_available": dish.is_available,

            "ingredients": dish.ingredients or [],
            "allergens": dish.allergens or [],

            "variants": dish.variants or [],
            "customization_options": (
                dish.customization_options or []
            ),
            "addons": dish.addons or [],

            "is_popular": dish.is_popular,
            "is_recommended": dish.is_recommended
        })

    return {
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "total_dishes": total,
        "limit": limit,
        "offset": offset,
        "returned": len(menu),
        "menu": menu
    }
