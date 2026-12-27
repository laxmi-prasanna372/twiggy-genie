
import os

from dotenv import load_dotenv
from httpx2 import AsyncClient

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

load_dotenv()

MCP_SERVER_URL = os.getenv(
    "MCP_SERVER_URL",
    "http://localhost:8000/mcp"
)

# Tools that the AI assistant is allowed to call.
# place_order is intentionally excluded.
ALLOWED_TOOLS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "track_order",
}


async def call_mcp_tool(
    tool_name: str,
    arguments: dict,
    access_token: str
):
    if tool_name not in ALLOWED_TOOLS:
        raise ValueError("Unknown or blocked MCP tool")

    if not access_token:
        raise ValueError("Customer authentication is required")

    headers = {
        "Authorization": f"Bearer {access_token}"
    }

    async with AsyncClient(
        headers=headers,
        timeout=30.0
    ) as http_client:

        async with streamable_http_client(
            MCP_SERVER_URL,
            http_client=http_client
        ) as (read_stream, write_stream):

            async with ClientSession(
                read_stream,
                write_stream
            ) as session:

                await session.initialize()

                result = await session.call_tool(
                    tool_name,
                    arguments=arguments
                )

                if result.is_error:
                    raise RuntimeError(
                        f"MCP tool failed: {tool_name}"
                    )

                return result
