import pytest_asyncio
from app.infrastructure.database.session import engine
from app.main import app
from httpx import ASGITransport, AsyncClient


@pytest_asyncio.fixture(autouse=True)
async def database_engine_lifecycle():
    yield
    await engine.dispose()


@pytest_asyncio.fixture
async def async_test_client(database_engine_lifecycle):
    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        yield client
