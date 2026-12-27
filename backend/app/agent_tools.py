
from google.genai import types

GEMINI_TOOLS = [
    types.FunctionDeclaration(
        name="search_restaurants",
        description=(
            "Search restaurants using optional restaurant name, "
            "city, cuisine, rating, availability and price filters. "
            "Use restaurant_name when the customer mentions a "
            "restaurant name. Results include suitable dish counts. "
            "After searching, call get_menu for up to 3 candidates. "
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
            "Retrieve the actual restaurant menu, including dish "
            "names, prices, allergens, veg_type and jain_friendly. "
            "For Jain customers, recommend only dishes explicitly "
            "marked jain_friendly=true."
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
            "Only call when the customer explicitly requests it."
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


]

GEMINI_TOOL_CONFIG = types.Tool(
    function_declarations=GEMINI_TOOLS
)
