import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

transport = ASGITransport(app=app)


@pytest.mark.asyncio
async def test_get_inspection_items():
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get("/api/inspection-items?check_type=daily")
        assert resp.status_code == 200
