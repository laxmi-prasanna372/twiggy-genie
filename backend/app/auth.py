
import os
import re
import secrets
import hashlib

from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("JWT_SECRET_KEY")

if not SECRET_KEY:
    raise ValueError("JWT_SECRET_KEY is missing from .env")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

password_hash = PasswordHash.recommended()


# ==========================================
# PASSWORD VALIDATION
# ==========================================

def validate_password(password: str) -> None:
    if len(password) < 8:
        raise ValueError("Password must contain at least 8 characters")

    if len(password) > 64:
        raise ValueError("Password cannot exceed 64 characters")

    if re.search(r"\s", password):
        raise ValueError("Password must not contain spaces")

    if not re.search(r"[A-Z]", password):
        raise ValueError("Password must contain an uppercase letter")

    if not re.search(r"[a-z]", password):
        raise ValueError("Password must contain a lowercase letter")

    if not re.search(r"[0-9]", password):
        raise ValueError("Password must contain a number")

    if not re.search(r"[@#$%&*!]", password):
        raise ValueError(
            "Password must contain at least one special character: @ # $ % & * !"
        )


# ==========================================
# PASSWORD HASHING
# ==========================================

def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    return password_hash.verify(password, hashed_password)


# ==========================================
# SECURE EMAIL TOKENS
# ==========================================

def generate_secure_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


# ==========================================
# JWT AUTHENTICATION
# ==========================================

def create_access_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "exp": expire
    }

    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    return jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM]
    )

def generate_otp() -> str:
    """Generate a cryptographically secure 6-digit OTP."""
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_otp(otp: str) -> str:
    """Hash OTP using the application's secret key."""
    import hmac

    return hmac.new(
        SECRET_KEY.encode("utf-8"),
        otp.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()


def verify_otp(otp: str, hashed_otp: str) -> bool:
    """Safely compare an OTP with its stored hash."""
    import hmac

    return hmac.compare_digest(
        hash_otp(otp),
        hashed_otp
    )
