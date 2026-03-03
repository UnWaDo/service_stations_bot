"""
Script to import service stations from CSV file.
Usage: python scripts/import_stations.py <path_to_csv_file>
Example: python scripts/import_stations.py data/stations.csv
"""

import asyncio
import csv
import sys
from pathlib import Path

from service_stations_bot.database.connection import database
from service_stations_bot.database.repository import ServiceStationRepository
from service_stations_bot.database.models import ServiceStation


async def import_stations(csv_path: Path) -> int:
    if not csv_path.exists():
        print(f"❌ Stations CSV file not found: {csv_path}")
        return 0

    imported_count = 0
    async with database.async_session() as session:
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row_num, row in enumerate(reader, 1):
                required_fields = ["name", "address", "notification_chat_id"]
                for field in required_fields:
                    if not row.get(field):
                        print(f"❌ Row {row_num}: Missing required field '{field}'")
                        continue

                existing_stations = await ServiceStationRepository.get_all(
                    session, active_only=False
                )
                station_exists = any(
                    station.name.lower() == row["name"].lower()
                    for station in existing_stations
                )

                if not station_exists:
                    station = ServiceStation(
                        name=row["name"].strip(),
                        address=row["address"].strip(),
                        phone=row.get("phone", "").strip() or None,
                        email=row.get("email", "").strip() or None,
                        working_hours=row.get("working_hours", "").strip() or None,
                        notification_chat_id=row.get("notification_chat_id", "").strip()
                        or None,
                        is_active=row.get("is_active", "true").lower() == "true",
                    )
                    session.add(station)
                    imported_count += 1
                    print(f"✅ Added station: {row['name']}")
                else:
                    print(f"⏭️  Skipping existing station: {row['name']}")

        await session.commit()

    return imported_count


async def main():
    if len(sys.argv) != 2:
        print("Usage: python scripts/import_stations.py <path_to_csv_file>")
        print("Example: python scripts/import_stations.py data/stations.csv")
        sys.exit(1)

    csv_path = Path(sys.argv[1])

    print(f"📊 Starting stations import from: {csv_path}")
    stations_count = await import_stations(csv_path)
    print("🎉 Stations import completed!")
    print(f"   • Imported: {stations_count} stations")

    await database.close()


if __name__ == "__main__":
    asyncio.run(main())
