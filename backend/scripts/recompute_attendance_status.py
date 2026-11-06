"""Recompute attendance status + total_minutes from check-in/out for all rows.

Usage (from backend container / venv):
  python -m scripts.recompute_attendance_status
"""
import asyncio

from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.attendance import Attendance
from app.services.attendance_service import recompute_attendance_derived_fields


async def main() -> None:
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Attendance))
        rows = list(result.scalars().all())
        for row in rows:
            recompute_attendance_derived_fields(row)
        await db.commit()
        print(f"Recomputed status for {len(rows)} attendance row(s).")


if __name__ == "__main__":
    asyncio.run(main())
