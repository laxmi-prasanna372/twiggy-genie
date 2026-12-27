
import os
import pytest

from app.mcp_client import call_mcp_tool


@pytest.mark.asyncio
async def test_read_only_mcp_tools():
    token = os.getenv("TWIGGY_TEST_TOKEN")

    if not token:
        pytest.skip("TWIGGY_TEST_TOKEN is not configured.")

    # Test 1: Search restaurants
    search_result = await call_mcp_tool(
        tool_name="search_restaurants",
        arguments={
            "city": "Hyderabad",
            "is_open": True
        },
        access_token=token
    )

    assert not search_result.is_error

    # Test 2: Get restaurant menu
    menu_result = await call_mcp_tool(
        tool_name="get_menu",
        arguments={
            "restaurant_id": "R058"
        },
        access_token=token
    )

    assert not menu_result.is_error

    # Test 3: View existing cart (read-only)
    cart_result = await call_mcp_tool(
        tool_name="view_cart",
        arguments={},
        access_token=token
    )

    assert not cart_result.is_error
