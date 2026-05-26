from beanie import Document
from pydantic import Field


class ExternalUser(Document):
    openid: str = Field(unique=True, index=True)
    name: str = ""
    phone: str = ""
    bound_plates: list[str] = []

    class Settings:
        name = "external_users"
