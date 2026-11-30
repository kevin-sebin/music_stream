import ssl

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.core.config import DB_URL, MYSQL_SSL


connect_args = {}
if MYSQL_SSL:
    connect_args["ssl"] = ssl.create_default_context()

engine = create_engine(DB_URL, connect_args=connect_args)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()