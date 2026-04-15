import hashlib
import secrets
from collections.abc import AsyncGenerator

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import async_session_maker
from app.models.business import Business


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


def hash_api_key(key: str) -> str:
    """Hash an API key with SHA-256."""
    return hashlib.sha256(key.encode()).hexdigest()


async def get_current_business(
    x_api_key: str = Header(..., description="Business API key"),
    db: AsyncSession = Depends(get_db),
) -> Business:
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key.",
        )

    # Try hash-based lookup first (Phase 5+)
    key_hash = hash_api_key(x_api_key)
    result = await db.execute(
        select(Business).where(
            Business.api_key_hash == key_hash,
            Business.is_active.is_(True),
        ),
    )
    business = result.scalar_one_or_none()
    if business:
        return business

    # Fallback: plaintext comparison for backwards compatibility
    result = await db.execute(
        select(Business).where(Business.is_active.is_(True)),
    )
    businesses = result.scalars().all()

    for business in businesses:
        if secrets.compare_digest(business.api_key, x_api_key):
            return business

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing API key.",
    )
