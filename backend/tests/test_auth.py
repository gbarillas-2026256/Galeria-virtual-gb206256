from conftest import admin_headers, make_admin, register


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["db"] == "ok"
    assert "Chaos" in r.json()["service"] and "MAGI" not in r.text


def test_register_login_me(client):
    h = register(client)
    me = client.get("/api/auth/me", headers=h).json()
    assert me["email"] == "ana@correo.com" and me["rol"] == "usuario" and me["slug"] == "ana-perez"
    assert "password" not in str(me).lower()
    r = client.post("/api/auth/login", json={"email": "ANA@correo.com", "password": "clave-segura-1"})
    assert r.status_code == 200 and r.json()["token_type"] == "bearer"
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {r.json()['access_token']}"}).status_code == 200


def test_register_rules(client):
    register(client)
    dup = client.post("/api/auth/register", json={"email": "ANA@correo.com", "password": "otra-clave-1", "nombre": "X"})
    assert dup.status_code == 409
    for pwd in ("corta", "ñ" * 40, "x" * 65):  # <8, >72 bytes, >64 caracteres
        r = client.post("/api/auth/register", json={"email": "b@correo.com", "password": pwd, "nombre": "B"})
        assert r.status_code == 422, pwd
    assert client.post("/api/auth/register", json={"email": "no-es-correo", "password": "clave-segura-1", "nombre": "B"}).status_code == 422


def test_slug_is_unique_for_same_name(client):
    register(client, "a@correo.com", "Ana Pérez")
    register(client, "b@correo.com", "Ana Perez")
    slugs = {u["slug"] for u in client.get("/api/admin/users", headers=admin_headers(client)).json()}
    assert {"ana-perez", "ana-perez-2"} <= slugs


def test_cannot_register_as_admin(client):
    r = client.post("/api/auth/register", json={"email": "x@correo.com", "password": "clave-segura-1", "nombre": "X", "rol": "admin"})
    assert r.json()["user"]["rol"] == "usuario"


def test_login_failures_are_generic(client):
    register(client)
    bad_pass = client.post("/api/auth/login", json={"email": "ana@correo.com", "password": "incorrecta"})
    no_user = client.post("/api/auth/login", json={"email": "nadie@correo.com", "password": "incorrecta"})
    assert bad_pass.status_code == no_user.status_code == 401 and bad_pass.json() == no_user.json()


def test_token_checks(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer basura"}).status_code == 401


def test_deactivated_user_loses_access(client):
    h = register(client)
    admin = admin_headers(client)
    uid = client.get("/api/auth/me", headers=h).json()["id"]
    assert client.patch(f"/api/admin/users/{uid}", json={"activo": False}, headers=admin).status_code == 200
    assert client.get("/api/auth/me", headers=h).status_code == 401
    assert client.post("/api/auth/login", json={"email": "ana@correo.com", "password": "clave-segura-1"}).status_code == 403


def test_profile_update_and_url_validation(client):
    h = register(client)
    ok = client.patch("/api/auth/me", headers=h, json={
        "bio_es": "Pintora", "bio_en": "Painter", "ubicacion_es": "Antigua", "instagram": "https://instagram.com/ana",
        "redes_sociales": [{"label": "ArtStation", "url": "https://artstation.com/ana"}],
    })
    assert ok.status_code == 200 and ok.json()["bio"] == {"es": "Pintora", "en": "Painter"}
    assert ok.json()["redes_sociales"][0]["label"] == "ArtStation"
    assert client.patch("/api/auth/me", headers=h, json={"instagram": "javascript:alert(1)"}).status_code == 422
    assert client.patch("/api/auth/me", headers=h, json={"redes_sociales": [{"label": "x", "url": "javascript:alert(1)"}]}).status_code == 422
    cleared = client.patch("/api/auth/me", headers=h, json={"bio_en": None}).json()  # null limpia, lo no enviado se conserva
    assert cleared["bio"] == {"es": "Pintora", "en": None} and cleared["instagram"] == "https://instagram.com/ana"


def test_admin_cannot_lock_themselves_out(client):
    admin = admin_headers(client)
    me = client.get("/api/auth/me", headers=admin).json()
    assert client.patch(f"/api/admin/users/{me['id']}", json={"rol": "usuario"}, headers=admin).status_code == 409
    assert client.patch(f"/api/admin/users/{me['id']}", json={"activo": False}, headers=admin).status_code == 409


def test_admin_user_management(client):
    h = register(client)
    admin = admin_headers(client)
    uid = client.get("/api/auth/me", headers=h).json()["id"]
    assert client.get("/api/admin/users", headers=h).status_code == 403
    assert client.get("/api/admin/users").status_code == 401
    r = client.patch(f"/api/admin/users/{uid}", json={"rol": "artista"}, headers=admin)
    assert r.status_code == 200 and r.json()["rol"] == "artista"
    assert client.patch("/api/admin/users/9999", json={"rol": "artista"}, headers=admin).status_code == 404
    assert client.patch(f"/api/admin/users/{uid}", json={"rol": "superadmin"}, headers=admin).status_code == 422
