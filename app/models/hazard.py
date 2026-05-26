from datetime import datetime, timezone
from beanie import Document, Indexed
from pydantic import BaseModel, Field


class HazardItem(BaseModel):
    item_no: str = ""
    content: str = ""
    result: str = ""
    oss_key: str = ""


class ApprovalRef(BaseModel):
    check_approval_id: str = ""


class Hazard(Document):
    hazard_no: str = Indexed(unique=True)
    plate_no: str = ""
    check_type: str = ""
    openid: str = ""
    items: list[HazardItem] = []
    photos: list[str] = []
    remark: str = ""
    status: str = "发现"
    approval_refs: ApprovalRef = ApprovalRef()
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "hazards"
