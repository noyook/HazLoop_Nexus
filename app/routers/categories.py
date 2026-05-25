from fastapi import APIRouter, Depends
from app.database import get_db
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/api/categories", tags=["categories"])


@router.get("")
async def get_categories(user: dict = Depends(get_current_user)):
    db = await get_db()
    cursor = db.categories.find({}, {"_id": 0}).sort("order", 1)
    return {"categories": await cursor.to_list(length=100)}
