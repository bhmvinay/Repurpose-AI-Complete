import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException
from app.core.security import hash_password, verify_password
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import ChangePasswordRequest, UserUpdate
from app.core.exceptions import UnauthorizedException


class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = UserRepository(db)

    async def get_profile(self, user_id: uuid.UUID) -> User:
        user = await self.repo.get(user_id)
        if not user:
            raise NotFoundException("User not found.")
        return user

    async def update_profile(self, user_id: uuid.UUID, payload: UserUpdate) -> User:
        user = await self.repo.update(user_id, **payload.model_dump(exclude_unset=True))
        await self.db.commit()
        return user

    async def change_password(self, user_id: uuid.UUID, payload: ChangePasswordRequest) -> None:
        user = await self.get_profile(user_id)
        if not user.hashed_password or not verify_password(payload.current_password, user.hashed_password):
            raise UnauthorizedException("Current password is incorrect.")
        await self.repo.update(user_id, hashed_password=hash_password(payload.new_password))
        await self.db.commit()

    async def deactivate_self(self, user_id: uuid.UUID) -> None:
        await self.repo.update(user_id, is_active=False)
        await self.db.commit()
