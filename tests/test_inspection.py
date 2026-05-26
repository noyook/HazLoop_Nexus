import pytest


@pytest.mark.asyncio
async def test_get_inspection_items(client):
    resp = await client.get("/api/inspection-items?check_type=daily")
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    assert isinstance(body["data"], list)
