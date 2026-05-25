from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.database import connect_db, close_db, client
from app.config import settings
from app.routers import auth
from app.services.seed_service import seed_categories
import os


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    db = client[settings.mongodb_db]
    await seed_categories(db)
    os.makedirs(settings.upload_dir, exist_ok=True)
    yield
    await close_db()


app = FastAPI(title="HazLoop Approval", lifespan=lifespan)
app.include_router(auth.router)
from app.routers import categories
app.include_router(categories.router)
