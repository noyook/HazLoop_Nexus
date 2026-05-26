from beanie import Document
from pydantic import Field


class Vehicle(Document):
    plate_no: str = Field(unique=True, index=True)
    type: str = ""
    carrier_category: str = ""
    bound_users: list[str] = []

    class Settings:
        name = "vehicles"
