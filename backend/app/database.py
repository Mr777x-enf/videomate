from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from .config import DB

engine = create_engine(DB, pool_pre_ping=True)
Session = sessionmaker(engine, expire_on_commit=False)


def session():
    with Session() as db:
        yield db
