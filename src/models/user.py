from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, JSON
from sqlalchemy.sql import func
from src.database import Base
from src.utils.datetime_utils import get_cst_now

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    
    # User Persona / Memory
    tags = Column(JSON, nullable=True) # List of strings e.g. ["Python", "Developer"]
    summary = Column(Text, nullable=True) # AI generated summary
    
    created_at = Column(DateTime(timezone=True), default=get_cst_now)
    updated_at = Column(DateTime(timezone=True), default=get_cst_now, onupdate=get_cst_now)
