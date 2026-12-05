from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    redis_url: str
    jwt_secret: SecretStr
    browser_origin: str = "http://localhost:8080"
    cookie_secure: bool = True
    access_minutes: int = Field(default=10, gt=0, le=30)
    session_days: int = Field(default=14, gt=0, le=90)
    auth_requests_per_minute: int = Field(default=20, gt=0)

    @model_validator(mode="after")
    def validate_security(self) -> "Settings":
        if len(self.jwt_secret.get_secret_value().encode()) < 32:
            raise ValueError("JWT_SECRET must contain at least 32 bytes")
        if self.cookie_secure and not self.browser_origin.startswith("https://"):
            raise ValueError("Secure cookies require an HTTPS browser origin")
        if not self.cookie_secure and self.browser_origin not in {
            "http://localhost:8080",
            "http://localhost:5173",
        }:
            raise ValueError("Insecure cookies are allowed only for local development")
        return self
