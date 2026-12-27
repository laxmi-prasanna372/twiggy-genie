
from sqlalchemy import inspect, text

from app.database import engine


NEW_COLUMNS = {
    "description": "VARCHAR",
    "image_url": "VARCHAR",
    "category": "VARCHAR",
    "is_available": "BOOLEAN NOT NULL DEFAULT TRUE",
    "ingredients": "JSON NOT NULL DEFAULT '[]'::json",
    "variants": "JSON NOT NULL DEFAULT '[]'::json",
    "customization_options": "JSON NOT NULL DEFAULT '[]'::json",
    "addons": "JSON NOT NULL DEFAULT '[]'::json",
    "is_popular": "BOOLEAN NOT NULL DEFAULT FALSE",
    "is_recommended": "BOOLEAN NOT NULL DEFAULT FALSE",
}


def migrate():
    inspector = inspect(engine)

    if "dishes" not in inspector.get_table_names():
        raise RuntimeError("The dishes table does not exist.")

    existing_columns = {
        column["name"]
        for column in inspector.get_columns("dishes")
    }

    with engine.begin() as connection:
        for column_name, column_definition in NEW_COLUMNS.items():
            if column_name not in existing_columns:
                connection.execute(
                    text(
                        f'ALTER TABLE dishes ADD COLUMN "{column_name}" '
                        f"{column_definition}"
                    )
                )
                print(f"Added column: {column_name}")
            else:
                print(f"Already exists: {column_name}")

    print("\nMenu database migration completed.")


if __name__ == "__main__":
    migrate()
