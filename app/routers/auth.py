from fastapi import APIRouter, HTTPException, status, Depends
from bson import ObjectId
from pydantic import BaseModel
from app.services.auth_service import authenticate_user, create_token, hash_password, get_current_user
from app.database import get_db

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str
    password: str
    display_name: str
    role: str = "driver"


@router.post("/login")
async def login(req: LoginRequest):
    user = await authenticate_user(req.username, req.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")
    token = create_token(str(user["_id"]), user["role"])
    return {
        "token": token,
        "user": {
            "id": str(user["_id"]),
            "username": user["username"],
            "display_name": user["display_name"],
            "role": user["role"],
        },
    }


@router.post("/register")
async def register(req: RegisterRequest):
    db = await get_db()
    if await db.users.find_one({"username": req.username}):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="用户名已存在")
    result = await db.users.insert_one({
        "username": req.username,
        "password_hash": hash_password(req.password),
        "display_name": req.display_name,
        "role": req.role,
    })
    return {"id": str(result.inserted_id), "message": "注册成功"}


@router.get("/me")
async def get_me(user: dict = Depends(get_current_user)):
    db = await get_db()
    doc = await db.users.find_one({"_id": ObjectId(user["id"])})
    return {
        "id": str(doc["_id"]), "username": doc["username"],
        "display_name": doc["display_name"], "role": doc["role"],
    }
