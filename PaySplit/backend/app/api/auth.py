import hashlib
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from jose import JWTError, jwt
from pydantic import BaseModel, Field

from app.database import get_db, settings
from app.models import User, EmailVerificationToken
from app.schemas.auth import (
    UserRegister,
    UserLogin,
    UserResponse,
    TokenResponse,
)
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)
from app.services.email_service import send_verification_email
from app.services.verification_service import generate_verification_token


router = APIRouter(prefix="/auth", tags=["Authentication"])

bearer_scheme = HTTPBearer()


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=20)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    credentials_error = HTTPException(
        status_code=401,
        detail="Invalid or expired authentication token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
        user_id = int(payload.get("sub"))
    except (JWTError, ValueError, TypeError):
        raise credentials_error

    user = db.query(User).filter(User.id == user_id).first()

    if not user or not user.is_active:
        raise credentials_error

    return user


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    user_data: UserRegister,
    db: Session = Depends(get_db),
):
    email = user_data.email.lower()

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="An account with this email already exists",
        )

    new_user = User(
        first_name=user_data.first_name.strip(),
        last_name=user_data.last_name.strip(),
        email=email,
        hashed_password=hash_password(user_data.password),
    )

    db.add(new_user)
    db.flush()

    raw_token, token_hash, expires_at = generate_verification_token()

    verification_record = EmailVerificationToken(
        user_id=new_user.id,
        token_hash=token_hash,
        expires_at=expires_at,
    )

    db.add(verification_record)
    db.commit()
    db.refresh(new_user)

    try:
        await send_verification_email(
            recipient=new_user.email,
            token=raw_token,
        )
    except Exception:
        raise HTTPException(
            status_code=503,
            detail=(
                "Your account was created, but the verification email "
                "could not be sent. Please try again later."
            ),
        )

    return new_user


@router.post("/verify-email")
def verify_email(
    request: VerifyEmailRequest,
    db: Session = Depends(get_db),
):
    token_hash = hashlib.sha256(
        request.token.encode("utf-8")
    ).hexdigest()

    verification_record = db.query(
        EmailVerificationToken
    ).filter(
        EmailVerificationToken.token_hash == token_hash
    ).first()

    if not verification_record:
        raise HTTPException(
            status_code=400,
            detail="Invalid verification token",
        )

    if verification_record.used_at is not None:
        raise HTTPException(
            status_code=400,
            detail="This verification link has already been used",
        )

    if verification_record.expires_at <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=400,
            detail="This verification link has expired",
        )

    user = db.query(User).filter(
        User.id == verification_record.user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User account not found",
        )

    user.is_email_verified = True
    verification_record.used_at = datetime.now(timezone.utc)

    db.commit()

    return {
        "message": "Email address verified successfully",
        "is_email_verified": True,
    }


@router.post("/login", response_model=TokenResponse)
def login(
    credentials: UserLogin,
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(
        User.email == credentials.email.lower()
    ).first()

    if not user or not verify_password(
        credentials.password,
        user.hashed_password,
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="This account is inactive",
        )

    access_token = create_access_token(user.id)

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


@router.get("/me", response_model=UserResponse)
def read_current_user(
    current_user: User = Depends(get_current_user),
):
    return current_user


def get_verified_user(
    current_user: User = Depends(get_current_user),
):
    if not current_user.is_email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your email address before accessing this feature.",
        )

    return current_user


def get_admin_user(
    current_user: User = Depends(get_current_user),
):
    if not current_user.is_admin:
        raise HTTPException(
            status_code=403,
            detail="Administrator access required",
        )

    return current_user

def get_kyc_approved_user(
    current_user: User = Depends(get_verified_user),
):
    if current_user.kyc_status != "approved":
        raise HTTPException(
            status_code=403,
            detail="KYC approval is required to access financial features",
        )

    return current_user
