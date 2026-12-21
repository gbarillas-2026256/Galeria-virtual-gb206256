"""Configuración leída de variables de entorno / archivo .env"""
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # hide_input_in_errors: si falta/está mal una variable, el error NO debe imprimir el valor recibido
    # (podría mostrar trozos de DATABASE_URL con la contraseña o de las claves S3 en los logs).
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", hide_input_in_errors=True
    )

    database_url: str = "sqlite:///./galeria.db"
    # Sin valor por defecto a propósito: no se arranca con una clave insegura.
    secret_key: str = Field(min_length=32)
    allowed_origins: str = (
        "https://galeria-virtual-gb206256.efrainbarillas19.workers.dev,http://localhost:5173"
    )
    access_token_minutes: int = 60
    upload_dir: str = "uploads"
    max_upload_mb: int = 5
    rate_limit_enabled: bool = True
    # Cabecera con la IP real del cliente puesta por un proxy confiable (p. ej. CF-Connecting-IP en Render,
    # que Cloudflare escribe y protege). Vacía en local: se usa la IP de la conexión. Nunca uses X-Forwarded-For.
    trusted_client_ip_header: str | None = None
    # Solo lo usa scripts/create_admin.py como valor por defecto (nunca promueve desde el registro).
    admin_email: str | None = None

    # Pool de conexiones (solo PostgreSQL). En el Session pooler de Supabase (puerto 5432) cada conexión
    # del pool ocupa una conexión real y el máximo de clientes lo fija el "Pool Size" del proyecto:
    # un valor pequeño evita agotarlo con un solo servicio.
    db_pool_size: int = Field(5, ge=1, le=50)
    db_max_overflow: int = Field(2, ge=0, le=50)

    # Almacenamiento de imágenes: "local" (desarrollo, guarda en UPLOAD_DIR) o
    # "s3" (producción: Supabase Storage, Cloudflare R2 o AWS S3; API S3-compatible).
    storage_backend: str = "local"
    s3_endpoint: str | None = None
    s3_region: str = "us-east-1"
    s3_bucket: str | None = None
    s3_access_key_id: str | None = None
    s3_secret_access_key: str | None = None
    # URL pública del bucket, p.ej. https://<ref>.supabase.co/storage/v1/object/public/<bucket>
    s3_public_base_url: str | None = None

    @model_validator(mode="after")
    def _validar_storage(self):
        if self.storage_backend not in ("local", "s3"):
            raise ValueError("STORAGE_BACKEND debe ser 'local' o 's3'")
        if self.storage_backend == "s3":
            requeridas = (
                "s3_endpoint", "s3_bucket", "s3_access_key_id",
                "s3_secret_access_key", "s3_public_base_url",
            )
            faltan = [n.upper() for n in requeridas if not getattr(self, n)]
            if faltan:
                raise ValueError("Faltan variables para STORAGE_BACKEND=s3: " + ", ".join(faltan))
        return self

    @property
    def sqlalchemy_url(self) -> str:
        """Normaliza el esquema de PostgreSQL al driver psycopg 3 instalado."""
        url = self.database_url.strip()
        if url.startswith("postgres://"):
            url = "postgresql://" + url[len("postgres://") :]
        if url.startswith("postgresql://"):
            url = "postgresql+psycopg://" + url[len("postgresql://") :]
        return url

    @property
    def origins(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.allowed_origins.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


settings = Settings()
