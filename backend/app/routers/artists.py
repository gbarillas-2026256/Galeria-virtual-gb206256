from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Obra, Usuario
from ..schemas import ArtistOut
from ..serializers import artist_out

router = APIRouter(prefix="/artists", tags=["artistas"])


def _counts(db: Session) -> dict[int, int]:
    rows = db.execute(
        select(Obra.usuario_id, func.count()).where(Obra.estado == "aprobada").group_by(Obra.usuario_id)
    ).all()
    return {uid: n for uid, n in rows}


@router.get("", response_model=list[ArtistOut])
def list_artists(db: Session = Depends(get_db)):
    """Artistas activos con al menos una obra aprobada."""
    counts = _counts(db)
    users = db.scalars(
        select(Usuario).where(Usuario.activo.is_(True), Usuario.id.in_(counts or [0])).order_by(Usuario.nombre)
    ).all()
    return [artist_out(u, counts[u.id]) for u in users]


@router.get("/{slug}", response_model=ArtistOut)
def get_artist(slug: str, db: Session = Depends(get_db)):
    user = db.scalar(select(Usuario).where(Usuario.slug == slug, Usuario.activo.is_(True)))
    n = _counts(db).get(user.id, 0) if user else 0
    if not user or n == 0:
        raise HTTPException(404, "Artista no encontrado")
    return artist_out(user, n)
