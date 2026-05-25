from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.database import connect_db, close_db
from app.config import settings
from app.routers import auth
import os


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    os.makedirs(settings.upload_dir, exist_ok=True)
    yield
    await close_db()


app = FastAPI(title="HazLoop Approval", lifespan=lifespan)
app.include_router(auth.router)
