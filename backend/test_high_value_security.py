
import asyncio
import os
import json
import httpx

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from app.database import SessionLocal
from app.order_models import Order

USER_ID = 12
API_URL = "http://127.0.0.1:8000"


def order_count():
    db = SessionLocal()
    try:
        return db.query(Order).filter(
            Order.user_id == USER_ID
        ).count()
    finally:
        db.close()


async def main():
    token = os.getenv("TWIGGY_TEST_TOKEN")

    if not token:
        print("ERROR: TWIGGY_TEST_TOKEN is missing.")
        return

    before = order_count()
    headers = {"Authorization": f"Bearer {token}"}

    async with httpx.AsyncClient(
        headers=headers,
        timeout=20
    ) as client:

        async with streamable_http_client(
            f"{API_URL}/mcp",
            http_client=client
        ) as (read_stream, write_stream):

            async with ClientSession(
                read_stream,
                write_stream
            ) as session:

                await session.initialize()
                print("MCP connected successfully.")

                print("\n========== GENERATE PREVIEW ==========")

                result = await session.call_tool(
                    "preview_order", {}
                )

                preview = {}

                for item in result.content:
                    if hasattr(item, "text"):
                        try:
                            preview = json.loads(item.text)
                        except json.JSONDecodeError:
                            print(item.text)

                confirmation_id = preview.get("confirmation_id")
                total = preview.get("total_amount", 0)

                if not confirmation_id:
                    print("ERROR: Preview failed:", preview)
                    return

                if total <= 2000:
                    print("ERROR: Test cart must exceed Rs. 2000.")
                    return

                print("Preview total:", total)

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
                    print("ERROR: Normal approval failed.")
                    return

                print("\n========== PLACE WITHOUT HIGH-VALUE APPROVAL ==========")

                result = await session.call_tool(
                    "place_order",
                    {"confirmation_id": confirmation_id}
                )

                placement_response = {}

                for item in result.content:
                    if hasattr(item, "text"):
                        try:
                            placement_response = json.loads(item.text)
                        except json.JSONDecodeError:
                            print(item.text)

                print(json.dumps(
                    placement_response,
                    indent=2
                ))

                after = order_count()

                print("\n========== SECURITY RESULT ==========")

                if (
                    placement_response.get("status")
                    == "additional_confirmation_required"
                ):
                    print("PASS: High-value approval is required.")
                else:
                    print("CHECK: Unexpected placement response.")

                if before == after:
                    print("PASS: No order was created.")
                else:
                    print("WARNING: Order count changed!")

                print("Orders before:", before)
                print("Orders after:", after)

                print("\nHigh-value approval was NOT submitted.")
                print("Order placement was NOT completed.")


if __name__ == "__main__":
    asyncio.run(main())
