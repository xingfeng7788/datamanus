from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from src.config.env import (
    META_MYSQL_USER,
    META_MYSQL_PASSWORD,
    META_MYSQL_HOST,
    META_MYSQL_PORT,
    META_MYSQL_DATABASE,
)

DATABASE_URL = f"mysql+pymysql://{META_MYSQL_USER}:{META_MYSQL_PASSWORD}@{META_MYSQL_HOST}:{META_MYSQL_PORT}/{META_MYSQL_DATABASE}"

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
