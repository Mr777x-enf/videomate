from app.config import DB, binaries
from sqlalchemy.engine import make_url
from sqlalchemy import create_engine, text
from alembic import command
from alembic.config import Config
import sys

binaries()
try:
    url = make_url(DB)
    if (
        url.database != "reelcraft_ai"
        or url.host not in ("localhost", "127.0.0.1")
        or not url.password
        or url.password == "YOUR_PASSWORD"
    ):
        sys.exit("Configure local DATABASE_URL in backend/.env")
    with create_engine(
        url.set(database="postgres"), isolation_level="AUTOCOMMIT"
    ).connect() as conn:
        if not conn.scalar(
            text("select 1 from pg_database where datname='reelcraft_ai'")
        ):
            conn.exec_driver_sql("CREATE DATABASE reelcraft_ai")
    command.upgrade(Config("alembic.ini"), "head")
    print("reelcraft_ai migrated")
except Exception as e:
    sys.exit(
        "Database setup failed. Check local credentials and permissions: "
        + type(e).__name__
    )
