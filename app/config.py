from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db: str = "hazloop_approval"
    redis_uri: str = ""
    secret_key: str = "change-this-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440
    wechat_work_corp_id: str = ""
    wechat_work_agent_id: str = ""
    wechat_work_secret: str = ""
    wechat_work_approval_template_id_check: str = ""
    wechat_mini_app_id: str = ""
    wechat_mini_secret: str = ""
    oss_endpoint: str = ""
    oss_bucket: str = ""
    oss_access_key_id: str = ""
    oss_access_key_secret: str = ""
    oss_sts_role_arn: str = ""
    encryption_key: str = "your-32-byte-aes-key-here!!"
    cert_expiry_alert_days: str = "30,15,7,0"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
