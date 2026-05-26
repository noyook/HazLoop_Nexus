from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services.wechat_mini import wechat_code2session
from app.models.external_user import ExternalUser
from app.models.vehicle import Vehicle
from app.utils.crypto import create_access_token

router = APIRouter()


class WechatLoginRequest(BaseModel):
    code: str


class WechatBindRequest(BaseModel):
    code: str
    phone: str
    plate_no: str


@router.post("/wechat-mini")
async def wechat_mini_login(req: WechatLoginRequest):
    session = await wechat_code2session(req.code)
    if "errcode" in session and session["errcode"] != 0:
        raise HTTPException(status_code=400, detail="微信登录失败")
    openid = session["openid"]
    user = await ExternalUser.find_one(ExternalUser.openid == openid)
    if user is None:
        user = ExternalUser(openid=openid)
        await user.insert()
    token = create_access_token({"sub": str(user.id)})
    return {
        "code": 0,
        "data": {
            "token": token,
            "user_type": "external",
            "name": user.name,
            "bound_plates": user.bound_plates,
        },
        "message": "",
    }


@router.post("/wechat-mini/bind")
async def wechat_mini_bind(req: WechatBindRequest):
    session = await wechat_code2session(req.code)
    if "errcode" in session and session["errcode"] != 0:
        raise HTTPException(status_code=400, detail="微信登录失败")
    openid = session["openid"]
    user = await ExternalUser.find_one(ExternalUser.openid == openid)
    if user is None:
        user = ExternalUser(openid=openid)
    user.phone = req.phone
    if req.plate_no not in user.bound_plates:
        user.bound_plates.append(req.plate_no)
    await user.save()
    vehicle = await Vehicle.find_one(Vehicle.plate_no == req.plate_no)
    if vehicle is None:
        vehicle = Vehicle(plate_no=req.plate_no, bound_users=[openid])
    else:
        if openid not in vehicle.bound_users:
            vehicle.bound_users.append(openid)
    await vehicle.save()
    token = create_access_token({"sub": str(user.id)})
    return {
        "code": 0,
        "data": {"token": token},
        "message": "",
    }
