from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    APP_NAME: str = "fastapi-arca"
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost/fastapi_arca"

    # ARCA Configuration
    ARCA_PRODUCTION_URL: str = "https://wsaa.afip.gov.ar/ws/services/LoginCms?wsdl"
    ARCA_SANDBOX_URL: str = "https://wsaahomo.afip.gov.ar/ws/services/LoginCms?wsdl"
    IS_SANDBOX: bool = True

    # Storage Configuration
    STORAGE_BACKEND: str = "local"  # local or s3

    # Local Storage
    KEYS_DIR: str = "/var/lib/fastapi-arca/keys"
    CERTS_DIR: str = "/var/lib/fastapi-arca/certs"
    PDF_DIR: str = "/var/lib/fastapi-arca/pdfs"

    # S3/R2 Storage
    S3_ENDPOINT_URL: Optional[str] = None
    S3_ACCESS_KEY_ID: Optional[str] = None
    S3_SECRET_ACCESS_KEY: Optional[str] = None
    S3_BUCKET_NAME: Optional[str] = None
    S3_REGION_NAME: Optional[str] = "auto"

    model_config = SettingsConfigDict(env_file=".env")


@lru_cache
def get_settings():
    return Settings()
