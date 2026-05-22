
from pathlib import Path
import os
from sqlalchemy.engine import URL

BASE_DIR = Path(__file__).resolve().parent.parent

DB_USER = os.getenv("DB_USER", "lab_user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "Ltd@0309")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "football_analytics")

DATABASE_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=DB_PORT,
    database=DB_NAME,
)

ANALYTICS_OUTPUT_DIR = BASE_DIR / "analytics" / "outputs"

API_TITLE = "Premier League Sports Analytics API"
API_VERSION = "1.0.0"
