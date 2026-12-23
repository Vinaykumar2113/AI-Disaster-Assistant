"""Settings, read once from environment variables."""
import os
import secrets

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./disaster.db")
# With no JWT_SECRET set, a random one is used, so logins end when the server restarts.
JWT_SECRET = os.getenv("JWT_SECRET") or secrets.token_urlsafe(48)
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))
# The first admin is created at startup from these. Sign-up only ever creates citizens.
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "").lower()
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
