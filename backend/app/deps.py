import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session

from .db import get_db
from .models import Usuario
from .security import decode_token

bearer = HTTPBearer(auto_error=False)


def _user_from_credentials(cred, db: Session) -> Usuario | None:
    if not cred:
        return None
    try:
        data = decode_token(cred.credentials)
        user_id = int(data["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(401, "Token inválido o vencido")
    user = db.get(Usuario, user_id)
    if not user or not user.activo:
        raise HTTPException(401, "Usuario inactivo")
    return user


def current_user(cred=Depends(bearer), db: Session = Depends(get_db)) -> Usuario:
    user = _user_from_credentials(cred, db)
    if user is None:
        raise HTTPException(401, "No autenticado")
    return user


def optional_user(cred=Depends(bearer), db: Session = Depends(get_db)) -> Usuario | None:
    """Para rutas públicas que muestran más cosas si hay sesión (dueño/admin)."""
    return _user_from_credentials(cred, db)


def require_roles(*roles: str):
    def dep(user: Usuario = Depends(current_user)) -> Usuario:
        if user.rol not in roles:
            raise HTTPException(403, "Sin permiso")
        return user

    return dep
