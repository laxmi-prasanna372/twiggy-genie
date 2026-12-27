"""Standalone Render entrypoint for the existing authenticated MCP server."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.mcp_server import mcp
from app.database import engine


@asynccontextmanager
async def lifespan(_app: FastAPI):
    async with mcp.session_manager.run():
        yield


app = FastAPI(title="Twiggy Genie MCP", lifespan=lifespan)


@app.get("/health")
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "healthy", "service": "mcp", "database": "connected"}
    except SQLAlchemyError as exc:
        raise RuntimeError("MCP database health check failed") from exc


# The official SDK's Streamable HTTP app exposes its protocol endpoint at /mcp.
app.mount("/", mcp.streamable_http_app(json_response=True))
