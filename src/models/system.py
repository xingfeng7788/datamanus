from sqlalchemy import Column, Integer, String, DateTime
from src.database import Base
from src.utils.datetime_utils import get_cst_now

class SystemSetting(Base):
    __tablename__ = "system_settings"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, index=True, nullable=False)
    value = Column(String(255), nullable=True)  # Store value as string
    description = Column(String(255), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=get_cst_now, onupdate=get_cst_now)
