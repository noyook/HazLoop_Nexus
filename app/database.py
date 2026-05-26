from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings

client: AsyncIOMotorClient | None = None


async def init_db():
    global client
    client = AsyncIOMotorClient(settings.mongodb_uri)
    database = client[settings.mongodb_db]
    from app.models.external_user import ExternalUser
    from app.models.vehicle import Vehicle
    from app.models.inspection_item import InspectionItem
    from app.models.hazard import Hazard
    await init_beanie(
        database=database,
        document_models=[
            ExternalUser,
            Vehicle,
            InspectionItem,
            Hazard,
        ],
    )


async def close_db():
    global client
    if client:
        client.close()
        client = None
