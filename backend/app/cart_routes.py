
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from app.database import get_db
from app.models import Restaurant, Dish
from app.user_models import User
from app.cart_models import Cart, CartItem
from app.auth import decode_access_token


router = APIRouter(
    prefix="/api/cart",
    tags=["Cart Management"]
)

security = HTTPBearer()


# ==========================================
# REQUEST SCHEMAS
# ==========================================

class AddToCartRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1)


class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(ge=1)


# ==========================================
# AUTHENTICATION
# ==========================================

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    try:
        token = credentials.credentials
        payload = decode_access_token(token)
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
# DIET AND ALLERGEN VALIDATION
# ==========================================

def validate_diet(user: User, dish: Dish):

    diet = (user.diet or "").strip().lower()
    veg_type = (dish.veg_type or "").strip().lower()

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

    if diet == "jain" and not dish.jain_friendly:
        raise HTTPException(
            status_code=400,
            detail="This dish is not Jain-friendly"
        )

    dish_allergens = {
        str(item).strip().lower()
        for item in (dish.allergens or [])
    }

    user_allergens = {
        str(item).strip().lower()
        for item in (user.allergens or [])
    }

    matched_allergens = dish_allergens.intersection(
        user_allergens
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
# HELPER: GET USER CART
# ==========================================

def get_user_cart(db: Session, user_id: int):

    return db.query(Cart).filter(
        Cart.user_id == user_id
    ).first()


# ==========================================
# HELPER: BUILD CART RESPONSE
# ==========================================

def build_cart_response(db: Session, cart: Cart):

    restaurant = None

    if cart.restaurant_id:
        restaurant = db.query(Restaurant).filter(
            Restaurant.id == cart.restaurant_id
        ).first()

    items = db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).all()

    cart_items = []
    subtotal = 0

    for item in items:

        dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        item_total = item.quantity * item.unit_price
        subtotal += item_total

        cart_items.append({
            "dish_id": item.dish_id,
            "dish_name": dish.name if dish else None,
            "quantity": item.quantity,
            "unit_price": item.unit_price,
            "item_total": item_total
        })

    return {
        "cart_id": cart.id,
        "restaurant": restaurant.name if restaurant else None,
        "items": cart_items,
        "total_items": len(cart_items),
        "subtotal": subtotal
    }


# ==========================================
# 1. ADD DISH TO CART
# ==========================================

@router.post("/items")
def add_to_cart(
    request: AddToCartRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    dish = db.query(Dish).filter(
        Dish.id == request.dish_id
    ).first()

    if not dish:
        raise HTTPException(
            status_code=404,
            detail="Dish not found"
        )

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == dish.restaurant_id
    ).first()

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    if not restaurant.is_open:
        raise HTTPException(
            status_code=400,
            detail="Restaurant is currently closed"
        )

    validate_diet(user, dish)

    cart = get_user_cart(db, user.id)

    if not cart:

        cart = Cart(
            user_id=user.id,
            restaurant_id=restaurant.id
        )

        db.add(cart)
        db.flush()

    elif cart.restaurant_id is None:

        # Empty cart: select the new restaurant
        cart.restaurant_id = restaurant.id

    elif cart.restaurant_id != restaurant.id:

        raise HTTPException(
            status_code=400,
            detail="Your cart already contains items from another restaurant. Clear your cart first."
        )

    cart_item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish.id
    ).first()

    if cart_item:

        cart_item.quantity += request.quantity

    else:

        cart_item = CartItem(
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=request.quantity,
            unit_price=dish.price
        )

        db.add(cart_item)

    try:
        db.commit()
        db.refresh(cart)
        db.refresh(cart_item)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to add dish to cart"
        )

    return {
        "message": "Dish added to cart successfully",
        "cart_id": cart.id,
        "restaurant": restaurant.name,
        "dish": dish.name,
        "quantity": cart_item.quantity,
        "unit_price": cart_item.unit_price,
        "item_total": cart_item.quantity * cart_item.unit_price
    }


# ==========================================
# 2. VIEW CART
# ==========================================

@router.get("/")
def view_cart(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    cart = get_user_cart(db, user.id)

    if not cart:
        return {
            "message": "Your cart is empty",
            "items": [],
            "total_items": 0,
            "subtotal": 0
        }

    return build_cart_response(db, cart)


# ==========================================
# 3. UPDATE CART ITEM QUANTITY
# ==========================================

@router.put("/items/{dish_id}")
def update_cart_item(
    dish_id: str,
    request: UpdateCartItemRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    cart = get_user_cart(db, user.id)

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="Cart not found"
        )

    cart_item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish_id
    ).first()

    if not cart_item:
        raise HTTPException(
            status_code=404,
            detail="Dish not found in cart"
        )

    cart_item.quantity = request.quantity

    try:
        db.commit()
        db.refresh(cart_item)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to update cart"
        )

    return {
        "message": "Cart quantity updated successfully",
        "dish_id": cart_item.dish_id,
        "quantity": cart_item.quantity,
        "unit_price": cart_item.unit_price,
        "item_total": cart_item.quantity * cart_item.unit_price
    }


# ==========================================
# 4. REMOVE DISH FROM CART
# ==========================================

@router.delete("/items/{dish_id}")
def remove_cart_item(
    dish_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    cart = get_user_cart(db, user.id)

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="Cart not found"
        )

    cart_item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish_id
    ).first()

    if not cart_item:
        raise HTTPException(
            status_code=404,
            detail="Dish not found in cart"
        )

    try:
        db.delete(cart_item)
        db.flush()

        remaining_items = db.query(CartItem).filter(
            CartItem.cart_id == cart.id
        ).count()

        if remaining_items == 0:
            cart.restaurant_id = None

        db.commit()

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to remove dish from cart"
        )

    return {
        "message": "Dish removed from cart successfully",
        "dish_id": dish_id,
        "remaining_items": remaining_items
    }
