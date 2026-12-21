from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import storage
from ..db import get_db
from ..deps import current_user
from ..limiter import limiter
from ..models import Usuario
from ..schemas import AuthOut, LoginIn, ProfileUpdate, RegisterIn, UserOut
from ..security import DUMMY_HASH, create_token, hash_password, verify_password
from ..serializers import user_out
from ..services.images import process_avatar, read_upload
from ..utils import slugify, unique_slug

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=AuthOut, status_code=201)
@limiter.limit("20/hour")
def register(request: Request, body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    if db.scalar(select(Usuario.id).where(Usuario.email == email)):
        raise HTTPException(409, "Ese correo ya está registrado")
    user = Usuario(
        email=email,
        nombre=body.nombre,
        slug=unique_slug(db, Usuario, slugify(body.nombre, "artista")),
        password_hash=hash_password(body.password),
        rol="usuario",  # el rol admin nunca se asigna desde el registro
    )
    db.add(user)
    db.commit()
    return AuthOut(access_token=create_token(user.id), user=user_out(user))


@router.post("/login", response_model=AuthOut)
@limiter.limit("10/minute")
def login(request: Request, body: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(Usuario).where(Usuario.email == body.email.strip().lower()))
    ok = verify_password(body.password, user.password_hash if user else DUMMY_HASH)
    if not user or not ok:
        raise HTTPException(401, "Correo o contraseña incorrectos")
    if not user.activo:
        raise HTTPException(403, "Cuenta desactivada")
    return AuthOut(access_token=create_token(user.id), user=user_out(user))


@router.get("/me", response_model=UserOut)
def me(user: Usuario = Depends(current_user)):
    return user_out(user)


@router.patch("/me", response_model=UserOut)
def update_me(body: ProfileUpdate, user: Usuario = Depends(current_user), db: Session = Depends(get_db)):
    for field in body.model_fields_set:  # solo lo enviado; null limpia el campo
        value = getattr(body, field)
        if field == "redes_sociales":
            value = [r.model_dump() for r in value] if value is not None else []
        setattr(user, field, value)
    db.commit()
    return user_out(user)


@router.post("/me/avatar", response_model=UserOut)
@limiter.limit("20/hour")
async def upload_avatar(
    request: Request,
    imagen: UploadFile = File(...),
    user: Usuario = Depends(current_user),
    db: Session = Depends(get_db),
):
    raw = await read_upload(imagen)
    new_url = await run_in_threadpool(process_avatar, raw)
    old_url, user.avatar_url = user.avatar_url, new_url
    db.commit()
    await run_in_threadpool(storage.delete, old_url)
    return user_out(user)
