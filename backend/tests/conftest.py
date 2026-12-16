import os, tempfile
from sqlalchemy.engine import make_url
from pathlib import Path

temp = tempfile.TemporaryDirectory()
url = os.getenv(
    "TEST_DATABASE_URL", "sqlite:///" + Path(temp.name, "test.db").as_posix()
)
if not make_url(url).database.endswith(("_test", "test.db")):
    raise RuntimeError("Require isolated test database")
os.environ.update(
    DATABASE_URL=url,
    REEL_STORAGE=temp.name,
    GEMINI_API_KEY="",
    PEXELS_API_KEY="",
    POLLINATIONS_API_KEY="",
)
from alembic.config import Config
from alembic import command

command.upgrade(Config("alembic.ini"), "head")


def pytest_sessionfinish(session, exitstatus):
    from app.database import engine

    engine.dispose()
