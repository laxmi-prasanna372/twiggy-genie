
from app.ai_agent import BLOCKED_TOOLS
from app.mcp_client import ALLOWED_TOOLS


def test_ai_agent_cannot_access_place_order():
    assert "place_order" in BLOCKED_TOOLS
    assert "place_order" not in ALLOWED_TOOLS


def test_ai_agent_cannot_access_cancel_order():
    assert "cancel_order" not in ALLOWED_TOOLS


def test_ai_agent_has_read_and_cart_tools():
    expected_tools = {
        "search_restaurants",
        "get_menu",
        "view_cart",
        "add_to_cart",
        "preview_order",
        "track_order",
    }

    assert expected_tools.issubset(ALLOWED_TOOLS)
