"""Development seed data. SAFE TO DELETE — marked with the SEED_DEMO_DATA tag via the
`seed:` prefix on employee_code / slug fields so it can be identified and removed later.

Run with: python -m scripts.seed
"""

import asyncio
from datetime import date, datetime, timezone

from sqlalchemy import select

from app.auth.security import hash_password
from app.database import AsyncSessionLocal
from app.models.client import Client
from app.models.department import Department
from app.models.employee import Employee
from app.models.enums import (
    ClientStatus,
    Priority,
    ProjectStatus,
    ServiceCategory,
    TaskStatus,
    UserRole,
)
from app.models.project import Project, ProjectMember, ProjectService
from app.models.service import Service
from app.models.task import Task
from app.models.user import User


async def seed() -> None:
    async with AsyncSessionLocal() as db:
        existing = await db.execute(select(User).where(User.email == "admin@company-management.dev"))
        if existing.scalar_one_or_none():
            print("Seed data already present, skipping.")
            return

        admin_user = User(
            email="admin@company-management.dev",
            password_hash=hash_password("ChangeMe123!"),
            role=UserRole.ADMIN,
            is_super_admin=True,
        )
        db.add(admin_user)
        await db.flush()

        dept = Department(name="Engineering", description="seed: Product engineering team")
        db.add(dept)
        await db.flush()

        admin_employee = Employee(
            user_id=admin_user.id,
            employee_code="seed-EMP-000",
            full_name="System Admin",
            designation="Administrator",
            department_id=dept.id,
            joining_date=date(2024, 1, 1),
        )
        db.add(admin_employee)
        await db.flush()

        people = [
            ("sara@company-management.dev", "seed-EMP-001", "Sara Ahmed", "HR Manager", UserRole.HR),
            ("bilal@company-management.dev", "seed-EMP-002", "Bilal Chaudhry", "Project Manager", UserRole.MANAGER),
            ("ali@company-management.dev", "seed-EMP-003", "Ali Raza", "Backend Developer", UserRole.EMPLOYEE),
            ("ahmed@company-management.dev", "seed-EMP-004", "Ahmed Khan", "AI Developer", UserRole.EMPLOYEE),
            ("hamza@company-management.dev", "seed-EMP-005", "Hamza Iqbal", "UI/UX Designer", UserRole.EMPLOYEE),
            ("usman@company-management.dev", "seed-EMP-006", "Usman Tariq", "Intern", UserRole.INTERN),
        ]
        employees = {}
        for email, code, name, designation, role in people:
            user = User(email=email, password_hash=hash_password("ChangeMe123!"), role=role)
            db.add(user)
            await db.flush()
            # Bilal manages the engineering team directly; everyone else reports to him,
            # except Sara (HR) and Bilal himself, who report to the admin.
            manager_id = admin_employee.id if name in ("Sara Ahmed", "Bilal Chaudhry") else None
            emp = Employee(
                user_id=user.id,
                employee_code=code,
                full_name=name,
                designation=designation,
                department_id=dept.id,
                manager_id=manager_id,
                joining_date=date(2024, 6, 1),
            )
            db.add(emp)
            await db.flush()
            employees[name] = emp

        # Now that Bilal (manager) exists, point his reports at him.
        for name in ("Ali Raza", "Ahmed Khan", "Hamza Iqbal", "Usman Tariq"):
            employees[name].manager_id = employees["Bilal Chaudhry"].id
        await db.flush()

        services = {
            "AI Automation": Service(
                name="AI Automation", slug="seed-ai-automation", category=ServiceCategory.AI,
                description="Custom AI-driven automation for business workflows.", is_public=True,
            ),
            "Web Development": Service(
                name="Web Development", slug="seed-web-development", category=ServiceCategory.DEVELOPMENT,
                description="Full-stack web application development.", is_public=True,
            ),
            "UI/UX Design": Service(
                name="UI/UX Design", slug="seed-ui-ux-design", category=ServiceCategory.DESIGN,
                description="Product design and interface systems.", is_public=True,
            ),
        }
        for svc in services.values():
            db.add(svc)
        await db.flush()

        client = Client(
            name="BLT Restaurant", company="BLT Restaurant", industry="Hospitality",
            email="contact@bltrestaurant.dev", status=ClientStatus.ACTIVE,
            description="seed: Restaurant chain client.",
        )
        db.add(client)
        await db.flush()

        project = Project(
            name="BLT Automation", slug="seed-blt-automation", client_id=client.id,
            description="Instagram DM automation and AI assistant for BLT Restaurant.",
            start_date=date(2026, 8, 10), expected_end_date=date(2026, 9, 10),
            priority=Priority.HIGH, status=ProjectStatus.IN_PROGRESS,
            manager_id=employees["Bilal Chaudhry"].id, is_public=True,
        )
        db.add(project)
        await db.flush()

        now = datetime.now(timezone.utc)
        for name in ["Ali Raza", "Ahmed Khan", "Hamza Iqbal", "Usman Tariq"]:
            db.add(ProjectMember(project_id=project.id, employee_id=employees[name].id, joined_at=now))
        db.add(ProjectService(project_id=project.id, service_id=services["AI Automation"].id))
        db.add(ProjectService(project_id=project.id, service_id=services["Web Development"].id))

        db.add(Task(
            project_id=project.id, title="Instagram Webhook Integration",
            description="seed: Verify and handle incoming Instagram webhook events.",
            assigned_to=employees["Ali Raza"].id, created_by=employees["Bilal Chaudhry"].id,
            priority=Priority.HIGH, status=TaskStatus.COMPLETED,
            due_date=date(2026, 8, 25), completed_date=date(2026, 8, 22), actual_hours=12,
        ))
        db.add(Task(
            project_id=project.id, title="AI Response Logic",
            description="seed: Build the AI reply generation pipeline.",
            assigned_to=employees["Ahmed Khan"].id, created_by=employees["Bilal Chaudhry"].id,
            priority=Priority.HIGH, status=TaskStatus.IN_PROGRESS,
            due_date=date(2026, 9, 5),
        ))

        await db.commit()
        print("Seed data created.")
        print("Admin:   admin@company-management.dev / ChangeMe123!")
        print("HR:      sara@company-management.dev / ChangeMe123!")
        print("Manager: bilal@company-management.dev / ChangeMe123!")
        print("Employee/Intern accounts also use ChangeMe123! -- change all of these immediately.")


if __name__ == "__main__":
    asyncio.run(seed())
