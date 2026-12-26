import asyncio
import os
import json
import httpx

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from app.database import SessionLocal
from app.order_models import Order

USER_ID = 12

def order_count():
    db = SessionLocal()
    try:
        return db.query(Order).filter(Order.user_id == USER_ID).count()
    finally:
        db.close()

async def main():
    token = os.getenv("TWIGGY_TEST_TOKEN")

    if not token:
        print("ERROR: TWIGGY_TEST_TOKEN is missing.")
        return

    before = order_count()
    headers = {"Authorization": f"Bearer {token}"}

    async with httpx.AsyncClient(headers=headers) as client:
        async with streamable_http_client(
            "http://127.0.0.1:8000/mcp",
            http_client=client
        ) as (read_stream, write_stream):

            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                print("MCP connected successfully.")

                print("\nGenerating fresh order preview...")
                result = await session.call_tool("preview_order", {})

                preview = {}
                for item in result.content:
                    if hasattr(item, "text"):
                        try:
                            preview = json.loads(item.text)
                        except json.JSONDecodeError:
                            pass

                confirmation_id = preview.get("confirmation_id")

                if not confirmation_id:
                    print("Preview failed:", preview)
                    return

                print("Preview total:", preview.get("total_amount"))

                print("\nAttempting placement WITHOUT customer approval...")
                result = await session.call_tool(
                    "place_order",
                    {"confirmation_id": confirmation_id}
                )

                response = {}
                for item in result.content:
                    if hasattr(item, "text"):
                        try:
                            response = json.loads(item.text)
                        except json.JSONDecodeError:
                            print(item.text)

                print("\nPlacement response:")
                print(json.dumps(response, indent=2))

                after = order_count()

                print("\n========== SECURITY RESULT ==========")

                if response.get("error") == "Customer approval is required before placing the order.":
                    print("PASS: Order blocked without customer approval.")
                else:
                    print("CHECK: Unexpected response. Review it above.")

                if before == after:
                    print("PASS: No order was created.")
                else:
                    print("WARNING: Order count changed. Investigate immediately.")

                print("\nOrders before:", before)
                print("Orders after:", after)

if __name__ == "__main__":
    asyncio.run(main())
