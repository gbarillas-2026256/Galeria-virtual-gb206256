"""scripts/start.sh con comandos simulados: comprueba el orden, los flags y que no se filtren secretos."""
import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(shutil.which("sh") is None, reason="requiere un shell POSIX (sh)")


@pytest.fixture
def run_start(tmp_path):
    log = tmp_path / "calls.log"
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name in ("alembic", "python", "uvicorn"):
        exe = bin_dir / name
        exe.write_text(f'#!/bin/sh\necho "{name} $*" >> "{log}"\n')
        exe.chmod(exe.stat().st_mode | stat.S_IEXEC)

    def run(**env_vars):
        env = {"PATH": f"{bin_dir}{os.pathsep}/usr/bin:/bin", "HOME": str(tmp_path)}
        env.update(env_vars)
        proc = subprocess.run(["sh", "scripts/start.sh"], cwd=BACKEND, env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace")
        calls = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
        log.unlink(missing_ok=True)
        return proc, calls

    return run


def test_migrates_then_starts_uvicorn_without_proxy_headers(run_start):
    proc, calls = run_start(PORT="9999")
    assert proc.returncode == 0, proc.stderr
    assert calls[0] == "alembic upgrade head"
    assert calls[-1] == "uvicorn app.main:app --host 0.0.0.0 --port 9999 --no-proxy-headers"
    assert len(calls) == 2  # sin ADMIN_PASSWORD no se crea ningún admin


def test_creates_admin_only_when_email_and_password_are_set(run_start):
    _, only_email = run_start(ADMIN_EMAIL="a@correo.com")
    assert not any("create_admin" in c for c in only_email)
    _, both = run_start(ADMIN_EMAIL="a@correo.com", ADMIN_PASSWORD="x" * 12, ADMIN_NAME="Dueño Chaos")
    admin_call = [c for c in both if "create_admin" in c]
    assert admin_call == ["python -m scripts.create_admin --email a@correo.com --nombre Dueño Chaos"]
    assert "--reset-password" not in admin_call[0]
    assert "x" * 12 not in " ".join(both)  # la contraseña viaja por entorno, no por argumentos


def test_reset_password_flag_only_with_explicit_truthy_value(run_start):
    base = dict(ADMIN_EMAIL="a@correo.com", ADMIN_PASSWORD="y" * 12)
    for value, expected in (("1", True), ("true", True), ("0", False), ("false", False), ("", False)):
        _, calls = run_start(ADMIN_RESET_PASSWORD=value, **base)
        assert any("--reset-password" in c for c in calls) is expected, value


def test_ignores_forwarded_allow_ips_and_never_trusts_x_forwarded_for(run_start):
    _, calls = run_start(FORWARDED_ALLOW_IPS="*")
    assert calls[-1].endswith("--no-proxy-headers")
    assert "--forwarded-allow-ips" not in calls[-1]


def test_aborts_when_migrations_fail(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name, code in (("alembic", 1), ("python", 0), ("uvicorn", 0)):
        exe = bin_dir / name
        exe.write_text(f"#!/bin/sh\nexit {code}\n")
        exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
    proc = subprocess.run(["sh", "scripts/start.sh"], cwd=BACKEND, capture_output=True, text=True,
                          encoding="utf-8", errors="replace",
                          env={"PATH": f"{bin_dir}{os.pathsep}/usr/bin:/bin"})
    assert proc.returncode != 0  # set -e: no se levanta el servidor con la base sin migrar
