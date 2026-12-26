
import secrets
from datetime import datetime, timedelta, timezone

from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database import get_db
from app.user_models import User
from app.cart_models import Cart, CartItem
from app.models import Restaurant, Dish
from app.order_models import Order, OrderItem, OrderConfirmation
from app.auth import decode_access_token


router = APIRouter(
    prefix="/api/orders",
    tags=["Order Management"]
)

security = HTTPBearer()


# ==========================================
# REQUEST MODELS
# ==========================================

class PlaceOrderRequest(BaseModel):
    confirmation_id: str


class OrderApprovalRequest(BaseModel):
    confirmation_id: str


# ==========================================
# AUTHENTICATION
# ==========================================

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    user = db.query(User).filter(
        User.id == user_id,
        User.is_active == True
    ).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="User not found or inactive"
        )

    return user


# ==========================================
# CONFIRMATION VALIDATION
# ==========================================

def get_valid_confirmation(
    confirmation_id: str,
    user_id: int,
    db: Session
):
    confirmation = db.query(OrderConfirmation).filter(
        OrderConfirmation.confirmation_id == confirmation_id,
        OrderConfirmation.user_id == user_id
    ).with_for_update().first()

    if not confirmation:
        raise HTTPException(
            status_code=400,
            detail="Invalid confirmation ID"
        )

    if confirmation.is_used:
        raise HTTPException(
            status_code=400,
            detail="Confirmation ID has already been used"
        )

    now = datetime.now(timezone.utc)
    expires_at = confirmation.expires_at

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(
            tzinfo=timezone.utc
        )

    if expires_at <= now:
        raise HTTPException(
            status_code=400,
            detail="Confirmation expired. Preview your order again."
        )

    return confirmation


# ==========================================
# CART SNAPSHOT HELPER
# ==========================================

def build_cart_snapshot(cart, db: Session):

    items = db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).all()

    if not items:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty"
        )

    current_items = []

    for item in items:

        dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        if not dish:
            raise HTTPException(
                status_code=400,
                detail=f"Dish {item.dish_id} is unavailable"
            )

        current_items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": item.quantity,
            "unit_price": item.unit_price,
            "item_total": item.quantity * item.unit_price
        })

    total_amount = sum(
        item["item_total"] for item in current_items
    )

    snapshot = {
        "restaurant_id": cart.restaurant_id,
        "items": current_items,
        "total_amount": total_amount
    }

    return snapshot, current_items


# ==========================================
# RESTAURANT VALIDATION
# ==========================================

def validate_restaurant(restaurant_id, db: Session):

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

    if not restaurant or not restaurant.is_open:
        raise HTTPException(
            status_code=400,
            detail="Restaurant is currently closed"
        )

    return restaurant


# ==========================================
# PREVIEW ORDER
# ==========================================

@router.get("/preview")
def preview_order(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    cart = db.query(Cart).filter(
        Cart.user_id == user.id
    ).first()

    if not cart:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty"
        )

    restaurant = validate_restaurant(
        cart.restaurant_id,
        db
    )

    cart_snapshot, order_items = build_cart_snapshot(
        cart,
        db
    )

    subtotal = cart_snapshot["total_amount"]

    confirmation_id = secrets.token_urlsafe(32)

    expires_at = (
        datetime.now(timezone.utc)
        + timedelta(minutes=5)
    )

    confirmation = OrderConfirmation(
        confirmation_id=confirmation_id,
        user_id=user.id,
        cart_snapshot=cart_snapshot,
        total_amount=subtotal,
        expires_at=expires_at,
        is_used=False
    )

    try:
        db.add(confirmation)
        db.commit()

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Could not generate order confirmation"
        )

    return {
        "message": "Order preview generated successfully",
        "confirmation_id": confirmation_id,
        "expires_at": expires_at.isoformat(),
        "customer": user.name,
        "delivery_address": user.address or user.city,
        "restaurant": restaurant.name,
        "items": order_items,
        "total_items": len(order_items),
        "subtotal": subtotal,
        "delivery_charge": 0,
        "total_amount": subtotal,
        "status": "awaiting_confirmation"
    }


# ==========================================
# NORMAL CUSTOMER APPROVAL
# ==========================================

@router.post("/approve")
def approve_order(
    request: OrderApprovalRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    try:

        confirmation = get_valid_confirmation(
            request.confirmation_id,
            user.id,
            db
        )

        cart = db.query(Cart).filter(
            Cart.user_id == user.id
        ).with_for_update().first()

        if not cart:
            raise HTTPException(
                status_code=400,
                detail="Your cart is empty"
            )

        current_snapshot, _ = build_cart_snapshot(
            cart,
            db
        )

        if current_snapshot != confirmation.cart_snapshot:
            raise HTTPException(
                status_code=400,
                detail="Your cart has changed. Preview your order again."
            )

        validate_restaurant(
            cart.restaurant_id,
            db
        )

        if not confirmation.customer_approved_at:

            confirmation.customer_approved_at = (
                datetime.now(timezone.utc)
            )

        db.commit()

        return {
            "message": "Customer approval recorded",
            "status": "approved"
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Could not record approval"
        )


# ==========================================
# HIGH-VALUE CUSTOMER APPROVAL
# ==========================================

@router.post("/approve-high-value")
def approve_high_value_order(
    request: OrderApprovalRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    try:

        confirmation = get_valid_confirmation(
            request.confirmation_id,
            user.id,
            db
        )

        # Normal approval must happen first.
        if not confirmation.customer_approved_at:
            raise HTTPException(
                status_code=400,
                detail="Normal customer approval is required first"
            )

        # Additional approval only for amounts above Rs. 2000.
        if confirmation.total_amount <= 2000:
            raise HTTPException(
                status_code=400,
                detail="Additional approval is only required above Rs. 2000"
            )

        # Lock the cart.
        cart = db.query(Cart).filter(
            Cart.user_id == user.id
        ).with_for_update().first()

        if not cart:
            raise HTTPException(
                status_code=400,
                detail="Your cart is empty"
            )

        # Rebuild the current cart snapshot.
        current_snapshot, _ = build_cart_snapshot(
            cart,
            db
        )

        # Compare current cart with approved preview.
        if current_snapshot != confirmation.cart_snapshot:
            raise HTTPException(
                status_code=400,
                detail="Your cart has changed. Preview your order again."
            )

        current_total = current_snapshot["total_amount"]

        if current_total != confirmation.total_amount:
            raise HTTPException(
                status_code=400,
                detail="Order amount has changed. Preview your order again."
            )

        # Check restaurant availability.
        validate_restaurant(
            cart.restaurant_id,
            db
        )

        # Record high-value approval.
        if not confirmation.high_value_approved_at:

            confirmation.high_value_approved_at = (
                datetime.now(timezone.utc)
            )

        db.commit()

        return {
            "message": "High-value approval recorded",
            "status": "high_value_approved"
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Could not record high-value approval"
        )


# ==========================================
# PLACE ORDER
# ==========================================

@router.post("/place")
def place_order(
    request: PlaceOrderRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    try:

        confirmation = get_valid_confirmation(
            request.confirmation_id,
            user.id,
            db
        )

        # Require normal customer approval.
        if not confirmation.customer_approved_at:
            raise HTTPException(
                status_code=403,
                detail="Customer approval is required before placing the order."
            )

        # Lock the cart.
        cart = db.query(Cart).filter(
            Cart.user_id == user.id
        ).with_for_update().first()

        if not cart:
            raise HTTPException(
                status_code=400,
                detail="Your cart is empty"
            )

        # Rebuild the cart snapshot.
        current_snapshot, current_items = build_cart_snapshot(
            cart,
            db
        )

        if current_snapshot != confirmation.cart_snapshot:
            raise HTTPException(
                status_code=400,
                detail="Your cart has changed. Preview your order again."
            )

        # Validate restaurant.
        restaurant = validate_restaurant(
            cart.restaurant_id,
            db
        )

        total_amount = current_snapshot["total_amount"]

        # Require separate approval for high-value orders.
        if (
            total_amount > 2000
            and not confirmation.high_value_approved_at
        ):

            raise HTTPException(
                status_code=403,
                detail="Additional customer approval is required for orders above Rs. 2000."
            )

        # Create order.
        order = Order(
            user_id=user.id,
            restaurant_id=restaurant.id,
            status="placed",
            total_amount=total_amount,
            delivery_address=user.address or user.city
        )

        db.add(order)
        db.flush()

        # Create order items.
        for item in current_items:

            db.add(
                OrderItem(
                    order_id=order.id,
                    dish_id=item["dish_id"],
                    dish_name=item["dish_name"],
                    quantity=item["quantity"],
                    unit_price=item["unit_price"],
                    item_total=item["item_total"]
                )
            )

        # Mark confirmation as used.
        confirmation.is_used = True

        # Clear cart.
        db.query(CartItem).filter(
            CartItem.cart_id == cart.id
        ).delete(synchronize_session=False)

        cart.restaurant_id = None

        db.commit()
        db.refresh(order)

        return {
            "message": "Order placed successfully",
            "order_id": order.id,
            "restaurant": restaurant.name,
            "total_amount": total_amount,
            "status": order.status
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to place order"
        )


# ==========================================
# TRACK ORDER
# ==========================================

@router.get("/{order_id}/track")
def track_order(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user.id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return {
        "order_id": order.id,
        "restaurant_id": order.restaurant_id,
        "status": order.status,
        "total_amount": order.total_amount,
        "delivery_address": order.delivery_address,
        "created_at": order.created_at,
        "items": [
            {
                "dish_id": item.dish_id,
                "dish_name": item.dish_name,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "item_total": item.item_total
            }
            for item in order.items
        ]
    }


# ==========================================
# UPDATE ORDER STATUS
# ==========================================

@router.patch("/{order_id}/status")
def update_order_status(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user.id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    status_flow = [
        "placed",
        "confirmed",
        "preparing",
        "out_for_delivery",
        "delivered"
    ]

    if order.status == "cancelled":
        raise HTTPException(
            status_code=400,
            detail="Cancelled orders cannot be updated"
        )

    if order.status == "delivered":
        raise HTTPException(
            status_code=400,
            detail="Order is already delivered"
        )

    current_index = status_flow.index(order.status)

    order.status = status_flow[current_index + 1]

    db.commit()
    db.refresh(order)

    return {
        "message": "Order status updated successfully",
        "order_id": order.id,
        "status": order.status
    }


# ==========================================
# CANCEL ORDER
# ==========================================

@router.patch("/{order_id}/cancel")
def cancel_order(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user.id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    if order.status == "cancelled":
        raise HTTPException(
            status_code=400,
            detail="Order is already cancelled"
        )

    if order.status in ["out_for_delivery", "delivered"]:
        raise HTTPException(
            status_code=400,
            detail="Order cannot be cancelled at this stage"
        )

    order.status = "cancelled"

    db.commit()
    db.refresh(order)

    return {
        "message": "Order cancelled successfully",
        "order_id": order.id,
        "status": order.status
    }
