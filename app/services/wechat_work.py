import asyncio
import time
import httpx
from app.config import settings


class WeChatWorkClient:
    def __init__(self):
        self._token = None
        self._token_expires = 0

    async def _get_token(self) -> str:
        if self._token and time.time() < self._token_expires - 60:
            return self._token
        url = "https://qyapi.weixin.qq.com/cgi-bin/gettoken"
        params = {
            "corpid": settings.wechat_work_corp_id,
            "corpsecret": settings.wechat_work_secret,
        }
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, params=params)
            data = resp.json()
            self._token = data.get("access_token", "")
            self._token_expires = time.time() + data.get("expires_in", 7200)
            return self._token

    async def create_approval(self, creator_userid: str, template_id: str, content: dict) -> str:
        token = await self._get_token()
        url = f"https://qyapi.weixin.qq.com/cgi-bin/oa/applyevent?access_token={token}"
        body = {
            "creator_userid": creator_userid,
            "template_id": template_id,
            "use_template_approver": 1,
            "apply_data": {
                "contents": [
                    {
                        "control": "Text",
                        "id": "Text-1",
                        "title": {"text": "车牌号", "lang": "zh"},
                        "value": {"text": content.get("plate_no", "")},
                    },
                    {
                        "control": "Text",
                        "id": "Text-2",
                        "title": {"text": "检查类型", "lang": "zh"},
                        "value": {"text": content.get("check_type", "")},
                    },
                    {
                        "control": "Textarea",
                        "id": "Textarea-1",
                        "title": {"text": "检查结果摘要", "lang": "zh"},
                        "value": {"text": content.get("summary", "")},
                    },
                ]
            },
        }
        for attempt in range(3):
            try:
                async with httpx.AsyncClient() as client:
                    resp = await client.post(url, json=body)
                    data = resp.json()
                    if data.get("errcode") == 0:
                        return data.get("sp_no", "")
                    if attempt < 2:
                        await asyncio.sleep(2 ** attempt)
            except Exception:
                if attempt < 2:
                    await asyncio.sleep(2 ** attempt)
        raise Exception("创建审批单失败，已重试3次")


wechat_work_client = WeChatWorkClient()
