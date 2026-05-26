from beanie import Document, Indexed
from pydantic import Field


class InspectionItem(Document):
    item_no: str = Indexed(unique=True)
    category: str = Field(default="")
    content: str = Field(default="")
    standard: str = Field(default="")
    check_type: str = Field(default="daily")

    class Settings:
        name = "inspection_items"
