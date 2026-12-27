"""Read-only audit of image_url values in database and menu API responses."""

from pathlib import Path

from app.database import SessionLocal
from app.dish_images import image_url_for_dish
from app.menu_routes import get_menu
from app.models import Restaurant


def main() -> None:
    db = SessionLocal()
    try:
        restaurant_ids = db.query(Restaurant.id).order_by(Restaurant.id).all()
        checked = 0
        mapped = 0
        mismatches: list[str] = []
        missing_files: set[str] = set()

        for (restaurant_id,) in restaurant_ids:
            response = get_menu(
                restaurant_id=restaurant_id,
                search=None,
                veg_type=None,
                category=None,
                min_price=None,
                max_price=None,
                jain_friendly=None,
                available_only=False,
                popular_only=False,
                recommended_only=False,
                limit=100,
                offset=0,
                db=db,
            )
            for item in response["menu"]:
                checked += 1
                expected = image_url_for_dish(item["name"])
                if item["image_url"] != expected:
                    mismatches.append(item["id"])
                if item["image_url"]:
                    mapped += 1
                    path = Path("..") / "frontend" / "public" / item["image_url"].lstrip("/")
                    if not path.is_file():
                        missing_files.add(item["image_url"])

        print({
            "restaurants_checked": len(restaurant_ids),
            "api_dishes_checked": checked,
            "mapped_api_rows": mapped,
            "mismatches": len(mismatches),
            "missing_local_files": sorted(missing_files),
        })
        if mismatches or missing_files:
            raise SystemExit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()
