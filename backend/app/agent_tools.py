
from google.genai import types
GEMINI_TOOLS = [
types.FunctionDeclaration(
    name="search_restaurants",
    description=(
        "Search restaurants using an optional exact or partial "
        "restaurant name, city, cuisine, rating, availability "
        "and price filters. If the customer mentions a restaurant "
        "name, use restaurant_name instead of treating the name "
        "as a cuisine. For example, for 'Biryani Hub 70', pass "
        "restaurant_name='Biryani Hub 70'. "
        "Results include suitable dish counts based on the "
        "authenticated customer's dietary profile. After "
        "searching, call get_menu for up to 3 candidate "
        "restaurants before making dietary recommendations. "
        "Never claim a restaurant is Jain-friendly based only "
        "on its search result."
    ),
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "restaurant_name": types.Schema(type=types.Type.STRING),
            "city": types.Schema(type=types.Type.STRING),
            "cuisine": types.Schema(type=types.Type.STRING),
            "min_rating": types.Schema(type=types.Type.NUMBER),
            "is_open": types.Schema(type=types.Type.BOOLEAN),
            "price_band": types.Schema(type=types.Type.INTEGER),
        },
    ),
),

    types.FunctionDeclaration(
        name="get_menu",
        description=(
            "Retrieve the actual menu for a restaurant. Results "
            "include dish names, prices, allergens, veg_type and "
            "jain_friendly status. Verify actual dish-level data "
            "before making dietary recommendations. For Jain "
            "customers, recommend only dishes explicitly marked "
            "jain_friendly=true. Never invent menu information."
        ),
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "restaurant_id": types.Schema(type=types.Type.STRING),
            },
            required=["restaurant_id"],
        ),
    ),

    types.FunctionDeclaration(
        name="add_to_cart",
        description=(
            "Add a dish to the authenticated customer's cart. "
            "Only call when the customer explicitly requests "
            "adding a dish."
        ),
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "dish_id": types.Schema(type=types.Type.STRING),
                "quantity": types.Schema(type=types.Type.INTEGER),
            },
            required=["dish_id"],
        ),
    ),

    types.FunctionDeclaration(
        name="view_cart",
        description="View the authenticated customer's shopping cart.",
    ),

    types.FunctionDeclaration(
        name="preview_order",
        description=(
            "Preview the customer's existing cart and generate "
            "an order confirmation. Does not place an order."
        ),
    ),

    types.FunctionDeclaration(
        name="place_order",
        description=(
            "Place an order using a valid confirmation ID only "
            "after all required customer approvals."
        ),
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "confirmation_id": types.Schema(type=types.Type.STRING),
            },
            required=["confirmation_id"],
        ),
    ),

    types.FunctionDeclaration(
        name="track_order",
        description="Track an order belonging to the authenticated customer.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "order_id": types.Schema(type=types.Type.INTEGER),
            },
            required=["order_id"],
        ),
    ),

    types.FunctionDeclaration(
        name="cancel_order",
        description=(
            "Cancel an eligible order belonging to the "
            "authenticated customer when requested."
        ),
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "order_id": types.Schema(type=types.Type.INTEGER),
            },
            required=["order_id"],
        ),
    ),
]


GEMINI_TOOL_CONFIG = types.Tool(
    function_declarations=GEMINI_TOOLS
)
