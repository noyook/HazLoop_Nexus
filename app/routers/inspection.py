from fastapi import APIRouter, Query
from app.models.inspection_item import InspectionItem

router = APIRouter()


@router.get("/inspection-items")
async def get_inspection_items(check_type: str = Query("daily", description="检查类型")):
    try:
        items = await InspectionItem.find(
            {"check_type": check_type}
        ).to_list()
    except Exception:
        items = []
    result = [
        {
            "item_no": item.item_no,
            "category": item.category,
            "content": item.content,
            "standard": item.standard,
        }
        for item in items
    ]
    return {
        "code": 0,
        "data": result,
        "message": "",
    }
