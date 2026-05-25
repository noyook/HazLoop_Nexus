import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.database import connect_db, close_db, get_db


@pytest.mark.asyncio
async def test_register_and_login():
    await connect_db()
    try:
        db = await get_db()
        await db.users.delete_one({"username": "testdriver"})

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
    finally:
        await close_db()
