import json

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

DATABASE_URL = settings.sqlalchemy_url
IS_SQLITE = DATABASE_URL.startswith("sqlite")
IS_PSYCOPG3 = DATABASE_URL.startswith("postgresql+psycopg://")

connect_args: dict = {}
if IS_SQLITE:
    connect_args = {"check_same_thread": False}
elif IS_PSYCOPG3:
    # Compatible con el pooler en modo transacción de Supabase (pgbouncer):
    # desactiva los prepared statements de psycopg 3.
    connect_args = {"prepare_threshold": None}

pool_args: dict = {}
if not IS_SQLITE:
    pool_args = {"pool_size": settings.db_pool_size, "max_overflow": settings.db_max_overflow}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
    **pool_args,
    json_serializer=lambda obj: json.dumps(obj, ensure_ascii=False),
)

if IS_SQLITE:
    # SQLite no aplica claves foráneas a menos que se active en cada conexión.
    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_conn, _record):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
