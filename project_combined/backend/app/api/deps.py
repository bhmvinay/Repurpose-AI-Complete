"""
Reusable FastAPI dependencies: DB session, current-user extraction from
JWT, and role-based access guards. Every protected endpoint depends on
`get_current_user` (or the stricter `require_role(...)`), never parses
the Authorization header itself.
"""
import uuid
from typing import Annotated

from fastapi import Depends, Header, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.core.security import TokenType, decode_token, verify_token_type
from app.db.session import get_db
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.common import PaginationParams

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    if credentials is None:
        from app.core.config import settings
        if settings.APP_ENV == "local":
            fallback_user = await UserRepository(db).get_by_email("admin@repurpose.ai")
            if fallback_user and fallback_user.is_active:
                request.state.user_id = str(fallback_user.id)
                return fallback_user
        raise UnauthorizedException("Missing bearer token.")

    try:
        payload = decode_token(credentials.credentials)
    except JWTError as exc:
        raise UnauthorizedException("Invalid or expired access token.") from exc

    if not verify_token_type(payload, TokenType.ACCESS):
        raise UnauthorizedException("Invalid token type.")

    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedException("Malformed token payload.")

    user = await UserRepository(db).get(uuid.UUID(user_id))
    if not user or not user.is_active:
        raise UnauthorizedException("User account is not active.")

    request.state.user_id = str(user.id)
    return user


def require_role(*allowed_roles: UserRole):
    async def _guard(current_user: Annotated[User, Depends(get_current_user)]) -> User:
        if current_user.role not in allowed_roles:
            raise ForbiddenException("You do not have permission to access this resource.")
        return current_user

    return _guard


require_admin = require_role(UserRole.ADMIN)
require_manager_or_admin = require_role(UserRole.ADMIN, UserRole.MANAGER)


def get_pagination(page: int = 1, page_size: int = 20) -> PaginationParams:
    return PaginationParams(page=page, page_size=page_size)


def get_client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


def get_user_agent(user_agent: Annotated[str | None, Header()] = None) -> str | None:
    return user_agent
