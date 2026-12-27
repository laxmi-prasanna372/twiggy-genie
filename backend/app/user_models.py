
from sqlalchemy import (
    Column,
    String,
    Integer,
    JSON,
    Boolean,
    DateTime,
    text
)
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
        autoincrement=True
    )

    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)

    city = Column(String, nullable=False)
    address = Column(String, nullable=True)

    diet = Column(String, nullable=False, default="veg")
    allergens = Column(JSON, default=list)

    budget = Column(Integer, default=500)
    is_active = Column(Boolean, default=True)

    # Email verification
    is_email_verified = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false")
    )

    email_verification_token_hash = Column(
        String(64),
        nullable=True
    )

    email_verification_expires_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    # Existing password reset fields
    password_reset_token_hash = Column(
        String(64),
        nullable=True
    )

    password_reset_expires_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    # Common OTP fields for password reset and password change
    auth_otp_hash = Column(String(64), nullable=True)
    auth_otp_purpose = Column(String(30), nullable=True)

    auth_otp_expires_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    auth_otp_attempts = Column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0")
    )


class PendingRegistration(Base):
    __tablename__ = "pending_registrations"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
        autoincrement=True
    )

    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)

    city = Column(String, nullable=False)
    address = Column(String, nullable=True)

    diet = Column(String, nullable=False, default="veg")
    allergens = Column(JSON, default=list)
    budget = Column(Integer, default=500)

    # Registration OTP
    otp_hash = Column(String(64), nullable=False)

    otp_expires_at = Column(
        DateTime(timezone=True),
        nullable=False
    )

    otp_attempts = Column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0")
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP")
    )
