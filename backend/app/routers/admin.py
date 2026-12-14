from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from ..db import get_db
from ..deps import require_roles
from ..models import Obra, Usuario
from ..schemas import AdminUserOut, AdminUserUpdate, ApproveIn, ArtworkOut, Estado, FeatureIn
from ..serializers import admin_user_out, artwork_out
from .artworks import find_obra, next_numero

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_roles("admin"))])


@router.get("/artworks", response_model=list[ArtworkOut])
def admin_artworks(estado: Estado | None = None, db: Session = Depends(get_db)):
    stmt = select(Obra).options(joinedload(Obra.usuario))
    if estado:
        stmt = stmt.where(Obra.estado == estado)
    rows = db.scalars(stmt.order_by(Obra.creado_en.desc()).limit(500)).all()
    return [artwork_out(o, private=True) for o in rows]


def _get_or_404(db: Session, ref: str) -> Obra:
    obra = find_obra(db, ref)
    if obra is None:
        raise HTTPException(404, "Obra no encontrada")
    return obra


@router.patch("/artworks/{ref}/approve", response_model=ArtworkOut)
def approve(ref: str, body: ApproveIn, db: Session = Depends(get_db)):
    obra = _get_or_404(db, ref)
    if obra.estado == "borrada":
        raise HTTPException(409, "La obra está borrada")
    if body.aprobada:
        obra.estado, obra.motivo_rechazo = "aprobada", None
        for _ in range(3):  # reintenta si dos aprobaciones simultáneas piden el mismo número
            if obra.numero is None:
                obra.numero = next_numero(db)
            try:
                db.commit()
                break
            except IntegrityError:
                db.rollback()
                obra = _get_or_404(db, ref)
                obra.estado, obra.motivo_rechazo, obra.numero = "aprobada", None, None
        else:
            raise HTTPException(503, "No se pudo asignar el número, intenta de nuevo")
    else:
        obra.estado, obra.motivo_rechazo = "rechazada", body.motivo_rechazo
        db.commit()
    return artwork_out(obra, private=True)


@router.patch("/artworks/{ref}/feature", response_model=ArtworkOut)
def feature(ref: str, body: FeatureIn, db: Session = Depends(get_db)):
    obra = _get_or_404(db, ref)
    obra.destacada = body.destacada  # independiente del estado
    db.commit()
    return artwork_out(obra, private=True)


@router.get("/users", response_model=list[AdminUserOut])
def admin_users(db: Session = Depends(get_db)):
    counts = dict(
        db.execute(select(Obra.usuario_id, func.count()).where(Obra.estado != "borrada").group_by(Obra.usuario_id)).all()
    )
    users = db.scalars(select(Usuario).order_by(Usuario.creado_en)).all()
    return [admin_user_out(u, counts.get(u.id, 0)) for u in users]


@router.patch("/users/{user_id}", response_model=AdminUserOut)
def admin_update_user(
    user_id: int,
    body: AdminUserUpdate,
    me: Usuario = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    user = db.get(Usuario, user_id)
    if user is None:
        raise HTTPException(404, "Usuario no encontrado")
    if user.id == me.id and (
        (body.rol is not None and body.rol != "admin") or body.activo is False
    ):
        raise HTTPException(409, "No puedes quitarte el rol de admin ni desactivarte a ti mismo")
    if body.rol is not None:
        user.rol = body.rol
    if body.activo is not None:
        user.activo = body.activo
    db.commit()
    total = db.scalar(select(func.count()).select_from(Obra).where(Obra.usuario_id == user.id, Obra.estado != "borrada"))
    return admin_user_out(user, total or 0)
