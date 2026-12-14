# Galería Chaos — API (FastAPI)

Backend de la Fase 2.0: autenticación JWT, obras con moderación, progreso "captura" y panel de admin.
SQLite local + imágenes en `uploads/`. Documentación interactiva en `/docs`.

## Correr en tu PC

**Windows (PowerShell o CMD), desde la carpeta `backend/`:**
```bat
python -m venv venv
venv\Scripts\activate
pip install -r requirements-dev.txt
copy .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```
Pega el valor generado en `SECRET_KEY=` dentro de `.env`, y luego:
```bat
alembic upgrade head
python -m scripts.create_admin --email tu@correo.com --nombre "Tu Nombre"
uvicorn app.main:app --reload --port 8000
```
**macOS / Linux:** igual, con `source venv/bin/activate` y `cp .env.example .env`.

Abre <http://localhost:8000/docs>. Pulsa **Authorize** e ingresa el token que devuelve `POST /api/auth/login`.

## Pruebas
```bash
pytest -q
```
Usan una base y una carpeta temporales; no tocan tus datos.

## Reglas importantes
- Registro abierto (rol `usuario`). Al subir su primera obra, el usuario pasa a `artista`. El rol `admin` solo se asigna con `scripts/create_admin.py` o desde `PATCH /api/admin/users/{id}`.
- Toda obra de un no-admin queda `pendiente`; las del admin se publican directo. El número Pokédex se asigna al aprobar (máx. + 1).
- Editar con `PUT /api/artworks/{id}` (multipart): solo se cambian los campos enviados. Un campo vacío (`""`) se ignora; para vaciar uno usa `limpiar=medidas,origen_es`.
- Cambiar la imagen de una obra aprobada, o editar una rechazada, la devuelve a `pendiente`.
- `DELETE` es borrado suave (`estado = borrada`); los archivos se conservan.
- `POST /api/me/seen/bulk` acepta slugs o ids (el frontend guarda slugs) y no suma a `vistas`.
- Las URLs de imágenes son relativas (`/uploads/obras/xxx.webp`): el frontend debe anteponer la URL base de la API.

## Migraciones
```bash
alembic revision --autogenerate -m "describe el cambio"
alembic upgrade head
```
