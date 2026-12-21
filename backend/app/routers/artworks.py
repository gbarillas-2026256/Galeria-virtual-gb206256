from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import Text, cast, func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from .. import storage
from ..db import get_db
from ..deps import current_user, optional_user
from ..limiter import limiter
from ..models import Obra, ObraVista, Usuario
from ..schemas import ArtworkCreateForm, ArtworkFields, ArtworkOut, Tipo, parse_referencias
from ..serializers import artwork_out
from ..services.images import process_artwork_image, read_upload
from ..utils import slugify, unique_slug

router = APIRouter(prefix="/artworks", tags=["obras"])

SIMPLE_FIELDS = (
    "titulo_es", "titulo_en", "descripcion_es", "descripcion_en", "tecnica_es", "tecnica_en",
    "origen_es", "origen_en", "creditos_es", "creditos_en", "ano", "medidas", "instagram_url", "tipo",
)
REQUIRED_FIELDS = {"titulo_es", "tecnica_es", "tipo"}
CLEARABLE_FIELDS = (set(SIMPLE_FIELDS) - REQUIRED_FIELDS) | {"referencias"}


def find_obra(db: Session, ref: str) -> Obra | None:
    """ref puede ser el id numérico o el slug."""
    stmt = select(Obra).options(joinedload(Obra.usuario))
    stmt = stmt.where(Obra.id == int(ref)) if ref.isdigit() else stmt.where(Obra.slug == ref)
    return db.scalar(stmt)


def next_numero(db: Session) -> int:
    return (db.scalar(select(func.max(Obra.numero))) or 0) + 1


def _refs_or_422(raw: str | None) -> list[str]:
    try:
        return parse_referencias(raw)
    except ValueError as e:
        raise HTTPException(422, str(e))


def _like(text: str) -> str:
    esc = text.lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{esc}%"


@router.get("", response_model=list[ArtworkOut])
def list_artworks(
    artista: str | None = None,
    tipo: Tipo | None = None,
    tecnica: str | None = None,
    ano: int | None = None,
    q: str | None = None,
    destacadas: bool = False,
    db: Session = Depends(get_db),
):
    stmt = (
        select(Obra).join(Usuario).options(joinedload(Obra.usuario))
        .where(Obra.estado == "aprobada", Usuario.activo.is_(True))
    )
    if artista:
        stmt = stmt.where(Usuario.slug == artista)
    if tipo:
        stmt = stmt.where(Obra.tipo == tipo)
    if tecnica:
        t = tecnica.strip().lower()
        stmt = stmt.where(or_(func.lower(Obra.tecnica_es) == t, func.lower(Obra.tecnica_en) == t))
    if ano:
        stmt = stmt.where(Obra.ano == ano)
    if destacadas:
        stmt = stmt.where(Obra.destacada.is_(True))
    if q and q.strip():
        like = _like(q.strip())
        stmt = stmt.where(or_(
            func.lower(Obra.titulo_es).like(like, escape="\\"),
            func.lower(Obra.titulo_en).like(like, escape="\\"),
            func.lower(cast(Obra.referencias, Text)).like(like, escape="\\"),
            func.lower(Usuario.nombre).like(like, escape="\\"),
        ))
    rows = db.scalars(stmt.order_by(Obra.numero).limit(200)).all()
    return [artwork_out(o) for o in rows]


@router.get("/{ref}", response_model=ArtworkOut)
def get_artwork(ref: str, db: Session = Depends(get_db), user: Usuario | None = Depends(optional_user)):
    obra = find_obra(db, ref)
    if obra is None:
        raise HTTPException(404, "Obra no encontrada")
    manager = user is not None and (user.rol == "admin" or obra.usuario_id == user.id)
    public = obra.estado == "aprobada" and obra.usuario.activo
    if not (public or (manager and (obra.estado != "borrada" or user.rol == "admin"))):
        raise HTTPException(404, "Obra no encontrada")
    return artwork_out(obra, private=manager)


@router.post("", response_model=ArtworkOut, status_code=201)
@limiter.limit("20/hour")
async def create_artwork(
    request: Request,
    data: Annotated[ArtworkCreateForm, Form()],
    imagen: UploadFile = File(...),
    user: Usuario = Depends(current_user),
    db: Session = Depends(get_db),
):
    refs = _refs_or_422(data.referencias)  # se valida antes de gastar CPU en la imagen
    raw = await read_upload(imagen)
    url, thumb = await run_in_threadpool(process_artwork_image, raw)
    try:
        obra = Obra(
            slug=unique_slug(db, Obra, slugify(data.titulo_es, "obra")),
            usuario_id=user.id,
            titulo_es=data.titulo_es, titulo_en=data.titulo_en or data.titulo_es,  # EN opcional → copia ES
            descripcion_es=data.descripcion_es, descripcion_en=data.descripcion_en,
            tecnica_es=data.tecnica_es, tecnica_en=data.tecnica_en or data.tecnica_es,
            origen_es=data.origen_es, origen_en=data.origen_en,
            creditos_es=data.creditos_es, creditos_en=data.creditos_en,
            ano=data.ano, medidas=data.medidas, referencias=refs,
            instagram_url=data.instagram_url, imagen_url=url, miniatura_url=thumb, tipo=data.tipo,
        )
        if user.rol == "admin":  # el dueño publica directo
            obra.estado, obra.numero = "aprobada", next_numero(db)
        elif user.rol == "usuario":  # al subir su primera obra pasa a ser artista
            user.rol = "artista"
        db.add(obra)
        db.commit()
    except Exception:
        db.rollback()
        await run_in_threadpool(storage.delete_many, [url, thumb])
        raise
    obra.usuario = user
    return artwork_out(obra, private=True)


@router.put("/{ref}", response_model=ArtworkOut)
async def update_artwork(
    ref: str,
    data: Annotated[ArtworkFields, Form()],
    imagen: UploadFile | None = File(None),
    user: Usuario = Depends(current_user),
    db: Session = Depends(get_db),
):
    obra = find_obra(db, ref)
    is_admin = user.rol == "admin"
    if obra is None or (obra.estado == "borrada" and not is_admin):
        raise HTTPException(404, "Obra no encontrada")
    if not is_admin and obra.usuario_id != user.id:
        raise HTTPException(403, "Sin permiso")

    sent = data.model_fields_set
    new_refs = _refs_or_422(data.referencias) if "referencias" in sent else None
    for field in sent & set(SIMPLE_FIELDS):
        value = getattr(data, field)
        if value is None and field in REQUIRED_FIELDS:
            raise HTTPException(422, f"{field} no puede quedar vacío")
        setattr(obra, field, value)
    if new_refs is not None:
        obra.referencias = new_refs
    to_clear = {n.strip() for n in (data.limpiar or "").split(",") if n.strip()}
    if to_clear - CLEARABLE_FIELDS:
        raise HTTPException(422, f"No se pueden limpiar: {', '.join(sorted(to_clear - CLEARABLE_FIELDS))}")
    for field in to_clear:  # limpiar gana sobre un valor enviado en la misma petición
        setattr(obra, field, [] if field == "referencias" else None)
    obra.titulo_en = obra.titulo_en or obra.titulo_es
    obra.tecnica_en = obra.tecnica_en or obra.tecnica_es

    old_files, new_files = [], []
    if imagen is not None and imagen.filename:
        raw = await read_upload(imagen)
        url, thumb = await run_in_threadpool(process_artwork_image, raw)
        old_files, new_files = [obra.imagen_url, obra.miniatura_url], [url, thumb]
        obra.imagen_url, obra.miniatura_url = url, thumb

    if not is_admin:
        # Cambiar la imagen de una obra aprobada, o corregir una rechazada, la vuelve a moderación.
        if (new_files and obra.estado == "aprobada") or obra.estado == "rechazada":
            obra.estado, obra.motivo_rechazo = "pendiente", None
    try:
        db.commit()
    except Exception:
        db.rollback()
        await run_in_threadpool(storage.delete_many, new_files)
        raise
    await run_in_threadpool(storage.delete_many, old_files)
    return artwork_out(obra, private=True)


@router.delete("/{ref}", status_code=204)
def delete_artwork(ref: str, user: Usuario = Depends(current_user), db: Session = Depends(get_db)):
    obra = find_obra(db, ref)
    if obra is None or (obra.estado == "borrada" and user.rol != "admin"):
        raise HTTPException(404, "Obra no encontrada")
    if user.rol != "admin" and obra.usuario_id != user.id:
        raise HTTPException(403, "Sin permiso")
    obra.estado = "borrada"  # borrado suave
    db.commit()


@router.post("/{ref}/view")
def register_view(ref: str, user: Usuario = Depends(current_user), db: Session = Depends(get_db)):
    obra = find_obra(db, ref)
    if obra is None or obra.estado != "aprobada" or not obra.usuario.activo:
        raise HTTPException(404, "Obra no encontrada")
    nueva = False
    try:
        with db.begin_nested():  # si ya existía, la PK compuesta lo rechaza sin afectar el resto
            db.add(ObraVista(usuario_id=user.id, obra_id=obra.id))
            db.flush()
        db.execute(update(Obra).where(Obra.id == obra.id).values(vistas=Obra.vistas + 1))
        nueva = True
    except IntegrityError:
        pass
    db.commit()
    db.refresh(obra)
    return {"vista_nueva": nueva, "vistas": obra.vistas}
