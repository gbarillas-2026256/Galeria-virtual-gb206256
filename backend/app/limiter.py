import ipaddress

from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from .config import settings


def client_ip(request: Request) -> str:
    """IP del cliente para el límite de peticiones.

    En producción (Render detrás de Cloudflare) se lee TRUSTED_CLIENT_IP_HEADER=CF-Connecting-IP,
    que Cloudflare escribe y protege. X-Forwarded-For NO se lee: Render conserva el valor enviado
    por el cliente y permitiría elegir una IP distinta en cada intento.
    Sin cabecera configurada (local/tests) se usa la IP de la conexión.
    """
    header = settings.trusted_client_ip_header
    if header:
        raw = (request.headers.get(header) or "").strip()
        try:
            return str(ipaddress.ip_address(raw))
        except ValueError:
            pass
    return get_remote_address(request)


limiter = Limiter(key_func=client_ip, enabled=settings.rate_limit_enabled)
