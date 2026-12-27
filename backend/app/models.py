
from sqlalchemy import (
    Column,
    String,
    Float,
    Integer,
    Boolean,
    ForeignKey,
    JSON,
)
from sqlalchemy.orm import relationship

from app.database import Base


class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    city = Column(String, nullable=False)
    cuisine = Column(String)
    description = Column(String)
    lat = Column(Float)
    lng = Column(Float)
    rating = Column(Float)
    open_hours = Column(String)
    is_open = Column(Boolean, default=True)
    price_band = Column(Integer)

    dishes = relationship(
        "Dish",
        back_populates="restaurant"
    )


class Dish(Base):
    __tablename__ = "dishes"

    # Existing fields
    id = Column(String, primary_key=True)

    restaurant_id = Column(
        String,
        ForeignKey("restaurants.id"),
        nullable=False
    )

    name = Column(String, nullable=False)
    veg_type = Column(String, nullable=False)
    jain_friendly = Column(Boolean, default=False)
    spice_level = Column(Integer)
    allergens = Column(JSON, default=list)
    price = Column(Integer, nullable=False)
    prep_minutes = Column(Integer)
    rating = Column(Float)

    # 1. Food descriptions and images
    description = Column(String, nullable=True)
    image_url = Column(String, nullable=True)

    # 2. Food categories
    category = Column(String, nullable=True)

    # 3. Food availability
    is_available = Column(Boolean, default=True, nullable=False)

    # 4. Ingredients
    ingredients = Column(JSON, default=list, nullable=False)

    # 5. Food sizes and variants
    # Example: Small ₹100, Medium ₹150, Large ₹200
    variants = Column(JSON, default=list, nullable=False)

    # 6. Customer customization options
    # Example: spice level, sugar level, preparation preference
    customization_options = Column(
        JSON,
        default=list,
        nullable=False
    )

    # 7. Extra toppings and add-ons
    # Example: extra cheese ₹30, extra paneer ₹40
    addons = Column(JSON, default=list, nullable=False)

    # 8. Popular and recommended dishes
    is_popular = Column(Boolean, default=False, nullable=False)
    is_recommended = Column(Boolean, default=False, nullable=False)

    # Relationships
    restaurant = relationship(
        "Restaurant",
        back_populates="dishes"
    )
