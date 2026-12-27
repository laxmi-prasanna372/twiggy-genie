"""Streamlit Community Cloud interface using Twiggy's existing REST API."""
import os

import requests
import streamlit as st


st.set_page_config(page_title="Twiggy Genie", page_icon="🍽️", layout="wide")
API = st.secrets.get("API_BASE_URL", os.getenv("API_BASE_URL", "")).rstrip("/")
if not API:
    st.error("Set API_BASE_URL in Streamlit app secrets to the deployed Twiggy API URL.")
    st.stop()

if "token" not in st.session_state:
    st.session_state.token = ""
if "pending_email" not in st.session_state:
    st.session_state.pending_email = ""


def request(path, method="GET", **kwargs):
    headers = kwargs.pop("headers", {})
    if st.session_state.token:
        headers["Authorization"] = f"Bearer {st.session_state.token}"
    response = requests.request(method, API + path, headers=headers, timeout=25, **kwargs)
    try:
        data = response.json()
    except ValueError:
        data = {"detail": response.text or "Unexpected response"}
    if not response.ok:
        raise RuntimeError(data.get("detail", f"API returned {response.status_code}"))
    return data


def rows(data, key):
    value = data.get(key, []) if isinstance(data, dict) else data
    return value if isinstance(value, list) else []


st.markdown("<h1 style='color:#c83e20'>🌿 Twiggy Genie</h1><p>Good food. Smart choices. One assistant.</p>", unsafe_allow_html=True)
with st.sidebar:
    st.subheader("Your account")
    if st.session_state.token:
        try:
            profile = request("/api/auth/me")
            st.write(f"Signed in as **{profile.get('name', 'Twiggy customer')}**")
        except Exception as exc:
            st.warning(str(exc))
        if st.button("Log out", use_container_width=True):
            st.session_state.token = ""
            st.rerun()
    else:
        mode = st.radio("Account", ["Login", "Register"], horizontal=True)
        with st.form("account"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            name = st.text_input("Name") if mode == "Register" else ""
            city = st.text_input("City", value="Hyderabad") if mode == "Register" else ""
            address = st.text_input("Delivery address") if mode == "Register" else ""
            diet = st.selectbox("Diet", ["veg", "nonveg", "jain", "eggetarian"]) if mode == "Register" else ""
            submitted = st.form_submit_button(mode, use_container_width=True)
        if submitted:
            try:
                if mode == "Register":
                    result = request("/api/auth/register", "POST", json={"name": name, "email": email, "password": password, "city": city, "address": address, "diet": diet, "allergens": [], "budget": 500})
                    st.session_state.pending_email = email
                    st.info(result.get("message", "Registration started. Check email for the verification code."))
                else:
                    result = request("/api/auth/login", "POST", json={"email": email, "password": password})
                    st.session_state.token = result["access_token"]
                    st.rerun()
            except Exception as exc:
                st.error(str(exc))
        if st.session_state.pending_email:
            with st.form("verify-registration"):
                st.caption(f"Enter the code sent to {st.session_state.pending_email}")
                otp = st.text_input("Email verification code", max_chars=8)
                verify = st.form_submit_button("Verify email")
            if verify:
                try:
                    request("/api/auth/verify-registration-otp", "POST", json={"email": st.session_state.pending_email, "otp": otp})
                    st.session_state.pending_email = ""
                    st.success("Account verified. Log in to continue.")
                except Exception as exc:
                    st.error(str(exc))

    st.divider()
    st.caption("Browse · Cart · Orders · Twiggy AI")

tab_home, tab_explore, tab_cart, tab_orders, tab_ai = st.tabs(["Home", "Explore Food", "Cart", "Orders", "AI Assistant"])

with tab_home:
    st.subheader("Explore restaurants near you")
    city = st.text_input("Delivery city", value=st.session_state.get("city", "Hyderabad"), key="home_city")
    try:
        found = request("/api/search/restaurants", params={"city": city, "limit": 30})
        restaurants = rows(found, "restaurants")
        if not restaurants:
            st.info("No restaurants returned for this city yet.")
        cols = st.columns(3)
        for index, restaurant in enumerate(restaurants):
            item = restaurant.get("Restaurant", restaurant)
            with cols[index % 3]:
                st.markdown("#### " + str(item.get("name", "Restaurant")))
                st.caption(" · ".join(str(item.get(k)) for k in ("city", "cuisine") if item.get(k)))
                if item.get("rating") is not None:
                    st.write(f"⭐ {item['rating']}")
                if st.button("View menu", key=f"restaurant-{item.get('id', index)}"):
                    st.session_state.selected_restaurant = item.get("id")
                    st.rerun()
    except Exception as exc:
        st.error(f"Restaurant service unavailable: {exc}")

with tab_explore:
    st.subheader("Explore the menu")
    restaurant_id = st.session_state.get("selected_restaurant")
    if not restaurant_id:
        restaurant_id = st.text_input("Restaurant ID", help="Choose View menu on Home, or enter a restaurant ID.")
    query = st.text_input("Search dishes")
    if restaurant_id:
        try:
            menu = request(f"/api/restaurants/{restaurant_id}/menu", params={"search": query, "limit": 100})
            dishes = rows(menu, "menu") or rows(menu, "dishes") or rows(menu, "items")
            if not dishes:
                st.info("No menu items found.")
            cols = st.columns(4)
            for index, dish in enumerate(dishes):
                with cols[index % 4]:
                    image = dish.get("image_url")
                    if image:
                        st.image(image, use_container_width=True)
                    st.markdown(f"**{dish.get('name', 'Dish')}**")
                    st.caption(dish.get("description") or "Menu item")
                    st.write(f"₹{dish.get('price', '—')}")
                    if st.button("Add to cart", key=f"dish-{dish.get('id', index)}", disabled=not st.session_state.token):
                        try:
                            request("/api/cart/items", "POST", json={"dish_id": dish["id"], "quantity": 1})
                            st.success("Added")
                        except Exception as exc:
                            st.error(str(exc))
        except Exception as exc:
            st.error(f"Menu service unavailable: {exc}")

with tab_cart:
    st.subheader("Your cart")
    if not st.session_state.token:
        st.info("Log in to view your cart.")
    else:
        try:
            cart = request("/api/cart/")
            cart_items = rows(cart, "items")
            for item in cart_items:
                st.write(f"{item.get('dish_name', 'Dish')} × {item.get('quantity', 1)} — ₹{item.get('item_total', '—')}")
            st.markdown(f"**Subtotal: ₹{cart.get('subtotal', cart.get('total_amount', 0))}**")
            if st.button("Preview order", type="primary", disabled=not cart_items):
                st.session_state.preview = request("/api/orders/preview")
            preview = st.session_state.get("preview")
            if preview:
                st.json({k: preview.get(k) for k in ("restaurant", "items", "total_amount", "expires_at")})
                if st.button("Confirm and place order", disabled=not preview.get("confirmation_id")):
                    request("/api/orders/approve", "POST", json={"confirmation_id": preview["confirmation_id"]})
                    if preview.get("additional_approval_required"):
                        request("/api/orders/approve-high-value", "POST", json={"confirmation_id": preview["confirmation_id"]})
                    placed = request("/api/orders/place", "POST", json={"confirmation_id": preview["confirmation_id"]})
                    st.success(f"Order placed: #{placed.get('order_id')}")
                    st.session_state.preview = None
        except Exception as exc:
            st.error(str(exc))

with tab_orders:
    st.subheader("Order history and tracking")
    if st.session_state.token:
        if st.button("Load my order history"):
            try:
                st.session_state.order_history = request("/api/orders/history")
            except Exception as exc:
                st.error(str(exc))
        for order in st.session_state.get("order_history", []):
            st.write(f"Order #{order.get('order_id')} · {order.get('status')} · ₹{order.get('total_amount')}")
        order_id = st.number_input("Order ID", min_value=1, step=1)
        if st.button("Track order"):
            try:
                st.json(request(f"/api/orders/{int(order_id)}/track"))
            except Exception as exc:
                st.error(str(exc))
        if st.button("Cancel order"):
            try:
                st.json(request(f"/api/orders/{int(order_id)}/cancel", "PATCH"))
            except Exception as exc:
                st.error(str(exc))
    else:
        st.info("Log in to track or cancel orders.")

with tab_ai:
    st.subheader("Ask Twiggy")
    st.caption("The assistant uses the existing authenticated backend AI endpoint.")
    if not st.session_state.token:
        st.info("Log in to chat with Twiggy.")
    else:
        if "chat" not in st.session_state:
            st.session_state.chat = []
        for role, message in st.session_state.chat:
            with st.chat_message(role):
                st.write(message)
        if prompt := st.chat_input("What would you like to eat?"):
            st.session_state.chat.append(("user", prompt))
            try:
                answer = request("/api/chat/", "POST", json={"message": prompt}).get("response", "")
                st.session_state.chat.append(("assistant", answer))
            except Exception as exc:
                st.session_state.chat.append(("assistant", f"Twiggy is unavailable: {exc}"))
            st.rerun()
