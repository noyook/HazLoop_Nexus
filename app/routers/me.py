from fastapi import APIRouter, Depends

from app.dependencies import get_current_user
from app.models.external_user import ExternalUser
from app.models.vehicle import Vehicle

router = APIRouter()


@router.get("/me")
async def get_me(user: ExternalUser = Depends(get_current_user)):
    return {
        "code": 0,
        "data": {
            "name": user.name,
            "phone": user.phone,
            "bound_plates": user.bound_plates,
        },
        "message": "",
    }


@router.get("/vehicles/my")
async def get_my_vehicles(user: ExternalUser = Depends(get_current_user)):
    vehicles = await Vehicle.find({"plate_no": {"$in": user.bound_plates}}).to_list()
    result = [
        {"plate_no": v.plate_no, "type": v.type, "carrier_category": v.carrier_category}
        for v in vehicles
    ]
    return {
        "code": 0,
        "data": result,
        "message": "",
    }
