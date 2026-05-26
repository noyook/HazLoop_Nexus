from beanie import Document, Indexed


class ExternalUser(Document):
    openid: str = Indexed(unique=True)
    name: str = ""
    phone: str = ""
    bound_plates: list[str] = []

    class Settings:
        name = "external_users"
