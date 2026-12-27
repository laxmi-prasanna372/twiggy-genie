
import os
import pytest

from app.mcp_client import call_mcp_tool


@pytest.mark.asyncio
async def test_jain_dietary_menu():
    token = os.getenv("TWIGGY_TEST_TOKEN")

    if not token:
        pytest.skip("TWIGGY_TEST_TOKEN is not configured.")

    result = await call_mcp_tool(
        tool_name="get_menu",
        arguments={"restaurant_id": "R058"},
        access_token=token
    )

    assert not result.is_error, "MCP get_menu returned an error."
    assert result.structured_content is not None or result.content
