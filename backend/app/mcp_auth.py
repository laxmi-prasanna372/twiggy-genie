
import time

from mcp.server.auth.provider import AccessToken
from mcp.server.auth.middleware.bearer_auth import TokenVerifier

from app.auth import decode_access_token
from app.database import SessionLocal
from app.user_models import User


class TwiggyTokenVerifier(TokenVerifier):
    """
    Validates Twiggy Genie JWT access tokens
    and verifies that the customer exists.
    """

    async def verify_token(self, token: str) -> AccessToken | None:

        try:
            # Verify JWT signature and expiration
            payload = decode_access_token(token)

            # Extract authenticated customer ID
            subject = payload.get("sub")

            if not subject:
                return None

            user_id = int(subject)

            # Check customer in PostgreSQL
            db = SessionLocal()

            try:
                user = db.query(User).filter(
                    User.id == user_id,
                    User.is_active == True
                ).first()

                if not user:
                    return None

            finally:
                db.close()

            # Extract expiration timestamp
            expires_at = payload.get("exp")

            if not expires_at or int(expires_at) <= int(time.time()):
                return None

            # Return verified identity to MCP
            return AccessToken(
                token=token,
                client_id="twiggy-genie",
                scopes=["food:order"],
                expires_at=int(expires_at),
                subject=str(user_id),
                claims=payload
            )

        except Exception:
            # Invalid, expired, or malformed token
            return None
