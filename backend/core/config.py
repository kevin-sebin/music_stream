from pathlib import Path
import os

from dotenv import load_dotenv
from sqlalchemy.engine import URL


load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def _required_setting(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


DB_URL = URL.create(
    drivername="mysql+pymysql",
    username=_required_setting("MYSQL_USER"),
    password=_required_setting("MYSQL_PASSWORD"),
    host=_required_setting("MYSQL_HOST"),
    port=int(os.getenv("MYSQL_PORT", "3306")),
    database=_required_setting("MYSQL_DB"),
)

MYSQL_SSL = os.getenv("MYSQL_SSL", "false").strip().lower() == "true"

AWS_REGION = os.getenv("AWS_REGION")
AWS_BUCKET_NAME = os.getenv("AWS_BUCKET_NAME")
AWS_ACCESS_KEY = os.getenv("AWS_ACCESS_KEY")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID") or None
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET") or None
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI") or None
GOOGLE_OAUTH_SETTINGS = (
    GOOGLE_CLIENT_ID,
    GOOGLE_CLIENT_SECRET,
    GOOGLE_REDIRECT_URI,
)
if any(GOOGLE_OAUTH_SETTINGS) and not all(GOOGLE_OAUTH_SETTINGS):
    raise RuntimeError(
        "GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, and GOOGLE_REDIRECT_URI "
        "must all be set to enable Google sign-in."
    )
GOOGLE_OAUTH_ENABLED = all(GOOGLE_OAUTH_SETTINGS)

SESSION_SECRET_KEY = _required_setting('SESSION_SECRET_KEY')

JWT_SECRET_KEY = _required_setting("JWT_SECRET_KEY")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

REDIS_URL = _required_setting('REDIS_URL')