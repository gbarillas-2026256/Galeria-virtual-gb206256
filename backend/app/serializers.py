from .models import Obra, Usuario
from .schemas import (
    AdminUserOut, ArtistOut, ArtistRef, ArtworkOut, Bilingue, SocialLink, UserOut,
)


def artwork_out(o: Obra, *, private: bool = False) -> ArtworkOut:
    """private=True (dueño/admin) incluye el motivo de rechazo."""
    u = o.usuario
    return ArtworkOut(
        id=o.id, slug=o.slug, numero=o.numero,
        titulo=Bilingue(es=o.titulo_es, en=o.titulo_en),
        descripcion=Bilingue(es=o.descripcion_es, en=o.descripcion_en),
        tecnica=Bilingue(es=o.tecnica_es, en=o.tecnica_en),
        origen=Bilingue(es=o.origen_es, en=o.origen_en),
        creditos=Bilingue(es=o.creditos_es, en=o.creditos_en),
        ano=o.ano, medidas=o.medidas, tipo=o.tipo, referencias=o.referencias or [],
        instagram_url=o.instagram_url, imagen_url=o.imagen_url, miniatura_url=o.miniatura_url,
        artista=ArtistRef(slug=u.slug, nombre=u.nombre, avatar_url=u.avatar_url),
        destacada=o.destacada, vistas=o.vistas, estado=o.estado,
        motivo_rechazo=o.motivo_rechazo if private else None,
        creado_en=o.creado_en,
    )


def _profile(u: Usuario) -> dict:
    return dict(
        bio=Bilingue(es=u.bio_es, en=u.bio_en),
        ubicacion=Bilingue(es=u.ubicacion_es, en=u.ubicacion_en),
        instagram=u.instagram,
        redes_sociales=[SocialLink(**r) for r in (u.redes_sociales or [])],
    )


def user_out(u: Usuario) -> UserOut:
    return UserOut(
        id=u.id, email=u.email, slug=u.slug, nombre=u.nombre, rol=u.rol, activo=u.activo,
        avatar_url=u.avatar_url, creado_en=u.creado_en, **_profile(u),
    )


def admin_user_out(u: Usuario, obras_total: int) -> AdminUserOut:
    return AdminUserOut(**user_out(u).model_dump(), obras_total=obras_total)


def artist_out(u: Usuario, obras_total: int) -> ArtistOut:
    return ArtistOut(
        id=u.id, slug=u.slug, nombre=u.nombre, avatar_url=u.avatar_url,
        obras_total=obras_total, **_profile(u),
    )
