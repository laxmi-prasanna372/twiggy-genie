
from sqlalchemy import (
    Column,
    Integer,
    String,
    ForeignKey,
    DateTime,
    UniqueConstraint,
    CheckConstraint
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


# Cart model
class Cart(Base):
    __tablename__ = "carts"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        unique=True
    )

    restaurant_id = Column(
        String(20),
        ForeignKey("restaurants.id"),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    # Cart items relationship
    items = relationship(
        "CartItem",
        back_populates="cart",
        cascade="all, delete-orphan"
    )

    # Restaurant relationship
    restaurant = relationship("Restaurant")


# Cart item model
class CartItem(Base):
    __tablename__ = "cart_items"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    cart_id = Column(
        Integer,
        ForeignKey("carts.id"),
        nullable=False
    )

    dish_id = Column(
        String(20),
        ForeignKey("dishes.id"),
        nullable=False
    )

    quantity = Column(
        Integer,
        nullable=False,
        default=1
    )

    # Price stored when the dish is added
    unit_price = Column(
        Integer,
        nullable=False
    )

    # Cart relationship
    cart = relationship(
        "Cart",
        back_populates="items"
    )

    # Dish relationship
    dish = relationship("Dish")

    __table_args__ = (
        UniqueConstraint(
            "cart_id",
            "dish_id",
            name="unique_cart_dish"
        ),
        CheckConstraint(
            "quantity > 0",
            name="check_cart_quantity"
        ),
        CheckConstraint(
            "unit_price >= 0",
            name="check_cart_unit_price"
        )
    )
