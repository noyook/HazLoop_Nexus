from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.config import settings
from app.database import init_db, close_db
from app.routers import auth, me, inspection, oss, forms


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await init_db()
    except Exception:
        pass
    yield
    try:
        await close_db()
    except Exception:
        pass


app = FastAPI(title="运通安全检查", version="0.1.0", lifespan=lifespan)

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(me.router, prefix="/api", tags=["me"])
app.include_router(inspection.router, prefix="/api", tags=["inspection"])
app.include_router(oss.router, prefix="/api/oss", tags=["oss"])
app.include_router(forms.router, prefix="/api/forms", tags=["forms"])


@app.get("/health")
async def health():
    return {"status": "ok"}
