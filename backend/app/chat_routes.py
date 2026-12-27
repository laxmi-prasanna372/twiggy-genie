
import asyncio
import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.user_models import User
from app.auth import decode_access_token
from app.ai_agent import chat_with_twiggy


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/chat",
    tags=["AI Chat"]
)

security = HTTPBearer()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    response: str


def get_authenticated_customer(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    try:
        token = credentials.credentials
        payload = decode_access_token(token)
        user_id = int(payload["sub"])

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired authentication token"
        )

    user = db.query(User).filter(
        User.id == user_id,
        User.is_active.is_(True)
    ).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Active customer account required"
        )

    return token


@router.post("/", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    access_token: str = Depends(get_authenticated_customer)
):
    message = request.message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    try:
        response = await asyncio.wait_for(
            chat_with_twiggy(
                message=message,
                access_token=access_token
            ),
            timeout=90
        )

        return ChatResponse(response=response)

    except asyncio.TimeoutError:
        raise HTTPException(
            status_code=504,
            detail="AI response timed out. Please try again."
        )

    except Exception:
        logger.exception("AI chat request failed")

        raise HTTPException(
            status_code=503,
            detail="AI assistant is temporarily unavailable."
        )
