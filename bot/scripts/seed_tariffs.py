"""Seed initial tariff data"""

import asyncio

from bot.models import Tariff
from bot.utils.database import get_session


async def seed_tariffs() -> None:
    """
    Insert initial tariff records into the database.
    
    Tariffs:
    - 1 month: 1500 RUB
    - 6 months: 8000 RUB
    - 12 months: 10000 RUB
    """
    async with get_session() as session:
        # Check if tariffs already exist
        from sqlalchemy import select
        
        result = await session.execute(select(Tariff))
        existing_tariffs = result.scalars().all()
        
        if existing_tariffs:
            print(f"Tariffs already exist ({len(existing_tariffs)} found). Skipping seed.")
            return
        
        # Create tariffs
        tariffs = [
            Tariff(
                name="1 месяц – 1500 руб",
                duration_months=1,
                price_rub=1500,
                is_active=True
            ),
            Tariff(
                name="6 месяцев – 8000 руб",
                duration_months=6,
                price_rub=8000,
                is_active=True
            ),
            Tariff(
                name="12 месяцев – 10000 руб",
                duration_months=12,
                price_rub=10000,
                is_active=True
            ),
        ]
        
        session.add_all(tariffs)
        await session.commit()
        
        print(f"✅ Successfully seeded {len(tariffs)} tariffs")
        for tariff in tariffs:
            print(f"  - {tariff.name}")


if __name__ == "__main__":
    print("Seeding tariffs...")
    asyncio.run(seed_tariffs())
    print("Done!")

