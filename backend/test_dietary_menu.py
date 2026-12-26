
import asyncio
import os

from app.mcp_client import call_mcp_tool


async def main():

    token = os.getenv("TWIGGY_TEST_TOKEN")

    if not token:
        print("Jain token is missing.")
        return

    restaurant_id = "R058"

    print("Testing Jain dietary restrictions...")
    print("Restaurant:", restaurant_id)

    result = await call_mcp_tool(
        tool_name="get_menu",
        arguments={"restaurant_id": restaurant_id},
        access_token=token
    )

    print("\nStructured content:")
    print(result.structured_content)

    print("\nText content:")
    for item in result.content:
        if hasattr(item, "text"):
            print(item.text)

    print("\nIs error:", result.is_error)


if __name__ == "__main__":
    asyncio.run(main())
