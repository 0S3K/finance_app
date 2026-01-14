# finance_server/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    jwt_secret: str
    jwt_expires_minutes: int = 720

    admin_bootstrap_user: str = "admin"
    admin_bootstrap_pass: str = "Admin@123"

    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()