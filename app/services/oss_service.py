from aliyunsdkcore.client import AcsClient
from aliyunsdksts.request.v20150401 import AssumeRoleRequest
import json
from app.config import settings


def get_sts_token() -> dict:
    client = AcsClient(
        settings.oss_access_key_id,
        settings.oss_access_key_secret,
        region_id="cn-hangzhou",
    )
    req = AssumeRoleRequest.AssumeRoleRequest()
    req.set_RoleArn(settings.oss_sts_role_arn)
    req.set_RoleSessionName("hazard-check-mini")
    req.set_DurationSeconds(900)
    body = client.do_action_with_exception(req)
    credentials = json.loads(body).get("Credentials", {})
    return {
        "AccessKeyId": credentials.get("AccessKeyId"),
        "AccessKeySecret": credentials.get("AccessKeySecret"),
        "SecurityToken": credentials.get("SecurityToken"),
        "Expiration": credentials.get("Expiration"),
    }
