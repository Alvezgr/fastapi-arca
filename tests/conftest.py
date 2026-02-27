import pytest
import os
from pathlib import Path
from httpx import AsyncClient, ASGITransport
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from fastapi_arca.main import app
from fastapi_arca.database import Base, get_db

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="session")
async def db_engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)

    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture(scope="function")
async def db_session(db_engine) -> AsyncGenerator[AsyncSession, None]:
    async_session = async_sessionmaker(db_engine, expire_on_commit=False)

    async with async_session() as session:
        yield session
        await session.rollback()


@pytest.fixture(scope="function")
async def client(db_session) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


# Test Data Fixtures
@pytest.fixture(scope="session")
def test_files_dir():
    return Path(__file__).parent


@pytest.fixture
def expired_crt(test_files_dir) -> bytes:
    path = test_files_dir / "test_expired.crt"
    if not path.exists():
        pytest.skip("test_expired.crt not found")
    with open(path, "rb") as f:
        return f.read()


@pytest.fixture
def expired_key(test_files_dir) -> bytes:
    path = test_files_dir / "test_expired.key"
    if not path.exists():
        pytest.skip("test_expired.key not found")
    with open(path, "rb") as f:
        return f.read()


@pytest.fixture
def signed_data(test_files_dir) -> bytes:
    path = test_files_dir / "signed_data.bin"
    if not path.exists():
        pytest.skip("signed_data.bin not found")
    with open(path, "rb") as f:
        return f.read()
