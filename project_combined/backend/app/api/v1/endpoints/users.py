from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ResponseEnvelope
from app.schemas.user import UserResponse, UserUpdate
from app.services.user_service import UserService
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/users", tags=["User Management"])


@router.get("/me", response_model=ResponseEnvelope[UserResponse])
async def get_my_profile(current_user: User = Depends(get_current_user)):
    return ResponseEnvelope(data=UserResponse.model_validate(current_user))


@router.patch("/me", response_model=ResponseEnvelope[UserResponse])
async def update_my_profile(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await UserService(db).update_profile(current_user.id, payload)
    return ResponseEnvelope(message="Profile updated.", data=UserResponse.model_validate(user))


@router.delete("/me", response_model=ResponseEnvelope[None])
async def deactivate_my_account(
    current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    await UserService(db).deactivate_self(current_user.id)
    return ResponseEnvelope(message="Account deactivated.")
