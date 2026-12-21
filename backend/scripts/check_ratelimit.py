"""Comprueba DESPUÉS del primer despliegue que el límite de peticiones no se pueda eludir.

Contexto: start.sh arranca uvicorn con --no-proxy-headers y la app usa TRUSTED_CLIENT_IP_HEADER
(CF-Connecting-IP en Render). Cloudflare escribe y protege CF-Connecting-IP; en cambio, Render
conserva un X-Forwarded-For enviado por el cliente y lo antepone, así que no debe usarse para el límite.

Uso (desde cualquier carpeta; solo usa la librería estándar):

    python backend/scripts/check_ratelimit.py --url https://TU-SERVICIO.onrender.com

Hace intentos de login con un correo inexistente (no afecta a nadie):
  A) sin cabeceras falsas                         → debe aparecer HTTP 429 tras ~10 intentos.
  B) con X-Forwarded-For y True-Client-IP rotativos → debe aparecer HTTP 429 también.
  C) con CF-Connecting-IP falsificado en /health   → Cloudflare debe responder HTTP 403.
El límite es de 10 por minuto: el script espera entre A y B.
"""
import argparse
import json
import time
import urllib.error
import urllib.request


def _forged_ip(index: int, base: str) -> str:
    # Rangos de documentación (RFC 5737): no son IPs reales de usuarios.
    return f"{base}.{(index % 200) + 1}"


def attempt(url: str, forged: bool, index: int = 0) -> int:
    body = json.dumps({"email": "ratelimit-check@correo.com", "password": "no-es-una-clave"}).encode()
    headers = {"Content-Type": "application/json"}
    if forged:
        headers["X-Forwarded-For"] = _forged_ip(index, "198.51.100")
        headers["True-Client-IP"] = _forged_ip(index, "203.0.113")
    req = urllib.request.Request(url.rstrip("/") + "/api/auth/login", data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:  # 120 s: un servicio gratuito dormido tarda ~1 min
            return r.status
    except urllib.error.HTTPError as exc:
        return exc.code


def phase(url: str, forged: bool, attempts: int) -> list[int]:
    codes = [attempt(url, forged, i) for i in range(attempts)]
    label = "B (X-Forwarded-For y True-Client-IP falsos)" if forged else "A (sin cabeceras falsas)"
    print(label, "→", codes)
    return codes


def forged_cf_connecting_ip_status(url: str) -> int:
    req = urllib.request.Request(
        url.rstrip("/") + "/health",
        headers={"CF-Connecting-IP": "203.0.113.77"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status
    except urllib.error.HTTPError as exc:
        return exc.code


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", required=True, help="origen del backend, sin /api")
    ap.add_argument("--attempts", type=int, default=14)
    ap.add_argument("--wait", type=int, default=65, help="segundos entre A y B (la ventana del límite es 1 minuto)")
    args = ap.parse_args()

    a = phase(args.url, False, args.attempts)
    print(f"Esperando {args.wait} s para que se reinicie la ventana…")
    time.sleep(args.wait)
    b = phase(args.url, True, args.attempts)
    c = forged_cf_connecting_ip_status(args.url)
    print("C (CF-Connecting-IP falso) →", c)

    if 429 not in a:
        print("\nRESULTADO: no apareció 429 ni sin cabeceras falsas. El límite no está actuando "
              "(¿RATE_LIMIT_ENABLED=false?, ¿las peticiones llegan a instancias distintas?).")
        return 1
    if 429 not in b:
        print("\nRESULTADO: ⚠ ELUDIBLE. Con X-Forwarded-For/True-Client-IP rotativos nunca hubo 429. "
              "Comprueba TRUSTED_CLIENT_IP_HEADER=CF-Connecting-IP y que uvicorn use --no-proxy-headers.")
        return 1
    if c != 403:
        print("\nRESULTADO: ⚠ Cloudflare no rechazó un CF-Connecting-IP falsificado "
              f"(HTTP {c}). No confíes en esa cabecera sin revisar el hosting/proxy.")
        return 1
    print("\nRESULTADO: el límite actúa con cabeceras falsas y Cloudflare protege CF-Connecting-IP. "
          "Falta comprobar desde otra red (datos del celular) que un usuario no quede bloqueado "
          "por los intentos de otro: justo después de la fase A debe poder iniciar sesión sin 429.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
