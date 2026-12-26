import os
import secrets
from pathlib import Path
from urllib.parse import urlsplit
from dataclasses import dataclass

from dotenv import load_dotenv
from sqlalchemy.engine import URL

# Load only local development configuration. Deployment platforms inject env vars
# directly; values are never logged or returned by the API.
load_dotenv()


def database_url():
    if password := os.getenv("TWIGGY_DB_PASSWORD"):
        return URL.create("postgresql+psycopg", username="twiggy", password=password,
                          host="db", port=5432, database="twiggy").render_as_string(hide_password=False)
    url = os.getenv("DATABASE_URL", "sqlite:///./twiggy_genie.db")
    if url.startswith(("postgresql://", "postgres://")):
        return "postgresql+psycopg://" + url.split("://", 1)[1]
    return url


def signing_key():
    value = os.getenv("JWT_SECRET", "")
    if len(value) >= 32 and not value.startswith("replace-"):
        return value
    if os.getenv("APP_ENV") == "production":
        raise RuntimeError("Set a private JWT_SECRET with at least 32 characters")
    # Local SQLite survives a restart. Keep its signing key in ignored local
    # storage so the same browser can still use its unexpired session.
    if os.getenv("APP_ENV", "development") == "development" and database_url().startswith("sqlite:"):
        key_file = Path(__file__).resolve().parents[3] / "artifacts" / "local-session.key"
        key_file.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(key_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            key = key_file.read_text(encoding="ascii").strip()
            if len(key) < 32:
                raise RuntimeError("Invalid local session key. Configure JWT_SECRET.")
            return key
        key = secrets.token_urlsafe(48)
        with os.fdopen(fd, "w", encoding="ascii") as output:
            output.write(key)
        return key
    return secrets.token_urlsafe(48)


@dataclass(frozen=True)
class Settings:
    production: bool = os.getenv("APP_ENV") == "production"
    public_hosts: tuple[str, ...] = tuple(h.strip() for h in (
        os.getenv("RENDER_EXTERNAL_HOSTNAME", ""), os.getenv("RAILWAY_PUBLIC_DOMAIN", ""),
        *os.getenv("MCP_ALLOWED_HOSTS", "").split(",")
    ) if h.strip())
    app_name: str = "Twiggy Genie"
    database_url: str = database_url()
    jwt_secret: str = signing_key()
    access_token_minutes: int = int(os.getenv("ACCESS_TOKEN_MINUTES", "1440"))
    confirmation_minutes: int = int(os.getenv("CONFIRMATION_MINUTES", "5"))
    cors_origins: str = os.getenv("CORS_ORIGINS", "http://localhost:3000")
    simulation_seconds: int = int(os.getenv("ORDER_SIMULATION_SECONDS", "20"))
    llm_provider: str = os.getenv("LLM_PROVIDER", "none")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model: str = os.getenv("LLM_MODEL", os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"))
    llm_timeout_seconds: float = float(os.getenv("LLM_TIMEOUT_SECONDS", "30"))
    mcp_url: str = os.getenv("MCP_URL", "http://127.0.0.1:"+os.getenv("PORT","8001")+"/mcp")
    mcp_transport: str = os.getenv("MCP_TRANSPORT", "streamable_http")


settings = Settings()
if settings.production:
    if not settings.database_url.startswith("postgresql+psycopg://") or settings.mcp_transport!="streamable_http":
        raise RuntimeError("Production requires PostgreSQL and Streamable HTTP")
    for host in settings.public_hosts:
        if any(c in host for c in "*/@?# "):
            raise RuntimeError("MCP_ALLOWED_HOSTS must contain exact hostnames")
    if any(urlsplit(s.strip()).scheme != "https" or not urlsplit(s.strip()).hostname
           or "*" in s or urlsplit(s.strip()).path or urlsplit(s.strip()).query
           or urlsplit(s.strip()).fragment or urlsplit(s.strip()).username
           for s in settings.cors_origins.split(",")):
        raise RuntimeError("Set CORS_ORIGINS to the HTTPS frontend origin")
