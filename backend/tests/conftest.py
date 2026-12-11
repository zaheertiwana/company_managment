"""Test fixtures. Requires a real PostgreSQL instance reachable via TEST_DATABASE_URL
(defaults to the local dev DB) — tables are created/dropped per test session."""

import os

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

os.environ.setdefault("JWT_SECRET", "test-secret")
os.environ.setdefault("JWT_REFRESH_SECRET", "test-refresh-secret")
# The existing suite exercises every feature, so it runs with the portal unlocked.
os.environ.setdefault("PORTAL_LOCKED", "false")
os.environ.setdefault(
    "DATABASE_URL",
    os.environ.get("TEST_DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/company_management_test"),
)

from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.utils.rate_limit import limiter  # noqa: E402

# Rate limiting is a production concern; the whole suite shares one in-memory limiter
# and one "client IP" via ASGITransport, so leaving it on would make tests fail based
# on run order rather than on the behavior being tested.
limiter.enabled = False

# NullPool: each test function runs in its own pytest-asyncio event loop, so pooled
# asyncpg connections (bound to the loop that opened them) must never be reused
# across tests — NullPool opens a fresh connection per checkout instead.
test_engine = create_async_engine(os.environ["DATABASE_URL"], poolclass=NullPool)
TestSessionLocal = async_sessionmaker(bind=test_engine, expire_on_commit=False)


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def db_session():
    async with TestSessionLocal() as session:
        yield session


@pytest_asyncio.fixture
async def client():
    async def _override_get_db():
        async with TestSessionLocal() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
def make_user_employee(db_session):
    """Factory: create a (User, Employee) pair with a given role in one call."""

    async def _make(
        email: str,
        role,
        *,
        password: str = "Secret123!",
        full_name: str = "Test User",
        is_super_admin: bool = False,
        **employee_kwargs,
    ):
        from app.auth.security import hash_password
        from app.models.employee import Employee
        from app.models.user import User

        user = User(email=email, password_hash=hash_password(password), role=role, is_super_admin=is_super_admin)
        db_session.add(user)
        await db_session.flush()

        employee = Employee(
            user_id=user.id,
            employee_code=employee_kwargs.pop("employee_code", email.split("@")[0]),
            full_name=full_name,
            **employee_kwargs,
        )
        db_session.add(employee)
        await db_session.commit()
        await db_session.refresh(employee)
        await db_session.refresh(user)
        return user, employee

    return _make


@pytest_asyncio.fixture
def login(client):
    """Factory: log in via the real HTTP endpoint and return the access token."""

    async def _login(email: str, password: str = "Secret123!") -> str:
        res = await client.post("/api/auth/login", json={"email": email, "password": password})
        assert res.status_code == 200, res.text
        return res.json()["access_token"]

    return _login


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}
