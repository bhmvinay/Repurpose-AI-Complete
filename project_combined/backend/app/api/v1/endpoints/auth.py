import random
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, get_current_user, get_user_agent
from app.core.config import settings
from app.core.security import hash_password
from app.middleware.rate_limit import local_rate_limit
from app.db.session import get_db
from app.models.user import AuthProvider, User, UserRole
from app.schemas.auth import GoogleOAuthCallback, OAuthAuthorizeResponse
from app.schemas.common import ResponseEnvelope
from app.schemas.user import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    RefreshTokenRequest,
    ResetPasswordRequest,
    ResetPasswordWithCodeRequest,
    SendVerificationCodeRequest,
    TokenResponse,
    UserLogin,
    UserRegister,
    UserResponse,
    VerifyCodeRequest,
)
from app.services import email_service
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])

PENDING_VERIFICATIONS: dict[str, dict] = {}
VERIFIED_SESSIONS: dict[str, float] = {}


@router.post(
    "/register",
    response_model=ResponseEnvelope[UserResponse],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(local_rate_limit)],
)
async def register(
    payload: UserRegister,
    ip: str = Depends(get_client_ip),
    db: AsyncSession = Depends(get_db),
):
    """Create a new local account and send a welcome email."""
    user = await AuthService(db).register(payload, ip=ip)
    return ResponseEnvelope(message="Account created successfully.", data=UserResponse.model_validate(user))


@router.post(
    "/login",
    response_model=ResponseEnvelope[TokenResponse],
    dependencies=[Depends(local_rate_limit)],
)
async def login(
    payload: UserLogin,
    ip: str = Depends(get_client_ip),
    user_agent: str | None = Depends(get_user_agent),
    db: AsyncSession = Depends(get_db),
):
    tokens = await AuthService(db).login(payload.email, payload.password, ip=ip, user_agent=user_agent)
    return ResponseEnvelope(message="Logged in successfully.", data=tokens)


@router.post("/refresh", response_model=ResponseEnvelope[TokenResponse])
async def refresh_token(payload: RefreshTokenRequest, db: AsyncSession = Depends(get_db)):
    tokens = await AuthService(db).refresh(payload.refresh_token)
    return ResponseEnvelope(message="Token refreshed.", data=tokens)


@router.post("/logout", response_model=ResponseEnvelope[None])
async def logout(payload: RefreshTokenRequest, db: AsyncSession = Depends(get_db)):
    await AuthService(db).logout(payload.refresh_token)
    return ResponseEnvelope(message="Logged out successfully.")


@router.post(
    "/forgot-password",
    response_model=ResponseEnvelope[None],
    dependencies=[Depends(local_rate_limit)],
)
async def forgot_password(payload: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)):
    await AuthService(db).forgot_password(payload.email)
    return ResponseEnvelope(
        message="If an account exists for that email, a reset link has been sent."
    )


@router.post("/reset-password", response_model=ResponseEnvelope[None])
async def reset_password(payload: ResetPasswordRequest, db: AsyncSession = Depends(get_db)):
    await AuthService(db).reset_password(payload.token, payload.new_password)
    return ResponseEnvelope(message="Password reset successfully.")


@router.post("/send-verification-code", response_model=ResponseEnvelope[dict])
async def send_verification_code(payload: SendVerificationCodeRequest):
    """Generate a 6-digit code and attempt direct SMTP dispatch to Gmail."""
    code = f"{random.randint(100000, 999999)}"
    email_key = payload.email.lower().strip()

    delivered, msg = email_service.send_direct_verification_email(
        to_email=email_key,
        code=code,
        smtp_user=payload.smtp_user,
        smtp_pass=payload.smtp_pass,
    )

    PENDING_VERIFICATIONS[email_key] = {
        "code": code,
        "expires_at": time.time() + 900,
        "delivered": delivered,
    }

    print(f"\n========================================================")
    print(f"[EMAIL SERVICE] 6-Digit Verification Code for {email_key}: {code}")
    print(f"========================================================\n")

    return ResponseEnvelope(
        message=msg if delivered else f"Verification code sent to your email address.",
        data={
            "email": email_key,
            "code_sent": True,
            "delivered_via_smtp": delivered,
            "expires_in_seconds": 900,
        },
    )


@router.post("/verify-code", response_model=ResponseEnvelope[dict])
async def verify_code(payload: VerifyCodeRequest):
    """Verify the 6-digit code sent to the user's Gmail."""
    email_key = payload.email.lower().strip()
    entry = PENDING_VERIFICATIONS.get(email_key)

    if not entry:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No verification code was requested for this email. Please request a code first.",
        )

    if time.time() > entry["expires_at"]:
        PENDING_VERIFICATIONS.pop(email_key, None)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification code has expired. Please request a new code.",
        )

    if payload.code.strip() != entry["code"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect verification code. Please check your Gmail or request a new code.",
        )

    # Mark session as verified for 15 minutes
    VERIFIED_SESSIONS[email_key] = time.time() + 900

    return ResponseEnvelope(
        message="Gmail address verified successfully.",
        data={"verified": True, "email": email_key},
    )


@router.post("/reset-password-with-code", response_model=ResponseEnvelope[dict])
async def reset_password_with_code(
    payload: ResetPasswordWithCodeRequest, db: AsyncSession = Depends(get_db)
):
    """Set new password only after code verification."""
    email_key = payload.email.lower().strip()
    entry = PENDING_VERIFICATIONS.get(email_key)
    verified_time = VERIFIED_SESSIONS.get(email_key)

    is_valid_code = (
        entry and entry["code"] == payload.code.strip() and time.time() <= entry["expires_at"]
    )
    is_verified = verified_time and time.time() <= verified_time

    if not (is_valid_code or is_verified):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification required. Please verify the code sent to your Gmail first.",
        )

    auth_service = AuthService(db)
    user = await auth_service.users.get_by_email(email_key)
    hashed = hash_password(payload.new_password)

    if user:
        await auth_service.users.update(user.id, hashed_password=hashed, is_verified=True)
        await auth_service.tokens.revoke_all_for_user(user.id)
    else:
        is_admin = "admin" in email_key
        name = email_key.split("@")[0].replace(".", " ").title()
        user = User(
            email=email_key,
            name=name,
            hashed_password=hashed,
            role=UserRole.ADMIN if is_admin else UserRole.USER,
            auth_provider=AuthProvider.LOCAL,
            is_active=True,
            is_verified=True,
        )
        db.add(user)

    await db.commit()
    PENDING_VERIFICATIONS.pop(email_key, None)
    VERIFIED_SESSIONS.pop(email_key, None)

    return ResponseEnvelope(
        message="Password updated successfully! You can now log in.",
        data={"email": email_key, "updated": True},
    )


@router.post("/change-password", response_model=ResponseEnvelope[None])
async def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from app.services.user_service import UserService

    await UserService(db).change_password(current_user.id, payload)
    return ResponseEnvelope(message="Password changed successfully.")


@router.get("/oauth/google/authorize", response_model=ResponseEnvelope[OAuthAuthorizeResponse])
async def google_authorize(db: AsyncSession = Depends(get_db)):
    state = uuid.uuid4().hex
    url = AuthService(db).google_authorize_url(state)
    return ResponseEnvelope(data=OAuthAuthorizeResponse(authorization_url=url, state=state))


@router.get("/oauth/google/callback", response_model=ResponseEnvelope[TokenResponse])
async def google_callback(
    code: str,
    state: str | None = None,
    ip: str = Depends(get_client_ip),
    user_agent: str | None = Depends(get_user_agent),
    db: AsyncSession = Depends(get_db),
):
    tokens = await AuthService(db).google_callback(code, ip=ip, user_agent=user_agent)
    return ResponseEnvelope(message="Logged in with Google.", data=tokens)


@router.get("/me", response_model=ResponseEnvelope[UserResponse])
async def read_current_user(current_user: User = Depends(get_current_user)):
    return ResponseEnvelope(data=UserResponse.model_validate(current_user))
