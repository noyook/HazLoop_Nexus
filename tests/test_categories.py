import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.database import connect_db, close_db, get_db
from app.services.seed_service import seed_categories


@pytest.mark.asyncio
async def test_get_categories():
    await connect_db()
    try:
        db = await get_db()
        await db.users.delete_one({"username": "testcatdriver"})
        await db.categories.delete_many({})
        await seed_categories(db)

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            resp = await ac.post("/api/auth/register", json={
                "username": "testcatdriver", "password": "123456",
                "display_name": "测试", "role": "driver",
            })
            assert resp.status_code == 200
            resp = await ac.post("/api/auth/login", json={"username": "testcatdriver", "password": "123456"})
            token = resp.json()["token"]

            resp = await ac.get("/api/categories", headers={"Authorization": f"Bearer {token}"})
            assert resp.status_code == 200
            data = resp.json()
            assert len(data["categories"]) == 8
            assert data["categories"][0]["name"] == "证件类"
            assert len(data["categories"][0]["items"]) == 8
    finally:
        await close_db()
