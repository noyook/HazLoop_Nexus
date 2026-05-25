import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings
from app.services.auth_service import hash_password

async def seed():
    client = AsyncIOMotorClient(settings.mongodb_uri)
    db = client[settings.mongodb_db]
    if not await db.users.find_one({"username": "admin"}):
        await db.users.insert_one({
            "username": "admin", "password_hash": hash_password("admin123"),
            "display_name": "安全管理员", "role": "admin",
        })
        print("Admin user created: admin / admin123")
    client.close()

if __name__ == "__main__":
    asyncio.run(seed())
