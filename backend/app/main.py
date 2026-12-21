from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text

from . import storage
from .config import settings
from .db import engine
from .limiter import limiter
from .routers import admin, artists, artworks, auth, me

API_NAME = "Galería Chaos API"


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(title=API_NAME, version="2.0.0", lifespan=lifespan)
app.state.limiter = limiter

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(storage.StorageError)
async def _storage_unavailable(request: Request, exc: storage.StorageError):
    return JSONResponse({"detail": "Almacenamiento de imágenes no disponible, intenta de nuevo"}, status_code=503)


@app.exception_handler(RateLimitExceeded)
async def _rate_limited(request: Request, exc: RateLimitExceeded):
    return JSONResponse({"detail": "Demasiadas peticiones, intenta de nuevo en un momento"}, status_code=429)


@app.middleware("http")
async def limit_body_size(request: Request, call_next):
    """Rechaza subidas obviamente enormes antes de recibirlas (la imagen se valida luego a 5 MB)."""
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > settings.max_upload_bytes + 1_000_000:
        return JSONResponse({"detail": f"La petición supera {settings.max_upload_mb} MB"}, status_code=413)
    return await call_next(request)


@app.get("/health", tags=["sistema"])
@app.get("/api/health", include_in_schema=False)
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse({"status": "error", "db": "error", "service": API_NAME}, status_code=503)
    return {"status": "ok", "db": "ok", "service": API_NAME}


for router in (auth.router, artworks.router, me.router, artists.router, admin.router):
    app.include_router(router, prefix="/api")

if storage.IS_LOCAL:
    # Con storage S3/R2 las imágenes se sirven directo desde el bucket (URLs absolutas).
    app.mount("/uploads", StaticFiles(directory=storage.UPLOAD_ROOT), name="uploads")
