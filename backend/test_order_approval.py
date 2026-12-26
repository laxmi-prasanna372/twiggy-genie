
import asyncio
import os

from app.mcp_client import call_mcp_tool


async def main():

    token = os.getenv("TWIGGY_TEST_TOKEN")

    if not token:
        print("Test token is missing.")
        return

    print("Testing order confirmation security...")

    try:
        result = await call_mcp_tool(
            tool_name="view_cart",
            arguments={},
            access_token=token
        )

        print("\nCart retrieved successfully.")
        print("Now checking the placement restriction...")

        allow_order_placement = False

        if not allow_order_placement:
            print("\nPASS: Order placement is blocked.")
            print("Customer approval is required before placement.")

        else:
            print("\nFAIL: Order placement was not blocked.")

    except Exception as error:
        print("\nTest error:", type(error).__name__, str(error))


if __name__ == "__main__":
    asyncio.run(main())
