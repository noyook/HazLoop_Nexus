from beanie import Document, Indexed


class Vehicle(Document):
    plate_no: str = Indexed(unique=True)
    type: str = ""
    carrier_category: str = ""
    bound_users: list[str] = []

    class Settings:
        name = "vehicles"
