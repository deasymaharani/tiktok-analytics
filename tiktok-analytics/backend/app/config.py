from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    tiktok_client_id: str
    tiktok_client_secret: str
    tiktok_redirect_uri: str
    secret_key: str = "changeme"
    frontend_url: str = "http://localhost:5173"

    @property
    def cors_origins(self) -> list[str]:
        origins = {self.frontend_url, "http://localhost:5173", "http://localhost:3000"}
        return list(origins)

    class Config:
        env_file = ".env"

settings = Settings()
