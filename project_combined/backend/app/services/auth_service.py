"""
Authentication service: registration, login, token refresh, logout,
password reset, and Google OAuth exchange.
"""
import uuid
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import (
    AlreadyExistsException,
    BadRequestException,
    UnauthorizedException,
)
from app.core.security import (
    TokenType,
    create_access_token,
    create_refresh_token,
    create_special_token,
    decode_token,
    hash_password,
    verify_password,
    verify_token_type,
)
from app.models.user import AuthProvider, User
from app.repositories.token_repository import TokenRepository
from app.repositories.user_repository import UserRepository
from app.schemas.user import TokenResponse, UserRegister
from app.services import email_service
from app.services.activity_log_service import log_activity
from app.tasks.email_tasks import send_email_task


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.users = UserRepository(db)
        self.tokens = TokenRepository(db)

    async def register(self, payload: UserRegister, *, ip: str | None = None) -> User:
        existing = await self.users.get_by_email(payload.email)
        if existing:
            raise AlreadyExistsException("An account with this email already exists.")

        user = await self.users.create(
            name=payload.name,
            email=payload.email.lower(),
            hashed_password=hash_password(payload.password),
            auth_provider=AuthProvider.LOCAL,
        )
        await self.db.commit()

        send_email_task.delay(
            user.email, "Welcome to Repurpose AI", email_service.render_welcome_email(user.name)
        )
        await log_activity(
            self.db, user_id=user.id, action="auth.register",
            description=f"{user.email} created an account.", ip_address=ip,
        )
        return user

    async def authenticate(self, email: str, password: str) -> User:
        user = await self.users.get_by_email(email)
        if not user or not user.hashed_password or not verify_password(password, user.hashed_password):
            raise UnauthorizedException("Invalid email or password.")
        if not user.is_active:
            raise UnauthorizedException("This account has been deactivated.")
        return user

    async def issue_tokens(
        self, user: User, *, ip: str | None = None, user_agent: str | None = None
    ) -> TokenResponse:
        access_token = create_access_token(str(user.id), role=user.role.value)
        refresh_token = create_refresh_token(str(user.id))

        await self.tokens.create(
            user_id=user.id,
            token=refresh_token,
            expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
            user_agent=user_agent,
            ip_address=ip,
        )
        await self.users.touch_last_login(user)
        await self.db.commit()

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    async def login(self, email: str, password: str, *, ip: str | None, user_agent: str | None) -> TokenResponse:
        user = await self.authenticate(email, password)
        tokens = await self.issue_tokens(user, ip=ip, user_agent=user_agent)
        await log_activity(
            self.db, user_id=user.id, action="auth.login",
            description=f"{user.email} logged in.", ip_address=ip, user_agent=user_agent,
        )
        return tokens

    async def refresh(self, refresh_token: str) -> TokenResponse:
        try:
            payload = decode_token(refresh_token)
        except Exception as exc:
            raise UnauthorizedException("Invalid or expired refresh token.") from exc

        if not verify_token_type(payload, TokenType.REFRESH):
            raise UnauthorizedException("Invalid token type.")

        stored = await self.tokens.get_valid(refresh_token)
        if not stored:
            raise UnauthorizedException("Refresh token has been revoked.")

        user = await self.users.get(uuid.UUID(payload["sub"]))
        if not user or not user.is_active:
            raise UnauthorizedException("User account is no longer active.")

        # Rotate: revoke the old refresh token and issue a fresh pair.
        await self.tokens.revoke(refresh_token)
        return await self.issue_tokens(user)

    async def logout(self, refresh_token: str) -> None:
        await self.tokens.revoke(refresh_token)
        await self.db.commit()

    async def forgot_password(self, email: str) -> None:
        user = await self.users.get_by_email(email)
        if not user:
            # Don't leak account existence.
            return
        reset_token = create_special_token(str(user.id), TokenType.PASSWORD_RESET, timedelta(minutes=30))
        reset_link = f"{settings.GOOGLE_REDIRECT_URI.split('/api')[0]}/reset-password?token={reset_token}"
        send_email_task.delay(
            user.email, "Reset your Repurpose AI password",
            email_service.render_password_reset_email(reset_link),
        )

    async def reset_password(self, token: str, new_password: str) -> None:
        try:
            payload = decode_token(token)
        except Exception as exc:
            raise BadRequestException("Invalid or expired reset token.") from exc
        if not verify_token_type(payload, TokenType.PASSWORD_RESET):
            raise BadRequestException("Invalid token type.")

        user = await self.users.get(uuid.UUID(payload["sub"]))
        if not user:
            raise BadRequestException("User no longer exists.")

        await self.users.update(user.id, hashed_password=hash_password(new_password))
        await self.tokens.revoke_all_for_user(user.id)
        await self.db.commit()

    # --- Google OAuth ---------------------------------------------------

    def google_authorize_url(self, state: str) -> str:
        params = {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "access_type": "offline",
            "prompt": "consent",
        }
        query = "&".join(f"{k}={v}" for k, v in params.items())
        return f"https://accounts.google.com/o/oauth2/v2/auth?{query}"

    async def google_callback(self, code: str, *, ip: str | None, user_agent: str | None) -> TokenResponse:
        async with httpx.AsyncClient(timeout=10) as client:
            token_resp = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "code": code,
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "redirect_uri": settings.GOOGLE_REDIRECT_URI,
                    "grant_type": "authorization_code",
                },
            )
            if token_resp.status_code != 200:
                raise UnauthorizedException("Failed to exchange Google authorization code.")
            google_tokens = token_resp.json()

            userinfo_resp = await client.get(
                "https://www.googleapis.com/oauth2/v3/userinfo",
                headers={"Authorization": f"Bearer {google_tokens['access_token']}"},
            )
            if userinfo_resp.status_code != 200:
                raise UnauthorizedException("Failed to fetch Google profile.")
            profile = userinfo_resp.json()

        user = await self.users.get_by_email(profile["email"])
        if not user:
            user = await self.users.create(
                name=profile.get("name", profile["email"].split("@")[0]),
                email=profile["email"].lower(),
                auth_provider=AuthProvider.GOOGLE,
                oauth_id=profile.get("sub"),
                avatar_url=profile.get("picture"),
                is_verified=True,
            )
            await self.db.commit()

        tokens = await self.issue_tokens(user, ip=ip, user_agent=user_agent)
        await log_activity(
            self.db, user_id=user.id, action="auth.google_login",
            description=f"{user.email} logged in via Google OAuth.", ip_address=ip,
        )
        return tokens
