from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..db import get_db
from ..deps import current_user
from ..models import Obra, ObraVista, Usuario
from ..schemas import ArtworkOut, SeenBulkIn
from ..serializers import artwork_out

router = APIRouter(prefix="/me", tags=["mi cuenta"])


@router.get("/seen")
def my_seen(user: Usuario = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.execute(
        select(Obra.id, Obra.slug).join(ObraVista, ObraVista.obra_id == Obra.id)
        .where(ObraVista.usuario_id == user.id).order_by(Obra.numero)
    ).all()
    return {"ids": [r.id for r in rows], "slugs": [r.slug for r in rows]}


@router.post("/seen/bulk")
def seen_bulk(body: SeenBulkIn, user: Usuario = Depends(current_user), db: Session = Depends(get_db)):
    """Fusiona el progreso guardado en localStorage (slugs o ids). No suma a `vistas`."""
    ids = {int(i) for i in body.ids if isinstance(i, int) or str(i).isdigit()}
    slugs = {str(i) for i in body.ids if not (isinstance(i, int) or str(i).isdigit())}
    obras = db.execute(
        select(Obra.id).join(Usuario).where(
            Obra.estado == "aprobada", Usuario.activo.is_(True), (Obra.id.in_(ids)) | (Obra.slug.in_(slugs))
        )
    ).scalars().all()
    ya = set(db.scalars(select(ObraVista.obra_id).where(ObraVista.usuario_id == user.id)).all())
    nuevas = [oid for oid in obras if oid not in ya]
    db.add_all(ObraVista(usuario_id=user.id, obra_id=oid) for oid in nuevas)
    db.commit()
    return {"agregadas": len(nuevas), "total": len(ya) + len(nuevas)}


@router.get("/artworks", response_model=list[ArtworkOut])
def my_artworks(user: Usuario = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Obra).options(joinedload(Obra.usuario))
        .where(Obra.usuario_id == user.id, Obra.estado != "borrada").order_by(Obra.creado_en.desc())
    ).all()
    return [artwork_out(o, private=True) for o in rows]
