
import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Restaurant, Dish
from app.dish_images import image_url_for_dish


DATA_DIR = Path(__file__).resolve().parent.parent / "data"


# Default values for newly imported dishes
DISH_DEFAULTS = {
    "description": None,
    "image_url": None,
    "category": "Other",
    "is_available": True,
    "ingredients": [],
    "variants": [],
    "customization_options": [],
    "addons": [],
    "is_popular": False,
    "is_recommended": False,
}


def import_dataset():
    db: Session = SessionLocal()

    try:
        restaurants_path = DATA_DIR / "restaurants.json"
        dishes_path = DATA_DIR / "dishes.json"

        with open(restaurants_path, "r", encoding="utf-8") as file:
            restaurants_data = json.load(file)

        with open(dishes_path, "r", encoding="utf-8") as file:
            dishes_data = json.load(file)

        if not isinstance(restaurants_data, list):
            raise ValueError("restaurants.json must contain a JSON list.")

        if not isinstance(dishes_data, list):
            raise ValueError("dishes.json must contain a JSON list.")

        # Import restaurants
        for item in restaurants_data:
            restaurant = db.get(Restaurant, item["id"])

            if restaurant is None:
                db.add(Restaurant(**item))
            else:
                for key, value in item.items():
                    setattr(restaurant, key, value)

        db.flush()

        # Import dishes
        for item in dishes_data:
            dish = db.get(Dish, item["id"])

            if dish is None:
                # Apply defaults only to newly created dishes
                dish_data = {
                    **DISH_DEFAULTS,
                    **item,
                }
                dish_data["image_url"] = image_url_for_dish(item.get("name"), item.get("id"))

                db.add(Dish(**dish_data))

            else:
                # Update only fields supplied by the JSON.
                # Existing menu descriptions, images, variants,
                # add-ons and other new fields remain untouched
                # if they are missing from the JSON.
                for key, value in item.items():
                    setattr(dish, key, value)
                # Reconcile legacy image references on every seed. Dataset
                # names without a reviewed photo are intentionally cleared.
                dish.image_url = image_url_for_dish(item.get("name"), item.get("id"))

        db.commit()

        print("\nDataset imported successfully!")
        print(f"Restaurants processed: {len(restaurants_data)}")
        print(f"Dishes processed: {len(dishes_data)}")

    except Exception as error:
        db.rollback()
        print("\nDataset import failed:", error)
        raise

    finally:
        db.close()


if __name__ == "__main__":
    import_dataset()
