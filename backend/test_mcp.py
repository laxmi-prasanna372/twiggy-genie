
import asyncio
import os
import httpx

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def print_result(result):
    for item in result.content:
        if hasattr(item, "text"):
            print(item.text)


async def main():

    token = os.getenv("TWIGGY_TEST_TOKEN")

    if not token:
        print("ERROR: TWIGGY_TEST_TOKEN is missing.")
        return

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with httpx.AsyncClient(headers=headers) as client:

        async with streamable_http_client(
            "http://127.0.0.1:8000/mcp",
            http_client=client
        ) as (read_stream, write_stream):

            async with ClientSession(
                read_stream,
                write_stream
            ) as session:

                await session.initialize()

                print("\nMCP connected successfully!")

                # TOOL 1: SEARCH RESTAURANTS
                print("\n========== SEARCH RESTAURANTS ==========")

                result = await session.call_tool(
                    "search_restaurants",
                    {
                        "city": "Hyderabad",
                        "is_open": True
                    }
                )
                await print_result(result)

                # TOOL 2: GET MENU
                print("\n========== GET MENU ==========")

                result = await session.call_tool(
                    "get_menu",
                    {
                        "restaurant_id": "R058"
                    }
                )
                await print_result(result)

                # TOOL 3: VIEW EXISTING CART
                print("\n========== VIEW EXISTING CART ==========")

                result = await session.call_tool(
                    "view_cart",
                    {}
                )
                await print_result(result)

                print("\nSAFE READ-ONLY MCP TEST COMPLETED.")
                print("No cart changes or orders were made.")


if __name__ == "__main__":
    asyncio.run(main())
