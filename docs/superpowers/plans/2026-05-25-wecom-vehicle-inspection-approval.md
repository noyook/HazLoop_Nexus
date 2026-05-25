# 车辆安全检查审批系统 — 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在企业微信自建应用中构建车辆安全检查审批系统

**Architecture:** FastAPI 后端 + 原生 HTML/JS 前端 + MongoDB。司机手机端逐项检查提交，安全管理员抢单审批，企微消息推送通知。

**Tech Stack:** Python 3.10, FastAPI, MongoDB (motor), JWT, 原生前端

---

### Task 1: 项目骨架和基础设施

**Files:**
- Create: `requirements.txt`
- Create: `app/__init__.py`
- Create: `app/main.py`
- Create: `app/config.py`
- Create: `app/database.py`

- [ ] **Step 1: 创建 requirements.txt**

```
fastapi==0.115.6
uvicorn[standard]==0.34.0
motor==3.7.0
pydantic==2.10.4
pydantic-settings==2.7.1
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.20
httpx==0.28.1
pytest==8.3.4
pytest-asyncio==0.25.0
```

- [ ] **Step 2: 创建 app/__init__.py**

```python
```

- [ ] **Step 3: 创建 app/config.py**

```python
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db: str = "hazloop_approval"
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440
    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 10
    wecom_corp_id: str = ""
    wecom_agent_id: str = ""
    wecom_agent_secret: str = ""
    base_url: str = "http://localhost:8000"

    class Config:
        env_file = ".env"


settings = Settings()
```

- [ ] **Step 4: 创建 app/database.py**

```python
from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings

client: AsyncIOMotorClient | None = None


async def get_db():
    if client is None:
        raise RuntimeError("Database not initialized")
    return client[settings.mongodb_db]


async def connect_db():
    global client
    client = AsyncIOMotorClient(settings.mongodb_uri)


async def close_db():
    global client
    if client:
        client.close()
        client = None
```

- [ ] **Step 5: 创建 app/main.py**

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.database import connect_db, close_db
from app.config import settings
import os


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    db = client[settings.mongodb_db]
    from app.services.seed_service import seed_categories
    await seed_categories(db)
    os.makedirs(settings.upload_dir, exist_ok=True)
    yield
    await close_db()


app = FastAPI(title="HazLoop Approval", lifespan=lifespan)

from app.routers import auth, categories, upload, reports
app.include_router(auth.router)
app.include_router(categories.router)
app.include_router(upload.router)
app.include_router(reports.router)

os.makedirs(settings.upload_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")
from app.database import client
```

- [ ] **Step 6: 安装依赖**

Run: `source .venv/bin/activate && pip install -r requirements.txt`

- [ ] **Step 7: 创建 .env**

```bash
cat > .env << 'EOF'
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB=hazloop_approval
JWT_SECRET=hazloop-dev-secret-key-2026
UPLOAD_DIR=./uploads
WECOM_CORP_ID=
WECOM_AGENT_ID=
WECOM_AGENT_SECRET=
BASE_URL=http://localhost:8000
EOF
```

- [ ] **Step 8: 创建目录结构**

Run: `mkdir -p app/models app/routers app/services app/static/css app/static/js app/static/driver app/static/admin tests scripts`

- [ ] **Step 9: 验证**

Run: `python -c "from app.main import app; print('OK')"` → `OK`

- [ ] **Step 10: 提交**

```bash
git add -A && git commit -m "feat: project skeleton with FastAPI + MongoDB"
```

---

### Task 2: 用户认证系统

**Files:**
- Create: `app/services/auth_service.py`
- Create: `app/routers/auth.py`
- Create: `tests/test_auth.py`
- Create: `scripts/seed_admin.py`

- [ ] **Step 1: 创建 auth_service.py**

```python
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import settings
from app.database import get_db

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_token(user_id: str, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {"sub": user_id, "role": role, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    payload = decode_token(credentials.credentials)
    return {"id": payload["sub"], "role": payload["role"]}


async def authenticate_user(username: str, password: str) -> dict | None:
    db = await get_db()
    user = await db.users.find_one({"username": username})
    if user and verify_password(password, user["password_hash"]):
        return user
    return None
```

- [ ] **Step 2: 创建 auth.py**

```python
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
```

- [ ] **Step 3: 测试**

```python
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.mark.asyncio
async def test_register_and_login():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post("/api/auth/register", json={
            "username": "testdriver", "password": "123456",
            "display_name": "测试司机", "role": "driver",
        })
        assert resp.status_code == 200
        resp = await ac.post("/api/auth/login", json={
            "username": "testdriver", "password": "123456",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "token" in data
        assert data["user"]["role"] == "driver"
```

- [ ] **Step 4: 运行测试**

Run: `source .venv/bin/activate && python -m pytest tests/test_auth.py -v` (需要 MongoDB 运行中)

Expected: PASSED

- [ ] **Step 5: 创建 seed_admin.py**

```python
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings
from app.services.auth_service import hash_password

async def seed():
    client = AsyncIOMotorClient(settings.mongodb_uri)
    db = client[settings.mongodb_db]
    if not await db.users.find_one({"username": "admin"}):
        await db.users.insert_one({
            "username": "admin", "password_hash": hash_password("admin123"),
            "display_name": "安全管理员", "role": "admin",
        })
        print("Admin user created: admin / admin123")
    client.close()

if __name__ == "__main__":
    asyncio.run(seed())
```

- [ ] **Step 6: 提交**

```bash
git add -A && git commit -m "feat: user auth system with JWT"
```

---

### Task 3: 检查类别 API

**Files:**
- Create: `app/services/seed_service.py`
- Create: `app/routers/categories.py`
- Create: `tests/test_categories.py`

- [ ] **Step 1: 创建 seed_service.py**（含 8 大类全部检查项，见设计文档）

```python
CATEGORIES = [
    {"name": "证件类", "order": 1, "items": [
        {"check_item": "行驶证", "order": 1}, {"check_item": "营运证", "order": 2},
        {"check_item": "保险", "order": 3}, {"check_item": "驾驶证", "order": 4},
        {"check_item": "从业资格证有效期", "order": 5}, {"check_item": "年检", "order": 6},
        {"check_item": "交强险", "order": 7}, {"check_item": "环保标志", "order": 8},
    ]},
    {"name": "车辆外观与安全设备", "order": 2, "items": [
        {"check_item": "车身损坏/变形/锈蚀", "order": 1}, {"check_item": "安全标识牌", "order": 2},
        {"check_item": "灭火器/灭火毯", "order": 3}, {"check_item": "静电接地线", "order": 4},
    ]},
    {"name": "发动机舱内部", "order": 3, "items": [
        {"check_item": "蓄电池", "order": 1}, {"check_item": "冷却液", "order": 2},
        {"check_item": "机油燃油", "order": 3}, {"check_item": "风扇皮带", "order": 4},
        {"check_item": "转向液", "order": 5}, {"check_item": "制动液", "order": 6},
    ]},
    {"name": "车辆外观检查", "order": 4, "items": [
        {"check_item": "风窗玻璃", "order": 1}, {"check_item": "后视镜", "order": 2},
        {"check_item": "轮胎胎压", "order": 3}, {"check_item": "刮水器", "order": 4},
        {"check_item": "灯光反射器", "order": 5}, {"check_item": "号牌", "order": 6},
        {"check_item": "危险标识牌", "order": 7}, {"check_item": "侧后防护", "order": 8},
        {"check_item": "反光标识", "order": 9}, {"check_item": "导静电拖线", "order": 10},
        {"check_item": "保险杠", "order": 11}, {"check_item": "火花熄灭器", "order": 12},
        {"check_item": "灭火器", "order": 13}, {"check_item": "危险警告标志牌", "order": 14},
    ]},
    {"name": "发动机启动后", "order": 5, "items": [
        {"check_item": "运转平稳无异响", "order": 1}, {"check_item": "仪表报警装置", "order": 2},
        {"check_item": "洗涤器刮水器", "order": 3}, {"check_item": "气压制动气压", "order": 4},
    ]},
    {"name": "驾驶室内部", "order": 6, "items": [
        {"check_item": "安全带", "order": 1}, {"check_item": "内后视镜", "order": 2},
        {"check_item": "转向盘自由行程（≤15°）", "order": 3}, {"check_item": "踏板自由行程", "order": 4},
        {"check_item": "变速器", "order": 5}, {"check_item": "驻车制动", "order": 6},
        {"check_item": "卫星定位终端", "order": 7}, {"check_item": "防护用品", "order": 8},
    ]},
    {"name": "罐体与厢体检查", "order": 7, "items": [
        {"check_item": "罐体涂层/标志", "order": 1}, {"check_item": "紧急切断阀（闭止状态）", "order": 2},
        {"check_item": "安全附件", "order": 3}, {"check_item": "装卸附件", "order": 4},
        {"check_item": "紧固件", "order": 5}, {"check_item": "检验证书有效期", "order": 6},
    ]},
    {"name": "货物装载与固定", "order": 8, "items": [
        {"check_item": "货物装载固定情况，防移动/泄漏", "order": 1},
    ]},
]


async def seed_categories(db):
    if await db.categories.count_documents({}) == 0:
        await db.categories.insert_many(CATEGORIES)
        print(f"Seeded {len(CATEGORIES)} categories")
```

- [ ] **Step 2: 创建 categories.py**

```python
from fastapi import APIRouter, Depends
from app.database import get_db
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/api/categories", tags=["categories"])


@router.get("")
async def get_categories(user: dict = Depends(get_current_user)):
    db = await get_db()
    cursor = db.categories.find({}, {"_id": 0}).sort("order", 1)
    return {"categories": await cursor.to_list(length=100)}
```

- [ ] **Step 3: 测试**

```python
@pytest.mark.asyncio
async def test_get_categories():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        login = await ac.post("/api/auth/login", json={"username": "testdriver", "password": "123456"})
        token = login.json()["token"]
        resp = await ac.get("/api/categories", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200
        assert len(resp.json()["categories"]) == 8
```

- [ ] **Step 4: 提交**

```bash
git add -A && git commit -m "feat: inspection categories API"
```

---

### Task 4: 图片上传服务

**Files:**
- Create: `app/services/upload_service.py`
- Create: `app/routers/upload.py`

- [ ] **Step 1: 创建 upload_service.py**

```python
import os, uuid
from fastapi import UploadFile, HTTPException, status
from app.config import settings

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}


async def save_upload(file: UploadFile) -> str:
    ext = os.path.splitext(file.filename or ".jpg")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="不支持的文件格式")
    os.makedirs(settings.upload_dir, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{ext}"
    content = await file.read()
    if len(content) > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(status_code=400, detail="文件过大")
    with open(os.path.join(settings.upload_dir, filename), "wb") as f:
        f.write(content)
    return filename
```

- [ ] **Step 2: 创建 upload.py**

```python
from fastapi import APIRouter, UploadFile, File, Depends
from app.services.auth_service import get_current_user
from app.services.upload_service import save_upload

router = APIRouter(prefix="/api/upload", tags=["upload"])


@router.post("")
async def upload_image(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    filename = await save_upload(file)
    return {"filename": filename, "url": f"/uploads/{filename}"}
```

- [ ] **Step 3: 提交**

```bash
git add -A && git commit -m "feat: image upload service"
```

---

### Task 5: 检查报告 CRUD

**Files:**
- Create: `app/services/report_service.py`
- Create: `app/routers/reports.py`
- Create: `tests/test_reports.py`

- [ ] **Step 1: 创建 report_service.py**

```python
from datetime import datetime, timezone
from bson import ObjectId
from app.database import get_db


async def create_report(driver_id: str, driver_name: str, license_plate: str, items: list) -> dict:
    db = await get_db()
    report = {
        "license_plate": license_plate, "driver_id": driver_id, "driver_name": driver_name,
        "status": "pending", "items": items,
        "admin_id": None, "admin_name": None, "note": None,
        "created_at": datetime.now(timezone.utc), "updated_at": datetime.now(timezone.utc),
    }
    result = await db.reports.insert_one(report)
    report["_id"] = str(result.inserted_id)
    return report


async def get_reports(user_id: str, role: str, page: int = 1, page_size: int = 20) -> dict:
    db = await get_db()
    query = {} if role != "driver" else {"driver_id": user_id}
    if role == "admin":
        query["status"] = {"$in": ["pending", "processing"]}
    cursor = db.reports.find(query).sort("created_at", -1).skip((page - 1) * page_size).limit(page_size)
    items = await cursor.to_list(length=page_size)
    total = await db.reports.count_documents(query)
    return {"items": [_serialize(r) for r in items], "total": total, "page": page, "page_size": page_size}


async def get_report_by_id(report_id: str) -> dict | None:
    from bson import ObjectId
    db = await get_db()
    r = await db.reports.find_one({"_id": ObjectId(report_id)})
    return _serialize(r) if r else None


def _serialize(r: dict) -> dict:
    r["_id"] = str(r["_id"])
    if "created_at" in r and r["created_at"]: r["created_at"] = r["created_at"].isoformat()
    if "updated_at" in r and r["updated_at"]: r["updated_at"] = r["updated_at"].isoformat()
    if "driver_id" in r: r["driver_id"] = str(r["driver_id"])
    if "admin_id" in r and r["admin_id"]: r["admin_id"] = str(r["admin_id"])
    return r
```

- [ ] **Step 2: 创建 reports.py**

```python
from fastapi import APIRouter, Depends, Query, HTTPException
from bson import ObjectId
from pydantic import BaseModel
from app.services.auth_service import get_current_user
from app.services.report_service import create_report, get_reports, get_report_by_id
from app.database import get_db

router = APIRouter(prefix="/api/reports", tags=["reports"])


class CheckItem(BaseModel):
    category_name: str
    check_item: str
    passed: bool
    photos: list[str] = []
    remark: str = ""


class CreateReportRequest(BaseModel):
    license_plate: str
    items: list[CheckItem]


@router.post("")
async def submit_report(req: CreateReportRequest, user: dict = Depends(get_current_user)):
    if user["role"] != "driver":
        raise HTTPException(status_code=403, detail="仅司机可以提交")
    db = await get_db()
    driver = await db.users.find_one({"_id": ObjectId(user["id"])})
    report = await create_report(user["id"], driver["display_name"], req.license_plate, [i.model_dump() for i in req.items])
    return {"id": report.get("_id"), "message": "提交成功"}


@router.get("")
async def list_reports(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), user: dict = Depends(get_current_user)):
    return await get_reports(user["id"], user["role"], page, page_size)


@router.get("/{report_id}")
async def get_report(report_id: str, user: dict = Depends(get_current_user)):
    report = await get_report_by_id(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="报告不存在")
    return report
```

- [ ] **Step 3: 测试**

```python
@pytest.mark.asyncio
async def test_submit_report():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        login = await ac.post("/api/auth/login", json={"username": "testdriver", "password": "123456"})
        token = login.json()["token"]
        cats = (await ac.get("/api/categories", headers={"Authorization": f"Bearer {token}"})).json()["categories"]
        items = [{"category_name": c["name"], "check_item": i["check_item"], "passed": True, "photos": [], "remark": ""} for c in cats for i in c["items"]]
        resp = await ac.post("/api/reports", json={"license_plate": "京A12345", "items": items}, headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200
        assert resp.json()["message"] == "提交成功"
```

- [ ] **Step 4: 提交**

```bash
git add -A && git commit -m "feat: inspection report CRUD"
```

---

### Task 6: 抢单与审批逻辑

**Files:**
- Modify: `app/services/report_service.py`
- Modify: `app/routers/reports.py`
- Create: `tests/test_approval.py`

- [ ] **Step 1: 在 report_service.py 添加审批方法**

在 `_serialize` 前添加：

```python
from fastapi import HTTPException, status
from datetime import datetime, timezone


async def lock_report(report_id: str, admin_id: str, admin_name: str) -> dict:
    db = await get_db()
    result = await db.reports.find_one_and_update(
        {"_id": ObjectId(report_id), "status": "pending"},
        {"$set": {"status": "processing", "admin_id": admin_id, "admin_name": admin_name, "updated_at": datetime.now(timezone.utc)}},
        return_document=True,
    )
    if not result:
        raise HTTPException(status_code=409, detail="该报告已被他人处理")
    return _serialize(result)


async def approve_report(report_id: str, admin_id: str, note: str = "") -> dict:
    db = await get_db()
    result = await db.reports.find_one_and_update(
        {"_id": ObjectId(report_id), "admin_id": admin_id, "status": "processing"},
        {"$set": {"status": "approved", "note": note, "updated_at": datetime.now(timezone.utc)}},
        return_document=True,
    )
    if not result:
        raise HTTPException(status_code=400, detail="无权操作或状态不正确")
    return _serialize(result)


async def reject_report(report_id: str, admin_id: str, note: str) -> dict:
    if not note:
        raise HTTPException(status_code=400, detail="驳回必须填写意见")
    db = await get_db()
    result = await db.reports.find_one_and_update(
        {"_id": ObjectId(report_id), "admin_id": admin_id, "status": "processing"},
        {"$set": {"status": "rejected", "note": note, "updated_at": datetime.now(timezone.utc)}},
        return_document=True,
    )
    if not result:
        raise HTTPException(status_code=400, detail="无权操作或状态不正确")
    return _serialize(result)
```

- [ ] **Step 2: 在 reports.py 添加审批端点**

```python
from pydantic import BaseModel


class ApproveRequest(BaseModel):
    note: str = ""


class RejectRequest(BaseModel):
    note: str


@router.put("/{report_id}/lock")
async def lock_report_endpoint(report_id: str, user: dict = Depends(get_current_user)):
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="仅管理员可以抢单")
    db = await get_db()
    admin = await db.users.find_one({"_id": ObjectId(user["id"])})
    report = await lock_report(report_id, user["id"], admin["display_name"])
    return {"message": "抢单成功", "report": report}


@router.put("/{report_id}/approve")
async def approve_report_endpoint(report_id: str, req: ApproveRequest, user: dict = Depends(get_current_user)):
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="仅管理员可以审批")
    report = await approve_report(report_id, user["id"], req.note)
    return {"message": "审批通过", "report": report}


@router.put("/{report_id}/reject")
async def reject_report_endpoint(report_id: str, req: RejectRequest, user: dict = Depends(get_current_user)):
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="仅管理员可以审批")
    report = await reject_report(report_id, user["id"], req.note)
    return {"message": "已驳回", "report": report}
```

- [ ] **Step 3: 测试**

```python
@pytest.mark.asyncio
async def test_approval_flow():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        await ac.post("/api/auth/register", json={"username": "tadmin", "password": "123456", "display_name": "管理员", "role": "admin"})
        admin = (await ac.post("/api/auth/login", json={"username": "tadmin", "password": "123456"})).json()
        await ac.post("/api/auth/register", json={"username": "tadmin2", "password": "123456", "display_name": "管理员2", "role": "admin"})
        admin2 = (await ac.post("/api/auth/login", json={"username": "tadmin2", "password": "123456"})).json()
        driver = (await ac.post("/api/auth/login", json={"username": "testdriver", "password": "123456"})).json()
        cats = (await ac.get("/api/categories", headers={"Authorization": f"Bearer {driver['token']}"})).json()["categories"]
        items = [{"category_name": c["name"], "check_item": i["check_item"], "passed": True, "photos": [], "remark": ""} for c in cats for i in c["items"]]
        report = (await ac.post("/api/reports", json={"license_plate": "京B67890", "items": items}, headers={"Authorization": f"Bearer {driver['token']}"})).json()
        rid = report["id"]

        lock = await ac.put(f"/api/reports/{rid}/lock", headers={"Authorization": f"Bearer {admin['token']}"})
        assert lock.status_code == 200

        lock2 = await ac.put(f"/api/reports/{rid}/lock", headers={"Authorization": f"Bearer {admin2['token']}"})
        assert lock2.status_code == 409

        approve = await ac.put(f"/api/reports/{rid}/approve", json={"note": ""}, headers={"Authorization": f"Bearer {admin['token']}"})
        assert approve.status_code == 200
```

- [ ] **Step 4: 提交**

```bash
git add -A && git commit -m "feat: approval flow with lock/approve/reject"
```

---

### Task 7: 企业微信消息推送

**Files:**
- Create: `app/services/wecom_service.py`

- [ ] **Step 1: 创建 wecom_service.py**

```python
import httpx
from app.config import settings


async def get_access_token() -> str:
    async with httpx.AsyncClient() as client:
        resp = await client.get("https://qyapi.weixin.qq.com/cgi-bin/gettoken",
            params={"corpid": settings.wecom_corp_id, "corpsecret": settings.wecom_agent_secret})
        data = resp.json()
        if data.get("errcode") != 0:
            raise RuntimeError(f"获取 access_token 失败: {data}")
        return data["access_token"]


async def send_textcard(user_ids: list[str], title: str, description: str, url: str) -> dict:
    token = await get_access_token()
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"https://qyapi.weixin.qq.com/cgi-bin/message/send?access_token={token}",
            json={
                "touser": "|".join(user_ids), "msgtype": "textcard",
                "agentid": int(settings.wecom_agent_id),
                "textcard": {"title": title, "description": description, "url": url, "btntxt": "查看详情"},
                "enable_duplicate_check": 1, "duplicate_check_interval": 600,
            })
        return resp.json()


async def notify_new_report(license_plate: str, driver_name: str, report_id: str):
    title = "新的车辆安全检查报告"
    description = f"车牌号：{license_plate}\n驾驶员：{driver_name}\n请尽快登录系统处理"
    url = f"{settings.base_url}/static/admin/pending.html"
    return await send_textcard([], title, description, url)
```

- [ ] **Step 2: 在 reports.py 中提交后调用通知**

在 `submit_report` 函数的 `return` 前添加：

```python
try:
    from app.services.wecom_service import notify_new_report
    await notify_new_report(req.license_plate, driver["display_name"], str(report.get("_id", "")))
except Exception:
    pass  # 通知失败不影响主流程
```

- [ ] **Step 3: 提交**

```bash
git add -A && git commit -m "feat: wecom message push notification"
```

---

### Task 8: 前端 — 公共资源

**Files:**
- Create: `app/static/index.html`
- Create: `app/static/css/style.css`
- Create: `app/static/js/api.js`

- [ ] **Step 1: 创建 style.css**

```css
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #f5f5f5; color: #333; }
.container { max-width: 480px; margin: 0 auto; padding: 16px; }
.header { background: #1a73e8; color: #fff; padding: 16px; text-align: center; font-size: 18px; font-weight: 600; }
.btn { display: block; width: 100%; padding: 14px; border: none; border-radius: 8px; font-size: 16px; cursor: pointer; text-align: center; }
.btn-primary { background: #1a73e8; color: #fff; }
.btn-success { background: #34a853; color: #fff; }
.btn-danger { background: #ea4335; color: #fff; }
.btn-outline { background: #fff; border: 1px solid #ddd; color: #333; }
.card { background: #fff; border-radius: 10px; padding: 16px; margin-bottom: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
.form-input { width: 100%; padding: 12px; border: 1px solid #ddd; border-radius: 8px; font-size: 16px; margin-bottom: 12px; }
.category-title { font-weight: 600; padding: 10px 0; color: #1a73e8; border-bottom: 1px solid #eee; margin-bottom: 8px; }
.check-item { display: flex; align-items: center; padding: 8px 0; border-bottom: 1px solid #f5f5f5; }
.check-item label { flex: 1; font-size: 14px; }
.toggle-btn { padding: 6px 14px; border-radius: 6px; border: 1px solid #ddd; background: #fff; cursor: pointer; font-size: 13px; margin: 0 2px; }
.toggle-btn.active-pass { background: #34a853; color: #fff; border-color: #34a853; }
.toggle-btn.active-fail { background: #ea4335; color: #fff; border-color: #ea4335; }
.photo-btn { padding: 6px 10px; border-radius: 6px; border: 1px solid #ddd; background: #fff; cursor: pointer; font-size: 12px; }
.photo-preview img { width: 48px; height: 48px; object-fit: cover; border-radius: 4px; border: 1px solid #eee; margin: 2px; }
.status-badge { display: inline-block; padding: 3px 10px; border-radius: 12px; font-size: 12px; }
.status-pending { background: #fef3cd; color: #856404; }
.status-processing { background: #cce5ff; color: #004085; }
.status-approved { background: #d4edda; color: #155724; }
.status-rejected { background: #f8d7da; color: #721c24; }
```

- [ ] **Step 2: 创建 api.js**

```javascript
const API = {
  async request(path, options = {}) {
    const token = localStorage.getItem('token');
    const headers = { 'Content-Type': 'application/json', ...options.headers };
    if (token) headers['Authorization'] = `Bearer ${token}`;
    const res = await fetch(path, { ...options, headers });
    if (res.status === 401) { localStorage.clear(); window.location.href = '/static/index.html'; return; }
    if (!res.ok) { const e = await res.json(); throw new Error(e.detail || '请求失败'); }
    return res.json();
  },
  login(u, p) { return this.request('/api/auth/login', { method: 'POST', body: JSON.stringify({ username: u, password: p }) }); },
  getCategories() { return this.request('/api/categories'); },
  submitReport(d) { return this.request('/api/reports', { method: 'POST', body: JSON.stringify(d) }); },
  getReports(p = 1) { return this.request(`/api/reports?page=${p}&page_size=20`); },
  getReport(id) { return this.request(`/api/reports/${id}`); },
  async uploadImage(file) {
    const form = new FormData(); form.append('file', file);
    const res = await fetch('/api/upload', { method: 'POST', headers: { 'Authorization': `Bearer ${localStorage.getItem('token')}` }, body: form });
    if (!res.ok) throw new Error('上传失败'); return res.json();
  },
  lockReport(id) { return this.request(`/api/reports/${id}/lock`, { method: 'PUT' }); },
  approveReport(id, note = '') { return this.request(`/api/reports/${id}/approve`, { method: 'PUT', body: JSON.stringify({ note }) }); },
  rejectReport(id, note) { return this.request(`/api/reports/${id}/reject`, { method: 'PUT', body: JSON.stringify({ note }) }); },
};
```

- [ ] **Step 3: 创建 index.html（登录页）**

```html
<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>车辆安全检查</title><link rel="stylesheet" href="/static/css/style.css"></head><body>
<div class="header">车辆安全检查系统</div>
<div class="container" style="margin-top:60px">
  <div class="card">
    <input class="form-input" id="username" placeholder="用户名">
    <input class="form-input" id="password" type="password" placeholder="密码">
    <button class="btn btn-primary" onclick="login()">登录</button>
    <p id="error" style="color:red;font-size:14px;margin-top:8px;display:none"></p>
  </div>
</div>
<script src="/static/js/api.js"></script>
<script>
async function login() {
  try {
    const d = await API.login(document.getElementById('username').value, document.getElementById('password').value);
    localStorage.setItem('token', d.token); localStorage.setItem('user', JSON.stringify(d.user));
    window.location.href = d.user.role === 'driver' ? '/static/driver/home.html' : '/static/admin/pending.html';
  } catch(e) { const el = document.getElementById('error'); el.style.display = 'block'; el.textContent = e.message; }
}
</script></body></html>
```

- [ ] **Step 4: 提交**

```bash
git add -A && git commit -m "feat: frontend common resources"
```

---

### Task 9: 前端 — 司机端页面

**Files:**
- Create: `app/static/driver/home.html`
- Create: `app/static/driver/form.html`
- Create: `app/static/driver/history.html`
- Create: `app/static/driver/detail.html`

- [ ] **Step 1: 创建 home.html**

```html
<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>司机首页</title><link rel="stylesheet" href="/static/css/style.css"></head><body>
<div class="header">车辆安全检查</div>
<div class="container" style="margin-top:40px">
  <button class="btn btn-primary" onclick="location.href='form.html'" style="margin-bottom:16px">发起检查</button>
  <button class="btn btn-outline" onclick="location.href='history.html'">我的历史</button>
  <p style="text-align:center;margin-top:32px;color:#999" id="userInfo"></p>
</div>
<script src="/static/js/api.js"></script>
<script>document.getElementById('userInfo').textContent = '当前用户：' + (JSON.parse(localStorage.getItem('user')||'{}').display_name||'');</script></body></html>
```

- [ ] **Step 2: 创建 form.html（检查表单）**

```html
<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>安全检查表</title><link rel="stylesheet" href="/static/css/style.css"></head><body>
<div class="header">安全检查表</div>
<div class="container">
  <input class="form-input" id="licensePlate" placeholder="请输入车牌号">
  <div id="catList"></div>
  <button class="btn btn-primary" id="submitBtn" onclick="submitAll()" style="margin-top:16px">提交检查报告</button>
  <p id="msg" style="margin-top:8px;display:none"></p>
</div>
<script src="/static/js/api.js"></script>
<script>
const state = {};
async function init() {
  const data = await API.getCategories();
  const el = document.getElementById('catList');
  data.categories.forEach(c => {
    let html = `<div class="category-title">${c.name}</div>`;
    c.items.forEach(i => {
      const key = c.name + '|' + i.check_item;
      state[key] = { passed: true, photos: [], remark: '' };
      html += `<div class="check-item">
        <label>${i.check_item}</label>
        <button class="toggle-btn active-pass" data-k="${key}" onclick="toggle('${key}',true,this)">通过</button>
        <button class="toggle-btn" data-k="${key}" onclick="toggle('${key}',false,this)">不通过</button>
        <button class="photo-btn" onclick="upload('${key}',this)">拍照</button>
        <div class="photo-preview" id="pv-${key.replace(/[^a-z0-9]/gi,'')}"></div>
      </div>`;
    });
    const div = document.createElement('div'); div.className = 'card'; div.innerHTML = html; el.appendChild(div);
  });
}
function toggle(key, pass, btn) {
  state[key].passed = pass;
  btn.parentElement.querySelectorAll('.toggle-btn').forEach(b => b.classList.remove('active-pass','active-fail'));
  btn.classList.add(pass ? 'active-pass' : 'active-fail');
}
async function upload(key) {
  const inp = document.createElement('input'); inp.type = 'file'; inp.accept = 'image/*'; inp.capture = 'environment';
  inp.onchange = async e => {
    const f = e.target.files[0]; if (!f) return;
    const d = await API.uploadImage(f); state[key].photos.push(d.filename);
    document.getElementById('pv-'+key.replace(/[^a-z0-9]/gi,'')).innerHTML = state[key].photos.map(p => `<img src="/uploads/${p}">`).join('');
  };
  inp.click();
}
async function submitAll() {
  const plate = document.getElementById('licensePlate').value;
  if (!plate) { document.getElementById('msg').style.cssText = 'color:red;display:block'; document.getElementById('msg').textContent = '请输入车牌号'; return; }
  const items = [];
  const data = await API.getCategories();
  data.categories.forEach(c => c.items.forEach(i => {
    const key = c.name + '|' + i.check_item;
    items.push({ category_name: c.name, check_item: i.check_item, ...state[key] });
  }));
  document.getElementById('submitBtn').disabled = true;
  try {
    const r = await API.submitReport({ license_plate: plate, items });
    document.getElementById('msg').style.cssText = 'color:green;display:block';
    document.getElementById('msg').textContent = '提交成功！';
    setTimeout(() => window.location.href = 'history.html', 1500);
  } catch(e) {
    document.getElementById('msg').style.cssText = 'color:red;display:block';
    document.getElementById('msg').textContent = e.message; document.getElementById('submitBtn').disabled = false;
  }
}
init();
</script></body></html>
```

- [ ] **Step 3: 创建 history.html**

```html
<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>我的历史</title><link rel="stylesheet" href="/static/css/style.css"></head><body>
<div class="header">我的检查历史</div>
<div class="container" id="list"></div>
<script src="/static/js/api.js"></script>
<script>
async function load() {
  const data = await API.getReports();
  document.getElementById('list').innerHTML = data.items.map(r =>
    `<div class="card" onclick="location.href='detail.html?id=${r._id}'">
      <div style="display:flex;justify-content:space-between">
        <strong>${r.license_plate}</strong>
        <span class="status-badge status-${r.status}">${r.status==='pending'?'待审批':r.status==='processing'?'处理中':r.status==='approved'?'已通过':'已驳回'}</span>
      </div>
      <p style="font-size:13px;color:#999;margin-top:4px">${new Date(r.created_at).toLocaleString()}</p>
    </div>`).join('') || '<p style="text-align:center;color:#999;margin-top:40px">暂无记录</p>';
}
load();
</script></body></html>
```

- [ ] **Step 4: 创建 driver/detail.html**

```html
<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>报告详情</title><link rel="stylesheet" href="/static/css/style.css"></head><body>
<div class="header">检查报告详情</div>
<div class="container" id="detail"></div>
<script src="/static/js/api.js"></script>
<script>
async function load() {
  const rid = new URLSearchParams(location.search).get('id');
  const r = await API.getReport(rid);
  let html = `<div class="card"><h3>${r.license_plate}</h3><span class="status-badge status-${r.status}">${r.status}</span><p style="font-size:13px;color:#999;margin-top:4px">${new Date(r.created_at).toLocaleString()}</p></div>`;
  let cat = '';
  r.items.forEach((item, idx) => {
    if (item.category_name !== cat) { cat = item.category_name; html += `<div class="card"><div class="category-title">${cat}</div>`; }
    html += `<div class="check-item"><label>${item.check_item}</label>${item.passed?'✅':'❌'}`;
    if (item.photos && item.photos.length) html += item.photos.map(p => `<img src="/uploads/${p}" style="width:48px;height:48px;object-fit:cover;border-radius:4px">`).join('');
    html += `</div>`;
    if (idx+1 === r.items.length || r.items[idx+1].category_name !== cat) html += `</div>`;
  });
  if (r.note) html += `<div class="card"><strong>审批意见：</strong>${r.note}</div>`;
  document.getElementById('detail').innerHTML = html;
}
load();
</script></body></html>
```

- [ ] **Step 5: 提交**

```bash
git add -A && git commit -m "feat: driver frontend pages"
```

---

### Task 10: 前端 — 管理员端页面

**Files:**
- Create: `app/static/admin/pending.html`
- Create: `app/static/admin/review.html`
- Create: `app/static/admin/history.html`

- [ ] **Step 1: 创建 pending.html**

```html
<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>待审批</title><link rel="stylesheet" href="/static/css/style.css"></head><body>
<div class="header">待审批列表</div>
<div class="container">
  <p style="text-align:center;margin:8px 0"><a href="history.html" style="color:#1a73e8">已处理记录</a></p>
  <div id="list"></div>
</div>
<script src="/static/js/api.js"></script>
<script>
async function load() {
  const data = await API.getReports();
  document.getElementById('list').innerHTML = data.items.map(r =>
    `<div class="card">
      <div style="display:flex;justify-content:space-between"><strong>${r.license_plate}</strong>
        <span class="status-badge status-${r.status}">${r.status==='pending'?'待抢单':('处理人:'+(r.admin_name||'?'))}</span>
      </div>
      <p style="font-size:13px;color:#999;margin:4px 0">${r.driver_name} · ${new Date(r.created_at).toLocaleString()}</p>
      ${r.status==='pending' ? `<button class="btn btn-primary" onclick="lock('${r._id}')" style="padding:8px;font-size:14px;margin-top:4px">抢单</button>`
        : `<button class="btn btn-outline" onclick="location.href='review.html?id=${r._id}'" style="padding:8px;font-size:14px;margin-top:4px">查看详情</button>`}
    </div>`).join('') || '<p style="text-align:center;color:#999;margin-top:40px">暂无待审批报告</p>';
}
async function lock(id) {
  try { await API.lockReport(id); load(); } catch(e) { alert(e.message); load(); }
}
load();
</script></body></html>
```

- [ ] **Step 2: 创建 review.html**

```html
<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>审批详情</title><link rel="stylesheet" href="/static/css/style.css"></head><body>
<div class="header">审批详情</div>
<div class="container" id="detail"></div>
<script src="/static/js/api.js"></script>
<script>
async function load() {
  const rid = new URLSearchParams(location.search).get('id');
  const r = await API.getReport(rid);
  let html = `<div class="card"><h3>${r.license_plate}</h3>
    <p>驾驶员：${r.driver_name} · ${new Date(r.created_at).toLocaleString()}</p>
    <span class="status-badge status-${r.status}">${r.status}</span></div>`;
  let cat = '';
  r.items.forEach((item, idx) => {
    if (item.category_name !== cat) { cat = item.category_name; html += `<div class="card"><div class="category-title">${cat}</div>`; }
    html += `<div class="check-item"><label>${item.check_item} ${item.passed?'✅':'❌'}</label>`;
    if (item.photos && item.photos.length) html += `<div class="photo-preview">${item.photos.map(p => `<img src="/uploads/${p}" style="width:60px;height:60px;object-fit:cover;border-radius:4px;cursor:pointer" onclick="window.open('/uploads/${p}')">`).join('')}</div>`;
    html += `</div>`;
    if (idx+1 === r.items.length || r.items[idx+1].category_name !== cat) html += `</div>`;
  });
  if (r.status === 'processing' || r.status === 'pending') {
    html += `<div class="card">
      <textarea class="form-input" id="note" placeholder="审批意见（驳回必填）" rows="3"></textarea>
      <button class="btn btn-success" onclick="approve('${rid}')" style="margin-bottom:8px">通过</button>
      <button class="btn btn-danger" onclick="reject('${rid}')">驳回</button>
    </div>`;
  }
  if (r.note) html += `<div class="card"><strong>审批意见：</strong>${r.note}</div>`;
  document.getElementById('detail').innerHTML = html;
}
async function approve(id) {
  const note = document.getElementById('note').value;
  try { await API.approveReport(id, note); alert('审批通过'); window.location.href='pending.html'; } catch(e) { alert(e.message); }
}
async function reject(id) {
  const note = document.getElementById('note').value;
  if (!note) { alert('驳回必须填写意见'); return; }
  try { await API.rejectReport(id, note); alert('已驳回'); window.location.href='pending.html'; } catch(e) { alert(e.message); }
}
load();
</script></body></html>
```

- [ ] **Step 3: 创建 admin/history.html**

```html
<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>已处理</title><link rel="stylesheet" href="/static/css/style.css"></head><body>
<div class="header">已处理记录</div>
<div class="container">
  <p style="text-align:center;margin:8px 0"><a href="pending.html" style="color:#1a73e8">待审批列表</a></p>
  <div id="list"></div>
</div>
<script src="/static/js/api.js"></script>
<script>
async function load() {  // 管理员查看所有已审批记录
  const data = await API.getReports();
  const items = (data.items || []).filter(r => r.status === 'approved' || r.status === 'rejected');
  document.getElementById('list').innerHTML = items.map(r =>
    `<div class="card" onclick="location.href='review.html?id=${r._id}'">
      <div style="display:flex;justify-content:space-between"><strong>${r.license_plate}</strong>
        <span class="status-badge status-${r.status}">${r.status==='approved'?'已通过':'已驳回'}</span></div>
      <p style="font-size:13px;color:#999;margin-top:4px">${r.driver_name} · ${new Date(r.created_at).toLocaleString()}</p>
    </div>`).join('') || '<p style="text-align:center;color:#999;margin-top:40px">暂无记录</p>';
}
load();
</script></body></html>
```

- [ ] **Step 4: 提交**

```bash
git add -A && git commit -m "feat: admin frontend pages"
```

---

### Task 11: 运行和验证

- [ ] **Step 1: 确保 MongoDB 运行中**

Run: `mongosh --eval "db.version()"` → 输出版本号

如果未安装 MongoDB，可以通过 brew 安装：`brew install mongodb-community@7.0`

- [ ] **Step 2: 启动应用**

Run: `source .venv/bin/activate && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`

- [ ] **Step 3: 创建测试用户并验证**

```bash
# 创建管理员
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123","display_name":"安全管理员","role":"admin"}'

# 创建司机
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"driver1","password":"123456","display_name":"张三","role":"driver"}'
```

- [ ] **Step 4: 前端验证**

打开浏览器访问 `http://localhost:8000/static/index.html`

- 管理员登录：admin / admin123
- 司机登录：driver1 / 123456

- [ ] **Step 5: 运行全套测试**

Run: `source .venv/bin/activate && python -m pytest tests/ -v`

Expected: 所有测试通过

- [ ] **Step 6: 最终提交**

```bash
git add -A && git commit -m "feat: completed vehicle inspection approval system"
```
