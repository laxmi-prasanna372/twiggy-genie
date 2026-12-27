
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    field_validator,
    model_validator
)
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.user_models import User, PendingRegistration
from app.auth import (
    hash_password,
    verify_password,
    validate_password,
    create_access_token,
    decode_access_token,
    generate_otp,
    hash_otp,
    verify_otp
)
from app.email_service import send_otp_email


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)

security = HTTPBearer()

ALLOWED_DIETS = {"veg", "nonveg", "jain", "eggetarian"}

OTP_EXPIRY_MINUTES = 5
MAX_OTP_ATTEMPTS = 5


# ==========================================
# COMMON HELPERS
# ==========================================

def normalize_email(value):
    return str(value).strip().lower()


def validate_password_field(value):
    try:
        validate_password(value)
    except ValueError as exc:
        raise ValueError(str(exc))

    return value


def get_authenticated_user(
    credentials: HTTPAuthorizationCredentials,
    db: Session
):
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    user = db.query(User).filter(
        User.id == user_id,
        User.is_active.is_(True)
    ).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid or inactive user"
        )

    return user


def send_otp(recipient, purpose):
    otp = generate_otp()

    try:
        send_otp_email(recipient, otp, purpose)

    except RuntimeError:
        logger.exception("OTP email delivery failed")

        raise HTTPException(
            status_code=503,
            detail="Could not send OTP email. Please try again."
        )

    return otp


def check_otp_attempts(attempts):
    if attempts >= MAX_OTP_ATTEMPTS:
        raise HTTPException(
            status_code=429,
            detail="Too many incorrect OTP attempts. Request a new OTP."
        )


# ==========================================
# REQUEST MODELS
# ==========================================

class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str
    confirm_password: str
    city: str = Field(min_length=2, max_length=100)
    address: Optional[str] = Field(default=None, max_length=300)
    diet: str = "veg"
    allergens: list[str] = Field(default_factory=list, max_length=20)
    budget: int = Field(default=500, gt=0)

    @field_validator("password")
    @classmethod
    def check_password(cls, value):
        return validate_password_field(value)

    @model_validator(mode="after")
    def check_confirmation(self):
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")

        return self

    @field_validator("name", "city")
    @classmethod
    def clean_text(cls, value):
        value = value.strip()

        if len(value) < 2:
            raise ValueError("Must contain at least 2 characters")

        return value

    @field_validator("email")
    @classmethod
    def clean_email(cls, value):
        return normalize_email(value)

    @field_validator("address")
    @classmethod
    def clean_address(cls, value):
        return value.strip() or None if value else None

    @field_validator("diet")
    @classmethod
    def check_diet(cls, value):
        value = value.strip().lower()

        if value not in ALLOWED_DIETS:
            raise ValueError("Invalid diet preference")

        return value

    @field_validator("allergens")
    @classmethod
    def clean_allergens(cls, values):
        cleaned = []

        for item in values:
            item = item.strip().lower()

            if not item:
                raise ValueError("Allergen names cannot be empty")

            if item not in cleaned:
                cleaned.append(item)

        return cleaned


class VerifyRegistrationOTPRequest(BaseModel):
    email: EmailStr
    otp: str = Field(pattern=r"^[0-9]{6}$")

    @field_validator("email")
    @classmethod
    def clean_email(cls, value):
        return normalize_email(value)


class ResendRegistrationOTPRequest(BaseModel):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def clean_email(cls, value):
        return normalize_email(value)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def clean_email(cls, value):
        return normalize_email(value)


class EmailRequest(BaseModel):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def clean_email(cls, value):
        return normalize_email(value)


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    otp: str = Field(pattern=r"^[0-9]{6}$")
    password: str
    confirm_password: str

    @field_validator("email")
    @classmethod
    def clean_email(cls, value):
        return normalize_email(value)

    @field_validator("password")
    @classmethod
    def check_password(cls, value):
        return validate_password_field(value)

    @model_validator(mode="after")
    def check_confirmation(self):
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")

        return self


class ChangePasswordRequest(BaseModel):
    otp: str = Field(pattern=r"^[0-9]{6}$")
    password: str
    confirm_password: str

    @field_validator("password")
    @classmethod
    def check_password(cls, value):
        return validate_password_field(value)

    @model_validator(mode="after")
    def check_confirmation(self):
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")

        return self


class UpdateBudgetRequest(BaseModel):
    budget: int = Field(gt=0, le=100000)


class UpdateProfileRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    city: Optional[str] = Field(default=None, min_length=2, max_length=100)
    address: Optional[str] = Field(default=None, max_length=300)
    diet: Optional[str] = None
    allergens: Optional[list[str]] = Field(default=None, max_length=20)

    @field_validator("name", "city")
    @classmethod
    def clean_profile_text(cls, value):
        if value is None:
            return value

        value = value.strip()

        if len(value) < 2:
            raise ValueError("Must contain at least 2 characters")

        return value

    @field_validator("email")
    @classmethod
    def clean_profile_email(cls, value):
        return normalize_email(value) if value else value

    @field_validator("address")
    @classmethod
    def clean_profile_address(cls, value):
        return value.strip() or None if value else None

    @field_validator("diet")
    @classmethod
    def check_profile_diet(cls, value):
        if value is None:
            return value

        value = value.strip().lower()

        if value not in ALLOWED_DIETS:
            raise ValueError("Invalid food preference")

        return value

    @field_validator("allergens")
    @classmethod
    def clean_profile_allergens(cls, values):
        if values is None:
            return values

        cleaned = []

        for item in values:
            item = item.strip().lower()

            if not item:
                raise ValueError("Allergen names cannot be empty")

            if item not in cleaned:
                cleaned.append(item)

        return cleaned


# ==========================================
# REGISTER - SEND OTP
# ==========================================

@router.post("/register")
def register(
    request: RegisterRequest,
    db: Session = Depends(get_db)
):
    existing_user = db.query(User).filter(
        User.email == request.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    pending = db.query(PendingRegistration).filter(
        PendingRegistration.email == request.email
    ).first()

    otp = generate_otp()

    if pending:
        pending.name = request.name
        pending.password_hash = hash_password(request.password)
        pending.city = request.city
        pending.address = request.address
        pending.diet = request.diet
        pending.allergens = request.allergens
        pending.budget = request.budget
        pending.otp_hash = hash_otp(otp)

        pending.otp_expires_at = (
            datetime.now(timezone.utc)
            + timedelta(minutes=OTP_EXPIRY_MINUTES)
        )

        pending.otp_attempts = 0

    else:
        pending = PendingRegistration(
            name=request.name,
            email=request.email,
            password_hash=hash_password(request.password),
            city=request.city,
            address=request.address,
            diet=request.diet,
            allergens=request.allergens,
            budget=request.budget,
            otp_hash=hash_otp(otp),
            otp_expires_at=(
                datetime.now(timezone.utc)
                + timedelta(minutes=OTP_EXPIRY_MINUTES)
            ),
            otp_attempts=0
        )

        db.add(pending)

    try:
        db.commit()

    except SQLAlchemyError:
        db.rollback()

        logger.exception("Could not save pending registration")

        raise HTTPException(
            status_code=500,
            detail="Could not start registration"
        )

    try:
        send_otp_email(
            request.email,
            otp,
            "registration"
        )

    except RuntimeError:
        logger.exception("Registration OTP email failed")

        raise HTTPException(
            status_code=503,
            detail="Registration saved temporarily, but OTP email could not be sent. Please try again."
        )

    return {
        "message": "OTP sent to your email. Verify it to create your account.",
        "email": request.email
    }


# ==========================================
# RESEND REGISTRATION OTP
# ==========================================

@router.post("/resend-registration-otp")
def resend_registration_otp(
    request: ResendRegistrationOTPRequest,
    db: Session = Depends(get_db)
):
    existing_user = db.query(User).filter(
        User.email == request.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    pending = db.query(PendingRegistration).filter(
        PendingRegistration.email == request.email
    ).first()

    if not pending:
        raise HTTPException(
            status_code=404,
            detail="Registration not found. Please register again."
        )

    otp = generate_otp()

    pending.otp_hash = hash_otp(otp)

    pending.otp_expires_at = (
        datetime.now(timezone.utc)
        + timedelta(minutes=OTP_EXPIRY_MINUTES)
    )

    pending.otp_attempts = 0

    try:
        send_otp_email(
            pending.email,
            otp,
            "registration"
        )

        db.commit()

    except Exception:
        db.rollback()

        logger.exception("Registration OTP resend failed")

        raise HTTPException(
            status_code=503,
            detail="Could not resend registration OTP. Please try again."
        )

    return {
        "message": "A new registration OTP has been sent.",
        "email": pending.email
    }


# ==========================================
# VERIFY REGISTRATION OTP - CREATE ACCOUNT
# ==========================================

@router.post("/verify-registration-otp")
def verify_registration_otp(
    request: VerifyRegistrationOTPRequest,
    db: Session = Depends(get_db)
):
    pending = db.query(PendingRegistration).filter(
        PendingRegistration.email == request.email
    ).first()

    if not pending:
        raise HTTPException(
            status_code=400,
            detail="Registration not found. Please register again."
        )

    check_otp_attempts(pending.otp_attempts)

    if pending.otp_expires_at <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=400,
            detail="OTP expired. Please request a new OTP."
        )

    if not verify_otp(request.otp, pending.otp_hash):
        pending.otp_attempts += 1
        db.commit()

        raise HTTPException(
            status_code=400,
            detail="Incorrect OTP"
        )

    existing_user = db.query(User).filter(
        User.email == pending.email
    ).first()

    if existing_user:
        db.delete(pending)
        db.commit()

        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    user = User(
        name=pending.name,
        email=pending.email,
        password_hash=pending.password_hash,
        city=pending.city,
        address=pending.address,
        diet=pending.diet,
        allergens=pending.allergens,
        budget=pending.budget,
        is_email_verified=True
    )

    try:
        db.add(user)
        db.flush()

        db.delete(pending)
        db.commit()
        db.refresh(user)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    except SQLAlchemyError:
        db.rollback()

        logger.exception("Account creation failed")

        raise HTTPException(
            status_code=500,
            detail="Could not create account"
        )

    return {
        "message": "Account created successfully. Please log in.",
        "user_id": user.id
    }


# ==========================================
# LOGIN
# ==========================================

@router.post("/login")
def login(
    request: LoginRequest,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.email == request.email
    ).first()

    if not user or not verify_password(
        request.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="User account is inactive"
        )

    if (
        not user.is_email_verified
        and user.email_verification_token_hash is not None
    ):
        raise HTTPException(
            status_code=403,
            detail="Please complete email verification."
        )

    return {
        "message": "Login successful",
        "access_token": create_access_token(user.id),
        "token_type": "bearer"
    }


# ==========================================
# FORGOT PASSWORD - SEND OTP
# ALSO USED TO RESEND RESET OTP
# ==========================================

@router.post("/forgot-password")
def forgot_password(
    request: EmailRequest,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.email == request.email,
        User.is_active.is_(True)
    ).first()

    if user:
        otp = generate_otp()

        user.auth_otp_hash = hash_otp(otp)
        user.auth_otp_purpose = "password_reset"

        user.auth_otp_expires_at = (
            datetime.now(timezone.utc)
            + timedelta(minutes=OTP_EXPIRY_MINUTES)
        )

        user.auth_otp_attempts = 0

        try:
            db.commit()

        except SQLAlchemyError:
            db.rollback()

            logger.exception("Could not save password reset OTP")

            raise HTTPException(
                status_code=500,
                detail="Could not process password reset request"
            )

        try:
            send_otp_email(
                user.email,
                otp,
                "password_reset"
            )

        except RuntimeError:
            logger.exception("Password reset OTP email failed")

            raise HTTPException(
                status_code=503,
                detail="Could not send password reset OTP"
            )

    return {
        "message": "If an active account exists, a password reset OTP has been sent."
    }


# ==========================================
# RESET PASSWORD - VERIFY OTP
# ==========================================

@router.post("/reset-password")
def reset_password(
    request: ResetPasswordRequest,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.email == request.email,
        User.is_active.is_(True)
    ).first()

    if not user:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired OTP"
        )

    if user.auth_otp_purpose != "password_reset":
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired OTP"
        )

    check_otp_attempts(user.auth_otp_attempts)

    if (
        not user.auth_otp_expires_at
        or user.auth_otp_expires_at <= datetime.now(timezone.utc)
    ):
        raise HTTPException(
            status_code=400,
            detail="OTP expired. Request a new OTP."
        )

    if not verify_otp(request.otp, user.auth_otp_hash):
        user.auth_otp_attempts += 1
        db.commit()

        raise HTTPException(
            status_code=400,
            detail="Incorrect OTP"
        )

    user.password_hash = hash_password(request.password)

    user.auth_otp_hash = None
    user.auth_otp_purpose = None
    user.auth_otp_expires_at = None
    user.auth_otp_attempts = 0

    user.password_reset_token_hash = None
    user.password_reset_expires_at = None

    try:
        db.commit()

    except SQLAlchemyError:
        db.rollback()

        logger.exception("Password reset failed")

        raise HTTPException(
            status_code=500,
            detail="Could not reset password"
        )

    return {
        "message": "Password reset successful. Please log in again."
    }


# ==========================================
# CHANGE PASSWORD - REQUEST OTP
# ALSO USED TO RESEND CHANGE PASSWORD OTP
# ==========================================

@router.post("/request-password-change-otp")
def request_password_change_otp(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    user = get_authenticated_user(credentials, db)

    otp = generate_otp()

    user.auth_otp_hash = hash_otp(otp)
    user.auth_otp_purpose = "password_change"

    user.auth_otp_expires_at = (
        datetime.now(timezone.utc)
        + timedelta(minutes=OTP_EXPIRY_MINUTES)
    )

    user.auth_otp_attempts = 0

    try:
        db.commit()

    except SQLAlchemyError:
        db.rollback()

        logger.exception("Could not save password change OTP")

        raise HTTPException(
            status_code=500,
            detail="Could not process password change request"
        )

    try:
        send_otp_email(
            user.email,
            otp,
            "password_change"
        )

    except RuntimeError:
        logger.exception("Password change OTP email failed")

        raise HTTPException(
            status_code=503,
            detail="Could not send password change OTP"
        )

    return {
        "message": "Password change OTP sent to your registered email."
    }


# ==========================================
# CHANGE PASSWORD - VERIFY OTP
# ==========================================

@router.post("/change-password")
def change_password(
    request: ChangePasswordRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    user = get_authenticated_user(credentials, db)

    if user.auth_otp_purpose != "password_change":
        raise HTTPException(
            status_code=400,
            detail="Request a new password change OTP"
        )

    check_otp_attempts(user.auth_otp_attempts)

    if (
        not user.auth_otp_expires_at
        or user.auth_otp_expires_at <= datetime.now(timezone.utc)
    ):
        raise HTTPException(
            status_code=400,
            detail="OTP expired. Request a new OTP."
        )

    if not verify_otp(request.otp, user.auth_otp_hash):
        user.auth_otp_attempts += 1
        db.commit()

        raise HTTPException(
            status_code=400,
            detail="Incorrect OTP"
        )

    user.password_hash = hash_password(request.password)

    user.auth_otp_hash = None
    user.auth_otp_purpose = None
    user.auth_otp_expires_at = None
    user.auth_otp_attempts = 0

    try:
        db.commit()

    except SQLAlchemyError:
        db.rollback()

        logger.exception("Password change failed")

        raise HTTPException(
            status_code=500,
            detail="Could not change password"
        )

    return {
        "message": "Password changed successfully."
    }


# ==========================================
# CURRENT USER
# ==========================================

@router.get("/me")
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    user = get_authenticated_user(credentials, db)

    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "city": user.city,
        "address": user.address,
        "diet": user.diet,
        "allergens": user.allergens,
        "budget": user.budget
    }


# ==========================================
# UPDATE BUDGET
# ==========================================

@router.patch("/budget")
def update_customer_budget(
    request: UpdateBudgetRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    user = get_authenticated_user(credentials, db)

    try:
        user.budget = request.budget

        db.commit()
        db.refresh(user)

    except SQLAlchemyError:
        db.rollback()

        logger.exception("Budget update failed")

        raise HTTPException(
            status_code=500,
            detail="Could not update budget"
        )

    return {
        "message": "Budget updated successfully",
        "budget": user.budget
    }


# ==========================================
# UPDATE PROFILE
# ==========================================

@router.patch("/profile")
def update_customer_profile(
    request: UpdateProfileRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    user = get_authenticated_user(credentials, db)

    updates = request.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=400,
            detail="No profile changes provided"
        )

    for field in ("name", "email", "city", "diet", "allergens"):
        if field in updates and updates[field] is None:
            raise HTTPException(
                status_code=400,
                detail=f"{field} cannot be empty"
            )

    if "email" in updates and updates["email"] != user.email:
        existing = db.query(User).filter(
            User.email == updates["email"],
            User.id != user.id
        ).first()

        if existing:
            raise HTTPException(
                status_code=409,
                detail="This email is already registered"
            )

        raise HTTPException(
            status_code=400,
            detail="Email changes require a separate email verification process."
        )

    try:
        for field, value in updates.items():
            setattr(user, field, value)

        db.commit()
        db.refresh(user)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Profile update conflicts with existing information"
        )

    except SQLAlchemyError:
        db.rollback()

        logger.exception("Profile update failed")

        raise HTTPException(
            status_code=500,
            detail="Could not update profile"
        )

    return {
        "message": "Profile updated successfully",
        "profile": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "city": user.city,
            "address": user.address,
            "diet": user.diet,
            "allergens": user.allergens,
            "budget": user.budget
        }
    }
