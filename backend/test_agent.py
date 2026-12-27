
import os
import pytest

from app.ai_agent import chat_with_twiggy


@pytest.mark.asyncio
async def test_agent_finds_vegetarian_restaurants():
    token = os.getenv("TWIGGY_TEST_TOKEN")

    if not token:
        pytest.skip("TWIGGY_TEST_TOKEN is not configured.")

    response = await chat_with_twiggy(
        message="Find open vegetarian restaurants in Hyderabad.",
        access_token=token
    )

    assert isinstance(response, str)
    assert len(response.strip()) > 0
