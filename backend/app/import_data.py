
import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Restaurant, Dish


DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def import_dataset():
    db: Session = SessionLocal()

    try:
        # Read restaurant JSON
        with open(DATA_DIR / "restaurants.json", "r", encoding="utf-8") as file:
            restaurants_data = json.load(file)

        # Read dish JSON
        with open(DATA_DIR / "dishes.json", "r", encoding="utf-8") as file:
            dishes_data = json.load(file)

        # Import restaurants
        for item in restaurants_data:
            restaurant = db.get(Restaurant, item["id"])

            if restaurant is None:
                restaurant = Restaurant(**item)
                db.add(restaurant)
            else:
                for key, value in item.items():
                    setattr(restaurant, key, value)

        db.flush()

        # Import dishes
        for item in dishes_data:
            dish = db.get(Dish, item["id"])

            if dish is None:
                dish = Dish(**item)
                db.add(dish)
            else:
                for key, value in item.items():
                    setattr(dish, key, value)

        db.commit()

        print("Dataset imported successfully!")
        print(f"Restaurants processed: {len(restaurants_data)}")
        print(f"Dishes processed: {len(dishes_data)}")

    except Exception as error:
        db.rollback()
        print("Dataset import failed:", error)
        raise

    finally:
        db.close()


if __name__ == "__main__":
    import_dataset()
