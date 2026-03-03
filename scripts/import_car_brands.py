"""
Script to import car brands from CSV file.
Usage: python scripts/import_car_brands.py <path_to_csv_file>
Example: python scripts/import_car_brands.py data/car_brands.csv
"""

import asyncio
import csv
import sys
from pathlib import Path

from service_stations_bot.database.connection import database
from service_stations_bot.database.repository import CarBrandRepository
from service_stations_bot.database.models import CarBrand


async def import_car_brands(csv_path: Path) -> int:
    if not csv_path.exists():
        print(f"⚠️  Car brands CSV file not found: {csv_path} (optional)")
        return 0

    imported_count = 0
    async with database.async_session() as session:
        with open(csv_path, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                existing_brands = await CarBrandRepository.get_all(
                    session, active_only=False
                )
                brand_exists = any(
                    brand.brand_name.lower() == row["brand_name"].lower()
                    for brand in existing_brands
                )

                if not brand_exists:
                    brand = CarBrand(
                        brand_name=row["brand_name"].strip(), is_active=True
                    )
                    session.add(brand)
                    imported_count += 1
                    print(f"✅ Added car brand: {row['brand_name']}")
                else:
                    print(f"⏭️  Skipping existing car brand: {row['brand_name']}")

        await session.commit()

    return imported_count


async def main():
    if len(sys.argv) != 2:
        print("Usage: python scripts/import_car_brands.py <path_to_csv_file>")
        print("Example: python scripts/import_car_brands.py data/car_brands.csv")
        sys.exit(1)

    csv_path = Path(sys.argv[1])

    print(f"📊 Starting car brands import from: {csv_path}")
    brands_count = await import_car_brands(csv_path)
    print("🎉 Car brands import completed!")
    print(f"   • Imported: {brands_count} car brands")

    await database.close()


if __name__ == "__main__":
    asyncio.run(main())
