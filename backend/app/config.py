"""Configuración leída de variables de entorno / archivo .env"""
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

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
    # Solo lo usa scripts/create_admin.py como valor por defecto (nunca promueve desde el registro).
    admin_email: str | None = None

    @property
    def origins(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.allowed_origins.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


settings = Settings()
