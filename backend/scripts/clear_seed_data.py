"""Removes development seed/demo data before going to production.

Seed rows are identifiable by convention: employee_code/slug prefixed 'seed-' and
descriptions prefixed 'seed:'. Deletes in FK-safe order inside one transaction.

SAFETY: does nothing unless run with --yes. Always back up the database first.

Run with: python -m scripts.clear_seed_data --yes
"""

import argparse
import asyncio

from sqlalchemy import delete, or_, select

from app.database import AsyncSessionLocal
from app.models.client import Client
from app.models.comment import Comment
from app.models.daily_work import DailyWorkUpdate
from app.models.document import Document
from app.models.employee import Employee
from app.models.project import Project, ProjectMember, ProjectService
from app.models.service import Service
from app.models.task import Task
from app.models.timeline import ProjectTimeline
from app.models.user import User


async def clear_seed_data(dry_run: bool = True) -> None:
    async with AsyncSessionLocal() as db:
        project_ids_result = await db.execute(select(Project.id).where(Project.slug.like("seed-%")))
        project_ids = list(project_ids_result.scalars().all())

        employee_ids_result = await db.execute(
            select(Employee.id).where(Employee.employee_code.like("seed-%"))
        )
        employee_ids = list(employee_ids_result.scalars().all())

        user_ids_result = await db.execute(
            select(Employee.user_id).where(Employee.id.in_(employee_ids))
        )
        user_ids = list(user_ids_result.scalars().all())

        service_ids_result = await db.execute(select(Service.id).where(Service.slug.like("seed-%")))
        service_ids = list(service_ids_result.scalars().all())

        client_ids_result = await db.execute(
            select(Client.id).where(Client.description.like("seed:%"))
        )
        client_ids = list(client_ids_result.scalars().all())

        counts = {
            "projects": len(project_ids),
            "employees": len(employee_ids),
            "users": len(user_ids),
            "services": len(service_ids),
            "clients": len(client_ids),
        }
        print("Seed data found:", counts)

        if dry_run:
            print("Dry run - nothing deleted. Re-run with --yes to actually delete.")
            return

        if project_ids:
            await db.execute(delete(ProjectTimeline).where(ProjectTimeline.project_id.in_(project_ids)))
            await db.execute(delete(ProjectMember).where(ProjectMember.project_id.in_(project_ids)))
            await db.execute(delete(ProjectService).where(ProjectService.project_id.in_(project_ids)))
            await db.execute(delete(DailyWorkUpdate).where(DailyWorkUpdate.project_id.in_(project_ids)))
            await db.execute(delete(Task).where(Task.project_id.in_(project_ids)))
            await db.execute(
                delete(Comment).where(
                    Comment.entity_type == "project", Comment.entity_id.in_(project_ids)
                )
            )
            await db.execute(
                delete(Document).where(
                    or_(
                        Document.entity_type == "project",
                        Document.entity_type == "task",
                        Document.entity_type == "daily_work_update",
                    ),
                    Document.entity_id.in_(project_ids),
                )
            )
            await db.execute(delete(Project).where(Project.id.in_(project_ids)))

        if service_ids:
            await db.execute(delete(ProjectService).where(ProjectService.service_id.in_(service_ids)))
            await db.execute(delete(Service).where(Service.id.in_(service_ids)))

        if client_ids:
            await db.execute(delete(Client).where(Client.id.in_(client_ids)))

        if employee_ids:
            await db.execute(delete(DailyWorkUpdate).where(DailyWorkUpdate.employee_id.in_(employee_ids)))
            await db.execute(delete(Employee).where(Employee.id.in_(employee_ids)))

        if user_ids:
            await db.execute(delete(User).where(User.id.in_(user_ids)))

        await db.commit()
        print("Seed data deleted.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--yes", action="store_true", help="Actually delete (default is dry-run)")
    args = parser.parse_args()
    asyncio.run(clear_seed_data(dry_run=not args.yes))
