import pytest
from pytest_asyncio import fixture as async_fixture
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.database import _patch_append_metadata, _patch_beanie_field_resolution


@async_fixture(scope="function", autouse=True)
async def setup_beanie():
    _patch_beanie_field_resolution()
    from beanie import init_beanie
    from motor.motor_asyncio import AsyncIOMotorClient
    from app.config import settings

    client = AsyncIOMotorClient(settings.mongodb_uri)
    _patch_append_metadata(client)
    database = client["hazloop_test"]

    from app.models.external_user import ExternalUser
    from app.models.vehicle import Vehicle
    from app.models.inspection_item import InspectionItem

    await init_beanie(
        database=database,
        document_models=[ExternalUser, Vehicle, InspectionItem],
    )
    yield
    client.close()


@async_fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
