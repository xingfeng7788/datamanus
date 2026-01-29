from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.mysql import LONGTEXT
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
    schema = Column(String(100), nullable=True) # For PostgreSQL
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=get_cst_now)
    updated_at = Column(DateTime(timezone=True), default=get_cst_now, onupdate=get_cst_now)

class KnowledgeGraph(Base):
    __tablename__ = "knowledge_graphs"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), index=True, nullable=False)
    status = Column(String(50), default="pending")  # pending, processing, completed, failed
    database_id = Column(Integer, nullable=True) # Foreign Key logic can be loose or strict. Let's keep it simple for now or add ForeignKey.
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    table_names = Column(LONGTEXT, nullable=True) # JSON list of table names
    file_paths = Column(LONGTEXT, nullable=True) # JSON list of file paths
    error_message = Column(String(1024), nullable=True)
    created_at = Column(DateTime(timezone=True), default=get_cst_now)
    updated_at = Column(DateTime(timezone=True), default=get_cst_now, onupdate=get_cst_now)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User")
