from beanie import Document
from pydantic import Field


class InspectionItem(Document):
    item_no: str = Field(unique=True, index=True)
    category: str = ""
    content: str = ""
    standard: str = ""
    check_type: str = "daily"

    class Settings:
        name = "inspection_items"
