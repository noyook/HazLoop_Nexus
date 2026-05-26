from fastapi import APIRouter, Depends
from app.dependencies import get_current_user
from app.services.oss_service import get_sts_token
from app.models.external_user import ExternalUser

router = APIRouter()


@router.post("/sts-token")
async def get_oss_sts_token(user: ExternalUser = Depends(get_current_user)):
    try:
        credentials = get_sts_token()
        return {
            "code": 0,
            "data": credentials,
            "message": "",
        }
    except Exception as e:
        return {
            "code": 500,
            "data": None,
            "message": f"获取 STS 凭证失败: {str(e)}",
        }
