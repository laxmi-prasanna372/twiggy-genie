
import secrets
from datetime import datetime, timedelta, timezone

from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database import get_db
from app.user_models import User
from app.cart_models import Cart, CartItem
from app.models import Restaurant, Dish
from app.order_models import Order, OrderItem, OrderConfirmation
from app.auth import decode_access_token
from app.dish_images import image_url_for_dish


router = APIRouter(
    prefix="/api/orders",
    tags=["Order Management"]
)

security = HTTPBearer()

HIGH_VALUE_THRESHOLD = 2000
CONFIRMATION_EXPIRY_MINUTES = 5


# ==========================================
# REQUEST MODELS
# ==========================================

class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(min_length=20, max_length=200)


class OrderApprovalRequest(BaseModel):
    confirmation_id: str = Field(min_length=20, max_length=200)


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
        User.is_active.is_(True)
    ).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="User not found or inactive"
        )

    return user


# ==========================================
# DIET AND ALLERGEN VALIDATION
# ==========================================

def validate_diet(user: User, dish: Dish):

    diet = (user.diet or "").strip().lower()
    veg_type = (dish.veg_type or "").strip().lower()

    allowed_diets = [
        "veg",
        "nonveg",
        "jain",
        "eggetarian"
    ]

    allowed_veg_types = [
        "veg",
        "egg",
        "nonveg"
    ]

    if diet not in allowed_diets:
        raise HTTPException(
            status_code=400,
            detail="Invalid customer dietary preference"
        )

    if veg_type not in allowed_veg_types:
        raise HTTPException(
            status_code=400,
            detail="Dish has an invalid dietary classification"
        )

    if diet == "veg" and veg_type != "veg":
        raise HTTPException(
            status_code=400,
            detail="This dish is not suitable for vegetarian users"
        )

    if diet == "eggetarian" and veg_type == "nonveg":
        raise HTTPException(
            status_code=400,
            detail="Non-vegetarian dishes are not allowed"
        )

    if diet == "jain" and (
        veg_type != "veg" or not dish.jain_friendly
    ):
        raise HTTPException(
            status_code=400,
            detail="This dish is not suitable for Jain users"
        )

    user_allergens = {
        str(item).strip().lower()
        for item in (user.allergens or [])
    }

    dish_allergens = {
        str(item).strip().lower()
        for item in (dish.allergens or [])
    }

    matched_allergens = user_allergens.intersection(
        dish_allergens
    )

    if matched_allergens:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Dish contains allergens selected in your profile",
                "allergens": sorted(matched_allergens)
            }
        )


# ==========================================
# CUSTOMER BUDGET VALIDATION
# ==========================================

def validate_customer_budget(user: User, total_amount: int):

    budget = user.budget

    if budget is None or budget <= 0:
        raise HTTPException(
            status_code=400,
            detail="Please set a valid customer budget."
        )

    if total_amount < 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid order amount"
        )

    if total_amount > budget:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Your cart total ₹{total_amount} exceeds "
                f"your budget of ₹{budget}."
            )
        )


# ==========================================
# DELIVERY ADDRESS VALIDATION
# ==========================================

def validate_delivery_address(user: User):

    address = (user.address or "").strip()

    if not address:
        raise HTTPException(
            status_code=400,
            detail="Please add your delivery address before checkout."
        )

    return address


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
# RESTAURANT VALIDATION
# ==========================================

def validate_restaurant(restaurant_id, db: Session):

    if not restaurant_id:
        raise HTTPException(
            status_code=400,
            detail="Your cart has no selected restaurant"
        )

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

    if not restaurant:
        raise HTTPException(
            status_code=400,
            detail="Restaurant not found"
        )

    if not restaurant.is_open:
        raise HTTPException(
            status_code=400,
            detail="Restaurant is currently closed"
        )

    return restaurant


# ==========================================
# CART SNAPSHOT HELPER
# ==========================================

def build_cart_snapshot(cart, user: User, db: Session):

    items = db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).all()

    if not items:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty"
        )

    if not cart.restaurant_id:
        raise HTTPException(
            status_code=400,
            detail="Your cart has no selected restaurant"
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

        if dish.restaurant_id != cart.restaurant_id:
            raise HTTPException(
                status_code=400,
                detail="Cart contains a dish from another restaurant"
            )

        if item.quantity < 1 or item.quantity > 20:
            raise HTTPException(
                status_code=400,
                detail="Dish quantity must be between 1 and 20."
            )

        if (
            item.unit_price is None
            or item.unit_price < 0
            or dish.price is None
            or dish.price < 0
        ):
            raise HTTPException(
                status_code=400,
                detail="Invalid dish price"
            )

        if item.unit_price != dish.price:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"The price of {dish.name} has changed. "
                    "Remove and add the dish again."
                )
            )

        validate_diet(user, dish)

        current_items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "image_url": image_url_for_dish(dish.name, dish.id),
            "quantity": item.quantity,
            "unit_price": item.unit_price,
            "item_total": item.quantity * item.unit_price
        })

    total_amount = sum(
        item["item_total"]
        for item in current_items
    )

    validate_customer_budget(user, total_amount)

    snapshot = {
    "restaurant_id": cart.restaurant_id,
    "items": current_items,
    "total_amount": total_amount,
    "delivery_address": validate_delivery_address(user)
    }

    return snapshot, current_items


# ==========================================
# PREVIEW ORDER
# ==========================================

@router.get("/preview")
def preview_order(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    try:
        address = validate_delivery_address(user)

        cart = db.query(Cart).filter(
            Cart.user_id == user.id
        ).with_for_update().first()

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
            user,
            db
        )

        subtotal = cart_snapshot["total_amount"]

        confirmation_id = secrets.token_urlsafe(32)

        expires_at = (
            datetime.now(timezone.utc)
            + timedelta(minutes=CONFIRMATION_EXPIRY_MINUTES)
        )

        db.query(OrderConfirmation).filter(
            OrderConfirmation.user_id == user.id,
            OrderConfirmation.is_used.is_(False)
        ).update(
            {
                OrderConfirmation.is_used: True,
                OrderConfirmation.customer_approved_at: None,
                OrderConfirmation.high_value_approved_at: None
            },
            synchronize_session=False
        )

        confirmation = OrderConfirmation(
            confirmation_id=confirmation_id,
            user_id=user.id,
            cart_snapshot=cart_snapshot,
            total_amount=subtotal,
            expires_at=expires_at,
            is_used=False
        )

        db.add(confirmation)
        db.commit()

        return {
            "message": "Order preview generated successfully",
            "confirmation_id": confirmation_id,
            "expires_at": expires_at.isoformat(),
            "customer": user.name,
            "delivery_address": address,
            "restaurant": restaurant.name,
            "items": order_items,
            "total_items": len(order_items),
            "subtotal": subtotal,
            "delivery_charge": 0,
            "total_amount": subtotal,
            "additional_approval_required": (
                subtotal > HIGH_VALUE_THRESHOLD
            ),
            "status": "awaiting_confirmation"
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not generate order preview"
        )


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
        validate_delivery_address(user)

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
            user,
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
        validate_delivery_address(user)

        confirmation = get_valid_confirmation(
            request.confirmation_id,
            user.id,
            db
        )

        if not confirmation.customer_approved_at:
            raise HTTPException(
                status_code=400,
                detail="Normal customer approval is required first"
            )

        if confirmation.total_amount <= HIGH_VALUE_THRESHOLD:
            raise HTTPException(
                status_code=400,
                detail="Additional approval is only required above Rs. 2000"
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
            user,
            db
        )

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

        validate_restaurant(
            cart.restaurant_id,
            db
        )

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
        address = validate_delivery_address(user)

        confirmation = get_valid_confirmation(
            request.confirmation_id,
            user.id,
            db
        )

        if not confirmation.customer_approved_at:
            raise HTTPException(
                status_code=403,
                detail="Customer approval is required before placing the order."
            )

        cart = db.query(Cart).filter(
            Cart.user_id == user.id
        ).with_for_update().first()

        if not cart:
            raise HTTPException(
                status_code=400,
                detail="Your cart is empty"
            )

        current_snapshot, current_items = build_cart_snapshot(
            cart,
            user,
            db
        )

        if current_snapshot != confirmation.cart_snapshot:
            raise HTTPException(
                status_code=400,
                detail="Your cart has changed. Preview your order again."
            )

        restaurant = validate_restaurant(
            cart.restaurant_id,
            db
        )

        total_amount = current_snapshot["total_amount"]

        if total_amount != confirmation.total_amount:
            raise HTTPException(
                status_code=400,
                detail="Order amount has changed. Preview your order again."
            )

        if (
            total_amount > HIGH_VALUE_THRESHOLD
            and not confirmation.high_value_approved_at
        ):
            raise HTTPException(
                status_code=403,
                detail=(
                    "Additional customer approval is required "
                    "for orders above Rs. 2000."
                )
            )

        order = Order(
            user_id=user.id,
            restaurant_id=restaurant.id,
            status="placed",
            total_amount=total_amount,
            delivery_address=address
        )

        db.add(order)
        db.flush()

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

        confirmation.is_used = True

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

@router.get("/history")
def order_history(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    orders = (
        db.query(Order)
        .filter(Order.user_id == user.id)
        .order_by(Order.created_at.desc())
        .limit(100)
        .all()
    )
    return [
        {
            "order_id": order.id,
            "restaurant_id": order.restaurant_id,
            "status": order.status,
            "total_amount": order.total_amount,
            "created_at": order.created_at.isoformat() if order.created_at else None,
        }
        for order in orders
    ]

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
                "image_url": image_url_for_dish(
                    db.query(Dish.name).filter(Dish.id == item.dish_id).scalar(),
                    item.dish_id,
                ),
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "item_total": item.item_total
            }
            for item in order.items
        ]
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

    try:
        order = db.query(Order).filter(
            Order.id == order_id,
            Order.user_id == user.id
        ).with_for_update().first()

        if not order:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        allowed_cancel_statuses = [
            "placed",
            "confirmed",
            "preparing"
        ]

        if order.status == "cancelled":
            raise HTTPException(
                status_code=400,
                detail="Order is already cancelled"
            )

        if order.status not in allowed_cancel_statuses:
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

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not cancel order"
        )
