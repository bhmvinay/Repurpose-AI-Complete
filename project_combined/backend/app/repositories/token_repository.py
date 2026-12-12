from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import RefreshToken
from app.repositories.base_repository import BaseRepository


class TokenRepository(BaseRepository[RefreshToken]):
    def __init__(self, db: AsyncSession):
        super().__init__(RefreshToken, db)

    async def get_valid(self, token: str) -> Optional[RefreshToken]:
        stmt = select(RefreshToken).where(
            RefreshToken.token == token, RefreshToken.revoked.is_(False)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def revoke(self, token: str) -> None:
        stmt = update(RefreshToken).where(RefreshToken.token == token).values(revoked=True)
        await self.db.execute(stmt)
        await self.db.flush()

    async def revoke_all_for_user(self, user_id) -> None:
        stmt = update(RefreshToken).where(RefreshToken.user_id == user_id).values(revoked=True)
        await self.db.execute(stmt)
        await self.db.flush()
