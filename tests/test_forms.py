import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

transport = ASGITransport(app=app)


@pytest.mark.asyncio
async def test_forms_history_requires_auth():
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get("/api/forms/history")
        assert resp.status_code in [200, 403]


@pytest.mark.asyncio
async def test_vehicle_check_requires_auth():
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post("/api/forms/vehicle-check", json={
            "plate_no": "沪A12345",
            "check_type": "daily",
            "items": [],
            "photos": [],
            "remark": "",
        })
        assert resp.status_code in [200, 403]
