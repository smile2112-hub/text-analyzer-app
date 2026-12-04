from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )

    app_env: str = Field(default="development", alias="APP_ENV")
    database_url: str = Field(
        default="postgresql+asyncpg://text_analyzer:local-only-text-analyzer-password@localhost:5432/text_analyzer_db",
        alias="DATABASE_URL",
    )
    jwt_secret_key: SecretStr = Field(
        default=SecretStr("local-only-change-this-secret-before-deployment"),
        alias="JWT_SECRET_KEY",
    )
    jwt_cookie_secure: bool = Field(default=False, alias="JWT_COOKIE_SECURE")
    access_token_minutes: int = Field(default=60, gt=0, le=1440, alias="ACCESS_TOKEN_MINUTES")
    auth_cookie_name: str = "text_analyzer_session"
    gemini_api_key: SecretStr | None = Field(default=None, alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-2.5-flash", alias="GEMINI_MODEL")
    gemini_timeout_seconds: int = Field(default=30, gt=0, le=120, alias="GEMINI_TIMEOUT_SECONDS")
    render_external_url: str | None = Field(default=None, alias="RENDER_EXTERNAL_URL")
    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        alias="CORS_ORIGINS",
    )

    @model_validator(mode="after")
    def validate_deployment_secrets(self) -> "Settings":
        if len(self.jwt_secret_key.get_secret_value()) < 32:
            raise ValueError("JWT_SECRET_KEY must contain at least 32 characters")
        if self.app_env.lower() == "production":
            if self.jwt_secret_key.get_secret_value().startswith("local-only-"):
                raise ValueError("Set a generated JWT_SECRET_KEY in production")
            if not self.jwt_cookie_secure:
                raise ValueError("JWT_COOKIE_SECURE must be true in production")
        return self

    @property
    def allowed_origins(self) -> list[str]:
        origins = [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]
        if self.render_external_url:
            origins.append(self.render_external_url.rstrip("/"))
        return list(dict.fromkeys(origins))


settings = Settings()
