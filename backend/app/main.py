
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import engine, Base
from app import models, user_models, cart_models, order_models

from app.order_routes import router as order_router
from app.restaurant_routes import router as restaurant_router
from app.menu_routes import router as menu_router
from app.search_routes import router as search_router
from app.auth_routes import router as auth_router
from app.cart_routes import router as cart_router
from app.eval_routes import router as eval_router

from app.mcp_server import mcp


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform",
    version="1.0.0",
    lifespan=lifespan
)


Base.metadata.create_all(bind=engine)


# Existing API routers
app.include_router(restaurant_router)
app.include_router(menu_router)
app.include_router(search_router)
app.include_router(auth_router)
app.include_router(cart_router)
app.include_router(order_router)
app.include_router(eval_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie!",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "database": "connected"
    }


# Mount MCP after all existing API routes
app.mount("/", mcp.streamable_http_app(json_response=True))
