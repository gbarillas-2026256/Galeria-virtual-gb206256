import json

from conftest import admin_headers, approve, file_path, img_bytes, register, upload


def test_upload_goes_pending_and_promotes_to_artist(client):
    h = register(client)
    r = upload(client, h, titulo="Unidad en Neón", tipo="electrico",
               titulo_en="Unit in Neon", ano="2025", referencias=json.dumps(["Evangelion", "Neon"]))
    assert r.status_code == 201
    o = r.json()
    assert o["estado"] == "pendiente" and o["numero"] is None and o["slug"] == "unidad-en-neon"
    assert o["titulo"] == {"es": "Unidad en Neón", "en": "Unit in Neon"} and o["referencias"] == ["Evangelion", "Neon"]
    assert client.get("/api/auth/me", headers=h).json()["rol"] == "artista"
    assert client.get("/api/artworks").json() == []  # no es pública hasta que se apruebe
    assert client.get(f"/api/artworks/{o['slug']}").status_code == 404
    assert client.get(f"/api/artworks/{o['slug']}", headers=h).status_code == 200  # el dueño sí la ve
    assert [x["slug"] for x in client.get("/api/me/artworks", headers=h).json()] == ["unidad-en-neon"]


def test_english_fields_fall_back_to_spanish(client):
    h = register(client)
    o = upload(client, h, titulo="Solo español").json()
    assert o["titulo"]["en"] == "Solo español" and o["tecnica"]["en"] == "Óleo sobre lienzo"


def test_upload_requires_login_and_valid_fields(client):
    assert upload(client, {}).status_code == 401
    h = register(client)
    files = {"imagen": ("x.png", img_bytes(), "image/png")}
    assert client.post("/api/artworks", headers=h, files=files, data={"tecnica_es": "x", "tipo": "fuego"}).status_code == 422  # sin título
    assert upload(client, h, tipo="dragon").status_code == 422
    assert upload(client, h, ano="1500").status_code == 422
    assert upload(client, h, instagram_url="javascript:alert(1)").status_code == 422
    assert upload(client, h, referencias=json.dumps(["x"] * 21)).status_code == 422
    assert client.get("/api/me/artworks", headers=h).json() == []


def test_references_accept_one_per_line(client):
    h = register(client)
    assert upload(client, h, referencias="Uno\nDos\n\nTres").json()["referencias"] == ["Uno", "Dos", "Tres"]


def test_slug_collision_gets_suffix(client):
    h = register(client)
    assert upload(client, h, titulo="Igual").json()["slug"] == "igual"
    assert upload(client, h, titulo="Igual").json()["slug"] == "igual-2"


def test_moderation_assigns_pokedex_numbers_in_order(client):
    admin = admin_headers(client)
    h = register(client)
    a, b, c = (upload(client, h, titulo=t).json() for t in ("A", "B", "C"))
    assert client.get("/api/admin/artworks?estado=pendiente", headers=admin).json().__len__() == 3
    assert approve(client, admin, b["id"]).json()["numero"] == 1
    assert approve(client, admin, a["id"]).json()["numero"] == 2
    again = approve(client, admin, a["slug"]).json()  # aprobar de nuevo no cambia el número
    assert again["numero"] == 2
    rej = approve(client, admin, c["id"], aprobada=False, motivo_rechazo="Baja calidad").json()
    assert rej["estado"] == "rechazada" and rej["numero"] is None
    assert [x["slug"] for x in client.get("/api/artworks").json()] == ["b", "a"]  # orden Pokédex
    mine = {x["slug"]: x for x in client.get("/api/me/artworks", headers=h).json()}
    assert mine["c"]["motivo_rechazo"] == "Baja calidad"
    assert client.get("/api/artworks/c").status_code == 404
    assert "motivo_rechazo" not in client.get("/api/artworks/b").json() or client.get("/api/artworks/b").json()["motivo_rechazo"] is None


def test_admin_endpoints_need_admin(client):
    h = register(client)
    o = upload(client, h).json()
    for method, url, body in (
        ("get", "/api/admin/artworks", None),
        ("patch", f"/api/admin/artworks/{o['id']}/approve", {"aprobada": True}),
        ("patch", f"/api/admin/artworks/{o['id']}/feature", {"destacada": True}),
    ):
        assert getattr(client, method)(url, headers=h, **({"json": body} if body else {})).status_code == 403
        assert getattr(client, method)(url, **({"json": body} if body else {})).status_code == 401
    assert client.patch("/api/admin/artworks/999/approve", json={"aprobada": True}, headers=admin_headers(client)).status_code == 404


def test_admin_uploads_are_published_directly(client):
    admin = admin_headers(client)
    o = upload(client, admin, titulo="Mía").json()
    assert o["estado"] == "aprobada" and o["numero"] == 1
    assert [x["slug"] for x in client.get("/api/artworks").json()] == ["mia"]


def test_featured_is_independent_of_state(client):
    admin = admin_headers(client)
    h = register(client)
    pend, ok = upload(client, h, titulo="Pend").json(), upload(client, h, titulo="Ok").json()
    approve(client, admin, ok["id"])
    for o in (pend, ok):
        assert client.patch(f"/api/admin/artworks/{o['id']}/feature", json={"destacada": True}, headers=admin).json()["destacada"]
    assert [x["slug"] for x in client.get("/api/artworks?destacadas=true").json()] == ["ok"]  # la pendiente no se publica
    assert client.get("/api/admin/artworks?estado=aprobada", headers=admin).json()[0]["estado"] == "aprobada"  # destacar no cambió el estado


def test_update_rules(client):
    admin = admin_headers(client)
    owner, other = register(client), register(client, "otro@correo.com", "Otro")
    o = upload(client, owner, titulo="Original", ano="2020", medidas="40x50").json()
    approve(client, admin, o["id"])
    url = f"/api/artworks/{o['id']}"

    assert client.put(url, data={"ano": "2021"}, headers=other).status_code == 403
    assert client.put(url, data={"ano": "2021"}).status_code == 401
    r = client.put(url, data={"ano": "2021", "descripcion_es": "Nueva"}, headers=owner).json()
    assert r["ano"] == 2021 and r["titulo"]["es"] == "Original" and r["medidas"] == "40x50"  # lo no enviado se conserva
    assert r["estado"] == "aprobada"  # cambiar texto no vuelve a moderación
    assert client.put(url, data={"medidas": ""}, headers=owner).json()["medidas"] == "40x50"  # "" no llega: se ignora
    cleared = client.put(url, data={"limpiar": "medidas, descripcion_es,referencias"}, headers=owner).json()
    assert cleared["medidas"] is None and cleared["descripcion"]["es"] is None and cleared["referencias"] == []
    assert client.put(url, data={"limpiar": "titulo_es"}, headers=owner).status_code == 422  # obligatorio
    assert client.put(url, data={"limpiar": "estado"}, headers=owner).status_code == 422  # no es un campo editable
    assert client.put(url, data={"limpiar": "titulo_en"}, headers=owner).json()["titulo"]["en"] == "Original"  # EN vuelve a copiar ES
    assert client.put(url, data={"titulo_es": " "}, headers=owner).status_code == 422  # solo espacios = vacío
    assert client.put(url, data={"titulo_es": ""}, headers=owner).json()["titulo"]["es"] == "Original"  # "" se ignora
    assert client.put(url, data={"tipo": "dragon"}, headers=owner).status_code == 422

    old = r["imagen_url"]
    files = {"imagen": ("n.png", img_bytes(color=(0, 0, 255)), "image/png")}
    r2 = client.put(url, data={}, files=files, headers=owner).json()
    assert r2["estado"] == "pendiente" and r2["imagen_url"] != old  # imagen nueva → moderación otra vez
    assert not file_path(old).exists() and file_path(r2["imagen_url"]).exists()
    assert r2["numero"] == 1  # conserva su número

    approve(client, admin, o["id"], aprobada=False, motivo_rechazo="Corrige")
    r3 = client.put(url, data={"descripcion_es": "Corregida"}, headers=owner).json()
    assert r3["estado"] == "pendiente" and r3["motivo_rechazo"] is None  # corregir una rechazada la reenvía

    approve(client, admin, o["id"])
    keep = client.put(url, data={}, files={"imagen": ("n.png", img_bytes(), "image/png")}, headers=admin).json()
    assert keep["estado"] == "aprobada"  # el admin no vuelve a moderación


def test_failed_image_on_update_changes_nothing(client):
    h = register(client)
    o = upload(client, h).json()
    r = client.put(f"/api/artworks/{o['id']}", data={}, files={"imagen": ("x.png", b"no", "image/png")}, headers=h)
    assert r.status_code == 400 and file_path(o["imagen_url"]).exists()


def test_soft_delete(client):
    admin = admin_headers(client)
    owner, other = register(client), register(client, "otro@correo.com", "Otro")
    o = upload(client, owner).json()
    approve(client, admin, o["id"])
    url = f"/api/artworks/{o['id']}"
    assert client.delete(url, headers=other).status_code == 403
    assert client.delete(url).status_code == 401
    assert client.delete(url, headers=owner).status_code == 204
    assert client.get("/api/artworks").json() == [] and client.get(url).status_code == 404
    assert client.get("/api/me/artworks", headers=owner).json() == []
    assert client.delete(url, headers=owner).status_code == 404
    borradas = client.get("/api/admin/artworks?estado=borrada", headers=admin).json()
    assert [x["id"] for x in borradas] == [o["id"]] and file_path(o["imagen_url"]).exists()  # el archivo se conserva
    assert approve(client, admin, o["id"]).status_code == 409
    assert client.put(url, data={"ano": "2000"}, headers=owner).status_code == 404


def test_filters_and_search(client):
    admin = admin_headers(client)
    ana, marco = register(client), register(client, "marco@correo.com", "Marco Tzul")
    specs = [
        (ana, "Unidad en Neón", "electrico", {"ano": "2025", "referencias": json.dumps(["Neon Genesis Evangelion"])}),
        (ana, "Hangar rojo", "fuego", {"ano": "2023", "tecnica_en": "Oil on canvas"}),
        (marco, "Ángel 100%", "acero", {"ano": "2024", "referencias": json.dumps(["Gótico"])}),
        (marco, "Ronin_X", "espectro", {"ano": "2023", "referencias": json.dumps(["Ukiyo-e"])}),
    ]
    for h, titulo, tipo, extra in specs:
        approve(client, admin, upload(client, h, titulo=titulo, tipo=tipo, **extra).json()["id"])

    def slugs(qs):
        return [o["slug"] for o in client.get(f"/api/artworks?{qs}").json()]

    assert len(slugs("")) == 4
    assert slugs("tipo=fuego") == ["hangar-rojo"]
    assert slugs("artista=marco-tzul") == ["angel-100", "ronin-x"]
    assert slugs("ano=2023") == ["hangar-rojo", "ronin-x"]
    assert slugs("tecnica=oil on canvas") == ["hangar-rojo"]  # en inglés, sin importar mayúsculas
    assert slugs("q=NEON") == ["unidad-en-neon"]  # título y referencias
    assert slugs("q=evangelion") == ["unidad-en-neon"]
    assert slugs("q=tzul") == ["angel-100", "ronin-x"]  # nombre del artista
    assert slugs("q=ukiyo") == ["ronin-x"]
    assert slugs("q=100%25") == ["angel-100"] and slugs("q=%25") == ["angel-100"]  # % se toma literal
    assert slugs("q=_") == ["ronin-x"]  # _ también
    assert slugs("q=zzz") == []
    assert client.get("/api/artworks?tipo=dragon").status_code == 422


def test_view_counting(client):
    admin = admin_headers(client)
    h, h2 = register(client), register(client, "dos@correo.com", "Dos")
    o = upload(client, h, titulo="Vista").json()
    assert client.post(f"/api/artworks/{o['id']}/view", headers=h2).status_code == 404  # pendiente
    approve(client, admin, o["id"])
    assert client.post(f"/api/artworks/{o['id']}/view").status_code == 401
    assert client.post(f"/api/artworks/{o['id']}/view", headers=h2).json() == {"vista_nueva": True, "vistas": 1}
    assert client.post(f"/api/artworks/{o['slug']}/view", headers=h2).json() == {"vista_nueva": False, "vistas": 1}
    assert client.post(f"/api/artworks/{o['id']}/view", headers=h).json() == {"vista_nueva": True, "vistas": 2}
    assert client.get("/api/me/seen", headers=h2).json() == {"ids": [o["id"]], "slugs": ["vista"]}
    assert client.get("/api/artworks/vista").json()["vistas"] == 2


def test_seen_bulk_merges_local_progress(client):
    admin = admin_headers(client)
    h, v = register(client), register(client, "visita@correo.com", "Visita")
    a = upload(client, h, titulo="Aprobada").json()
    p = upload(client, h, titulo="Pendiente").json()
    approve(client, admin, a["id"])
    r = client.post("/api/me/seen/bulk", headers=v, json={"ids": ["aprobada", "pendiente", "no-existe", a["id"], 999]})
    assert r.json() == {"agregadas": 1, "total": 1}  # solo cuenta la aprobada, una vez
    assert client.post("/api/me/seen/bulk", headers=v, json={"ids": ["aprobada"]}).json() == {"agregadas": 0, "total": 1}
    assert client.get("/api/artworks/aprobada").json()["vistas"] == 0  # el progreso local no suma a vistas
    assert client.post("/api/me/seen/bulk", json={"ids": []}).status_code == 401
    assert client.post("/api/me/seen/bulk", headers=v, json={"ids": list(range(501))}).status_code == 422


def test_artists_endpoints(client):
    admin = admin_headers(client)
    ana, bob = register(client), register(client, "bob@correo.com", "Bob")
    approve(client, admin, upload(client, ana, titulo="Una").json()["id"])
    upload(client, bob, titulo="Solo pendiente")  # Bob no tiene obras aprobadas
    client.patch("/api/auth/me", headers=ana, json={"bio_es": "Hola", "ubicacion_en": "Antigua"})
    artists = client.get("/api/artists").json()
    assert [a["slug"] for a in artists] == ["ana-perez"] and artists[0]["obras_total"] == 1
    assert "email" not in artists[0] and artists[0]["bio"]["es"] == "Hola"
    assert client.get("/api/artists/ana-perez").json()["ubicacion"]["en"] == "Antigua"
    assert client.get("/api/artists/bob").status_code == 404 and client.get("/api/artists/nadie").status_code == 404
    uid = client.get("/api/auth/me", headers=ana).json()["id"]
    client.patch(f"/api/admin/users/{uid}", json={"activo": False}, headers=admin)  # desactivar oculta artista y obras
    assert client.get("/api/artists").json() == [] and client.get("/api/artworks").json() == []


def test_cors(client):
    ok = client.options("/api/artworks", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    bad = client.options("/api/artworks", headers={"Origin": "https://malo.example.net", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in bad.headers


def test_rate_limit(client):
    from app.limiter import limiter

    limiter.enabled = True
    limiter.reset()
    try:
        codes = [client.post("/api/auth/login", json={"email": "a@correo.com", "password": "mala"}).status_code for _ in range(12)]
    finally:
        limiter.enabled = False
        limiter.reset()
    assert codes[:10] == [401] * 10 and codes[10:] == [429, 429]


def test_rate_limit_uses_trusted_header_and_ignores_x_forwarded_for(client, monkeypatch):
    from app.config import settings
    from app.limiter import limiter

    monkeypatch.setattr(settings, "trusted_client_ip_header", "CF-Connecting-IP")
    limiter.enabled = True
    limiter.reset()
    try:
        codes = [
            client.post(
                "/api/auth/login",
                json={"email": "a@correo.com", "password": "mala"},
                headers={"CF-Connecting-IP": "203.0.113.10", "X-Forwarded-For": f"198.51.100.{i + 1}"},
            ).status_code
            for i in range(12)
        ]
        other_ip = client.post(
            "/api/auth/login",
            json={"email": "a@correo.com", "password": "mala"},
            headers={"CF-Connecting-IP": "203.0.113.11"},
        ).status_code
    finally:
        limiter.enabled = False
        limiter.reset()
    assert codes[:10] == [401] * 10 and codes[10:] == [429, 429]
    assert other_ip == 401


def test_rate_limit_invalid_trusted_header_falls_back_to_connection_ip(client, monkeypatch):
    from app.config import settings
    from app.limiter import limiter

    monkeypatch.setattr(settings, "trusted_client_ip_header", "CF-Connecting-IP")
    limiter.enabled = True
    limiter.reset()
    try:
        codes = [
            client.post(
                "/api/auth/login",
                json={"email": "a@correo.com", "password": "mala"},
                headers={"CF-Connecting-IP": "no-es-una-ip", "X-Forwarded-For": f"198.51.100.{i + 1}"},
            ).status_code
            for i in range(12)
        ]
    finally:
        limiter.enabled = False
        limiter.reset()
    assert codes[:10] == [401] * 10 and codes[10:] == [429, 429]
