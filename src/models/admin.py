from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from src.database import Base
from src.utils.datetime_utils import get_cst_now

class DatabaseConfig(Base):
    __tablename__ = "database_configs"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, index=True, nullable=False)
    db_type = Column(String(50), nullable=False)  # mysql, postgresql, etc.
    host = Column(String(255), nullable=False)
    port = Column(Integer, nullable=False)
    username = Column(String(100), nullable=False)
    password = Column(String(255), nullable=False)
    database = Column(String(100), nullable=False)
    created_at = Column(DateTime(timezone=True), default=get_cst_now)
    updated_at = Column(DateTime(timezone=True), default=get_cst_now, onupdate=get_cst_now)

class KnowledgeGraph(Base):
    __tablename__ = "knowledge_graphs"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), index=True, nullable=False)
    status = Column(String(50), default="pending")  # pending, processing, completed, failed
    database_id = Column(Integer, nullable=False) # Foreign Key logic can be loose or strict. Let's keep it simple for now or add ForeignKey.
    error_message = Column(String(1024), nullable=True)
    created_at = Column(DateTime(timezone=True), default=get_cst_now)
    updated_at = Column(DateTime(timezone=True), default=get_cst_now, onupdate=get_cst_now)
