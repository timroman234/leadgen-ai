"""Seed a demo business into the database."""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.db.seed import seed_demo_business
from app.db.session import async_session_maker


async def main() -> None:
    async with async_session_maker() as session:
        business, api_key = await seed_demo_business(session)
        await session.commit()

        print(f"Demo business created: {business.name}")
        print(f"  Slug: {business.slug}")
        print(f"  ID: {business.id}")
        print(f"  API Key: {api_key}")
        print()
        print("Use this API key in the X-API-Key header for webhook requests.")


if __name__ == "__main__":
    asyncio.run(main())
