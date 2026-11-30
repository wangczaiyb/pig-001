from urllib.parse import quote_plus
from pathlib import Path

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Pig Enhancer Regulatory Database"
    api_prefix: str = "/api"
    environment: str = "development"
    database_host: str = "localhost"
    database_port: int = 3306
    database_user: str = "root"
    database_password: str = ""
    database_name: str = "pig_enhancer_db"
    database_pool_size: int = 10
    database_max_overflow: int = 20
    secret_key: str = "please_change_this_secret_key_in_production"
    access_token_expire_minutes: int = 1440
    algorithm: str = "HS256"
    data_import_max_mb: int = 200
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    trusted_hosts: str = "localhost,127.0.0.1,testserver"
    docs_enabled: bool = True
    demo_mode: bool = False
    serve_frontend: bool = False
    frontend_dist_dir: Path = Path(__file__).resolve().parents[3] / "frontend" / "dist"
    public_site_url: str = ""
    admin_username: str = "admin"
    admin_password: str = "Admin@123456"
    admin_real_name: str = "System Administrator"

    @computed_field
    @property
    def database_url(self) -> str:
        user = quote_plus(self.database_user)
        password = quote_plus(self.database_password)
        return (
            f"mysql+pymysql://{user}:{password}@{self.database_host}:"
            f"{self.database_port}/{self.database_name}?charset=utf8mb4"
        )

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip().rstrip("/") for item in self.cors_origins.split(",") if item.strip()]

    @property
    def trusted_host_list(self) -> list[str]:
        return [item.strip() for item in self.trusted_hosts.split(",") if item.strip()]

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
