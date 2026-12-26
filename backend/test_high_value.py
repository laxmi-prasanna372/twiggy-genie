
import asyncio
import os
import json
import httpx

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


API_URL = "http://127.0.0.1:8000"
MCP_URL = f"{API_URL}/mcp"


async def main():
    token = os.getenv("TWIGGY_TEST_TOKEN")

    if not token:
        print("ERROR: TWIGGY_TEST_TOKEN is missing.")
        return

    headers = {"Authorization": f"Bearer {token}"}

    async with httpx.AsyncClient(
        headers=headers,
        timeout=20
    ) as client:

        async with streamable_http_client(
            MCP_URL,
            http_client=client
        ) as (read_stream, write_stream):

            async with ClientSession(
                read_stream,
                write_stream
            ) as session:

                await session.initialize()
                print("MCP connected successfully.")

                print("\n========== VIEW CART ==========")

                result = await session.call_tool("view_cart", {})

                cart = {}

                for item in result.content:
                    if hasattr(item, "text"):
                        print(item.text)
                        try:
                            cart = json.loads(item.text)
                        except json.JSONDecodeError:
                            pass

                if not cart.get("items"):
                    print("ERROR: Cart is empty.")
                    return

                total = cart.get("subtotal", 0)
                print("\nCart total:", total)

                if total <= 2000:
                    print("ERROR: Cart must exceed Rs. 2000.")
                    return

                print("\n========== GENERATE PREVIEW ==========")

                result = await session.call_tool(
                    "preview_order", {}
                )

                preview = {}

                for item in result.content:
                    if hasattr(item, "text"):
                        print(item.text)
                        try:
                            preview = json.loads(item.text)
                        except json.JSONDecodeError:
                            pass

                confirmation_id = preview.get("confirmation_id")

                if not confirmation_id:
                    print("ERROR: Preview confirmation not generated.")
                    return

                if preview.get("total_amount") != total:
                    print("ERROR: Preview amount does not match cart.")
                    return

                print("\nPreview generated successfully.")
                print("Amount:", preview["total_amount"])

                approval_body = {
                    "confirmation_id": confirmation_id
                }

                print("\n========== NORMAL APPROVAL ==========")

                response = await client.post(
                    f"{API_URL}/api/orders/approve",
                    json=approval_body
                )

                print("HTTP:", response.status_code)
                print("Response:", response.text)

                if response.status_code != 200:
                    print("Normal approval failed. Stopping.")
                    return

                print("\n========== HIGH-VALUE APPROVAL ==========")

                response = await client.post(
                    f"{API_URL}/api/orders/approve-high-value",
                    json=approval_body
                )

                print("HTTP:", response.status_code)
                print("Response:", response.text)

                if response.status_code != 200:
                    print("High-value approval failed.")
                    return

                print("\n========== TEST COMPLETE ==========")
                print("Normal approval: SUCCESS")
                print("High-value approval: SUCCESS")
                print("Order placement: NOT ATTEMPTED")
                print("Cart: NOT CLEARED BY THIS TEST")


if __name__ == "__main__":
    asyncio.run(main())
