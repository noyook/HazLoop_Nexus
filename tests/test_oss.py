import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

transport = ASGITransport(app=app)


@pytest.mark.asyncio
async def test_oss_sts_requires_auth():
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post("/api/oss/sts-token")
        assert resp.status_code == 403
