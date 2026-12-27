
import asyncio
import json
import logging

from google.genai import types

from app.gemini_client import get_gemini_client
from app.agent_prompt import SYSTEM_PROMPT
from app.agent_tools import GEMINI_TOOL_CONFIG
from app.mcp_client import call_mcp_tool


logger = logging.getLogger(__name__)

MODEL_NAME = "gemini-3.5-flash-lite"

MAX_TOOL_OPERATIONS = 15
MAX_TOOL_ROUNDS = 8
MENU_VERIFY_LIMIT = 3

# Gemini is never allowed to place orders.
BLOCKED_TOOLS = {
    "place_order"
}

# Only read-only tools are cached.
CACHEABLE_TOOLS = {
    "search_restaurants",
    "get_menu",
    "view_cart"
}

# These tools can change customer cart state.
MUTATING_TOOLS = {
    "add_to_cart"
}


def extract_tool_result(result):
    """Convert MCP results into data Gemini can understand."""

    structured = getattr(result, "structured_content", None)

    if structured is not None:
        return structured

    output = []

    for item in result.content:
        if hasattr(item, "text"):
            try:
                output.append(json.loads(item.text))
            except (ValueError, TypeError):
                output.append(item.text)

    if len(output) == 1:
        return output[0]

    return output


async def chat_with_twiggy(
    message: str,
    access_token: str
):
    """
    Process customer messages using Gemini and MCP.

    Order placement is never allowed through this function.
    Customer approval and order placement use separate API endpoints.
    """

    if not isinstance(message, str) or not message.strip():
        raise ValueError("Customer message cannot be empty")

    if not access_token:
        raise ValueError("Customer authentication is required")

    # Start commerce/MCP services even when the owner has not configured Gemini.
    client = get_gemini_client()

    contents = [
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=message)]
        )
    ]

    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        tools=[GEMINI_TOOL_CONFIG],
        temperature=0.3
    )

    operation_count = 0
    tool_cache = {}

    for round_number in range(MAX_TOOL_ROUNDS):

        # Run synchronous Gemini generation outside the event loop.
        response = await asyncio.to_thread(
            client.models.generate_content,
            model=MODEL_NAME,
            contents=contents,
            config=config
        )

        if not response.candidates:
            return "Sorry, I couldn't generate a response. Please try again."

        model_content = response.candidates[0].content

        if model_content is None:
            return "Sorry, I couldn't generate a response. Please try again."

        contents.append(model_content)

        function_calls = [
            part.function_call
            for part in model_content.parts
            if part.function_call is not None
        ]

        if not function_calls:
            return response.text or "How else can I help you?"

        function_response_parts = []

        for function_call in function_calls:

            tool_name = function_call.name
            arguments = dict(function_call.args or {})

            cache_key = (
                tool_name,
                json.dumps(arguments, sort_keys=True, default=str)
            )

            try:

                # Never execute order placement from Gemini.
                if tool_name in BLOCKED_TOOLS:
                    tool_result = {
                        "status": "approval_required",
                        "message": (
                            "Order placement cannot be performed by the AI assistant. "
                            "The customer must use the explicit order approval flow."
                        )
                    }

                # Reuse read-only results.
                elif (
                    tool_name in CACHEABLE_TOOLS
                    and cache_key in tool_cache
                ):
                    tool_result = tool_cache[cache_key]

                elif operation_count >= MAX_TOOL_OPERATIONS:
                    tool_result = {
                        "status": "limit_reached",
                        "message": "The tool operation limit has been reached."
                    }

                else:

                    operation_count += 1

                    logger.info(
                        "Executing MCP tool: %s",
                        tool_name
                    )

                    result = await call_mcp_tool(
                        tool_name=tool_name,
                        arguments=arguments,
                        access_token=access_token
                    )

                    tool_result = extract_tool_result(result)

                    if tool_name in CACHEABLE_TOOLS:
                        tool_cache[cache_key] = tool_result

                    # Invalidate cached cart after cart mutation.
                    if tool_name in MUTATING_TOOLS:
                        tool_cache = {
                            key: value
                            for key, value in tool_cache.items()
                            if key[0] != "view_cart"
                        }

                    # Automatically verify restaurant menus.
                    if (
                        tool_name == "search_restaurants"
                        and isinstance(tool_result, dict)
                    ):

                        restaurants = tool_result.get("restaurants", [])

                        menu_verification = []

                        for restaurant in restaurants[:MENU_VERIFY_LIMIT]:

                            restaurant_id = restaurant.get("id")

                            if restaurant_id is None:
                                continue

                            menu_arguments = {
                                "restaurant_id": str(restaurant_id)
                            }

                            menu_cache_key = (
                                "get_menu",
                                json.dumps(
                                    menu_arguments,
                                    sort_keys=True,
                                    default=str
                                )
                            )

                            if menu_cache_key in tool_cache:

                                menu_result = tool_cache[menu_cache_key]

                            elif operation_count >= MAX_TOOL_OPERATIONS:

                                menu_result = {
                                    "status": "limit_reached",
                                    "message": "Menu verification limit reached."
                                }

                            else:

                                operation_count += 1

                                try:
                                    menu_response = await call_mcp_tool(
                                        tool_name="get_menu",
                                        arguments=menu_arguments,
                                        access_token=access_token
                                    )

                                    menu_result = extract_tool_result(
                                        menu_response
                                    )

                                    tool_cache[menu_cache_key] = menu_result

                                except Exception:
                                    logger.exception(
                                        "Restaurant menu verification failed."
                                    )

                                    menu_result = {
                                        "status": "error",
                                        "message": (
                                            "Could not verify this restaurant's menu."
                                        )
                                    }

                            menu_verification.append({
                                "restaurant_id": str(restaurant_id),
                                "restaurant_name": restaurant.get("name"),
                                "menu_verification": menu_result
                            })

                        tool_result = dict(tool_result)

                        tool_result["menu_verification"] = menu_verification

                        tool_cache[cache_key] = tool_result

            except Exception:
                logger.exception(
                    "MCP tool operation failed: %s",
                    tool_name
                )

                tool_result = {
                    "status": "error",
                    "message": f"The {tool_name} operation failed."
                }

            function_response_parts.append(
                types.Part.from_function_response(
                    name=tool_name,
                    response={"result": tool_result}
                )
            )

        contents.append(
            types.Content(
                role="user",
                parts=function_response_parts
            )
        )

    return (
        "I searched using the available tools, but could not complete "
        "the request within the tool-call limit. Please narrow your "
        "search, for example by specifying a cuisine."
    )
