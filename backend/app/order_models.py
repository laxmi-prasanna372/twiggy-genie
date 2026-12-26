
from sqlalchemy import (
    Column,
    Integer,
    String,
    ForeignKey,
    DateTime,
    Boolean,
    JSON
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


# Order model
class Order(Base):
    __tablename__ = "orders"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
        autoincrement=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    restaurant_id = Column(
        String(20),
        ForeignKey("restaurants.id"),
        nullable=False
    )

    status = Column(
        String(30),
        nullable=False,
        default="placed"
    )

    total_amount = Column(
        Integer,
        nullable=False
    )

    delivery_address = Column(
        String(500),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan"
    )


# Order item model
class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
        autoincrement=True
    )

    order_id = Column(
        Integer,
        ForeignKey("orders.id"),
        nullable=False
    )

    dish_id = Column(
        String(20),
        ForeignKey("dishes.id"),
        nullable=False
    )

    dish_name = Column(
        String(200),
        nullable=False
    )

    quantity = Column(
        Integer,
        nullable=False
    )

    unit_price = Column(
        Integer,
        nullable=False
    )

    item_total = Column(
        Integer,
        nullable=False
    )

    order = relationship(
        "Order",
        back_populates="items"
    )


# Order confirmation model
class OrderConfirmation(Base):
    __tablename__ = "order_confirmations"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
        autoincrement=True
    )

    confirmation_id = Column(
        String(255),
        unique=True,
        nullable=False,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    cart_snapshot = Column(
        JSON,
        nullable=False
    )

    total_amount = Column(
        Integer,
        nullable=False
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False
    )

    is_used = Column(
        Boolean,
        nullable=False,
        default=False
    )

    customer_approved_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    high_value_approved_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
