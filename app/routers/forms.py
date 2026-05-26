from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from app.dependencies import get_current_user
from app.models.external_user import ExternalUser
from app.models.hazard import Hazard, HazardItem, ApprovalRef
from app.services.wechat_work import wechat_work_client
from app.config import settings
import uuid

router = APIRouter()


class ItemResult(BaseModel):
    item_no: str = ""
    content: str = ""
    result: str = ""
    oss_key: str = ""


class VehicleCheckRequest(BaseModel):
    plate_no: str = ""
    check_type: str = ""
    items: list[ItemResult] = []
    photos: list[str] = []
    remark: str = ""


@router.post("/vehicle-check")
async def submit_vehicle_check(
    req: VehicleCheckRequest,
    user: ExternalUser = Depends(get_current_user),
):
    hazard_no = f"HZ-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"
    hazard_items = [
        HazardItem(
            item_no=i.item_no,
            content=i.content,
            result=i.result,
            oss_key=i.oss_key,
        )
        for i in req.items
    ]
    hazard = Hazard(
        hazard_no=hazard_no,
        plate_no=req.plate_no,
        check_type=req.check_type,
        openid=user.openid,
        items=hazard_items,
        photos=req.photos,
        remark=req.remark,
    )
    await hazard.insert()

    pass_count = sum(1 for i in req.items if i.result == "pass")
    fail_count = sum(1 for i in req.items if i.result == "fail")
    partial_count = sum(1 for i in req.items if i.result == "partial")
    summary_parts = [
        f"符合: {pass_count}",
        f"不符合: {fail_count}",
        f"部分符合: {partial_count}",
    ]
    try:
        sp_no = await wechat_work_client.create_approval(
            creator_userid="driver",
            template_id=settings.wechat_work_approval_template_id_check,
            content={
                "plate_no": req.plate_no,
                "check_type": req.check_type,
                "summary": "; ".join(summary_parts),
            },
        )
        hazard.approval_refs = ApprovalRef(check_approval_id=sp_no)
        hazard.status = "审批中"
        await hazard.save()
    except Exception:
        sp_no = ""

    return {
        "code": 0,
        "data": {
            "hazard_no": hazard_no,
            "approval_id": sp_no,
            "status": hazard.status,
        },
        "message": "",
    }


@router.get("/history")
async def get_history(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    user: ExternalUser = Depends(get_current_user),
):
    total = await Hazard.find({"openid": user.openid}).count()
    hazards = (
        await Hazard.find({"openid": user.openid})
        .sort([("created_at", -1)])
        .skip((page - 1) * size)
        .limit(size)
        .to_list()
    )
    result = [
        {
            "hazard_no": h.hazard_no,
            "plate_no": h.plate_no,
            "check_type": h.check_type,
            "status": h.status,
            "approval_id": h.approval_refs.check_approval_id,
            "created_at": h.created_at.isoformat(),
        }
        for h in hazards
    ]
    return {
        "code": 0,
        "data": {"list": result, "total": total},
        "message": "",
    }
