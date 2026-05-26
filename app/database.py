from types import GenericAlias

from beanie import init_beanie
from beanie.odm.fields import BaseModel, ExpressionField
from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings

client: AsyncIOMotorClient | None = None


def _patch_append_metadata(client: AsyncIOMotorClient) -> None:
    delegate = getattr(client, "delegate", None)
    if delegate is not None and hasattr(delegate, "append_metadata"):
        client.append_metadata = delegate.append_metadata.__get__(
            client, AsyncIOMotorClient
        )


def _patch_beanie_field_resolution() -> None:
    from beanie.odm.fields import FieldResolution, Link, BackLink

    original = ExpressionField._resolve_field

    @staticmethod
    def patched_resolve(annotation):
        if isinstance(annotation, GenericAlias):
            origin = getattr(annotation, "__origin__", None)
            args = getattr(annotation, "__args__", None)
            if origin is not None and args:
                if origin is Link or origin is BackLink:
                    for arg in args:
                        if arg is type(None):
                            continue
                        inner = patched_resolve(arg)
                        if inner.model_class is not None:
                            return FieldResolution(
                                model_class=inner.model_class, is_link=True
                            )
                    return FieldResolution(is_link=True)
                for arg in args:
                    if arg is type(None):
                        continue
                    inner = patched_resolve(arg)
                    if inner.model_class is not None:
                        return inner
            return FieldResolution()
        return original(annotation)

    ExpressionField._resolve_field = patched_resolve


async def init_db():
    global client
    _patch_beanie_field_resolution()
    client = AsyncIOMotorClient(settings.mongodb_uri)
    _patch_append_metadata(client)
    database = client[settings.mongodb_db]
    from app.models.external_user import ExternalUser
    from app.models.vehicle import Vehicle
    from app.models.inspection_item import InspectionItem
    await init_beanie(
        database=database,
        document_models=[
            ExternalUser,
            Vehicle,
            InspectionItem,
        ],
    )


async def close_db():
    global client
    if client:
        client.close()
        client = None
