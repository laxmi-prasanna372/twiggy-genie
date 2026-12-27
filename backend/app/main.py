
import logging
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.chat_routes import router as chat_router
from app.database import engine, Base

# Import models so SQLAlchemy registers all tables
from app import models, user_models, cart_models, order_models

# API routers
from app.order_routes import router as order_router
from app.restaurant_routes import router as restaurant_router
from app.menu_routes import router as menu_router
from app.search_routes import router as search_router
from app.auth_routes import router as auth_router
from app.cart_routes import router as cart_router
from app.eval_routes import router as eval_router

# MCP server
from app.mcp_server import mcp
from fastapi.middleware.cors import CORSMiddleware

logger = logging.getLogger(__name__)
APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
_cors_value = os.getenv("CORS_ORIGINS")
if APP_ENV == "production" and not _cors_value:
    raise RuntimeError("Set CORS_ORIGINS to the deployed frontend origin(s)")

CORS_ORIGINS = [
    origin.strip()
    for origin in (_cors_value or "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if origin.strip()
]
CORS_ORIGIN_REGEX = os.getenv("CORS_ORIGIN_REGEX") or None


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start MCP session manager
    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None if APP_ENV == "production" else "/docs",
    redoc_url=None if APP_ENV == "production" else "/redoc",
)

# Allow React frontend to communicate with FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_origin_regex=CORS_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Create tables automatically only in development. Production schemas must be
# provisioned deliberately before the service starts.
if APP_ENV != "production":
    Base.metadata.create_all(bind=engine)


# Register API routers
app.include_router(restaurant_router)
app.include_router(menu_router)
app.include_router(search_router)
app.include_router(auth_router)
app.include_router(cart_router)
app.include_router(order_router)
app.include_router(eval_router)
app.include_router(chat_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie!",
        "status": "running"
    }


@app.get("/health")
def health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected"
        }

    except SQLAlchemyError:
        logger.exception("Database health check failed")

        raise HTTPException(
            status_code=503,
            detail={
                "status": "unhealthy",
                "database": "disconnected"
            }
        )

# Mount MCP after API routes
app.mount("/", mcp.streamable_http_app(json_response=True))
