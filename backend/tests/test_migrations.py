"""Alembic: las migraciones suben, coinciden con los modelos, bajan y vuelven a subir.

En SQLite usa un archivo temporal. En PostgreSQL (TEST_DATABASE_URL) usa un esquema aparte
(mig_test) para no chocar con las tablas que crea la suite.
"""
import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text

from app.config import settings

BACKEND = Path(__file__).resolve().parents[1]


def alembic(env, *args):
    proc = subprocess.run([sys.executable, "-m", "alembic", *args], cwd=BACKEND, env=env, capture_output=True, text=True)
    assert proc.returncode == 0, f"alembic {' '.join(args)} falló:\n{proc.stdout}\n{proc.stderr}"
    return proc.stdout + proc.stderr


@pytest.fixture
def migration_env(tmp_path):
    env = os.environ.copy()
    if settings.sqlalchemy_url.startswith("sqlite"):
        env["DATABASE_URL"] = f"sqlite:///{tmp_path}/mig.db"
        yield env
        return
    engine = create_engine(settings.sqlalchemy_url)
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA IF EXISTS mig_test CASCADE"))
        conn.execute(text("CREATE SCHEMA mig_test"))
    base = settings.database_url
    env["DATABASE_URL"] = base + ("&" if "?" in base else "?") + "options=-csearch_path%3Dmig_test"
    try:
        yield env
    finally:
        with engine.begin() as conn:
            conn.execute(text("DROP SCHEMA IF EXISTS mig_test CASCADE"))
        engine.dispose()


def test_upgrade_check_downgrade_upgrade(migration_env):
    alembic(migration_env, "upgrade", "head")
    assert "No new upgrade operations detected" in alembic(migration_env, "check")  # modelos == migraciones
    alembic(migration_env, "downgrade", "base")
    alembic(migration_env, "upgrade", "head")
    assert "(head)" in alembic(migration_env, "current")
